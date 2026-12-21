"""Gmail housekeeping. A terminal outcome alone never identifies a message."""
import email.policy
import hashlib
import json
import os
import re
import ssl
import tempfile
import time
from pathlib import Path

import mode as b

FINAL = ('done', 'no_record')
DEFAULT = dict(enabled=False, done=True, no_record=True, hours=24, trash=False, days=90)
LIMIT = 25 * 1024 * 1024


def config():
    path = b.CONTROL / 'housekeeping.json'
    return {**DEFAULT, **json.loads(path.read_text())} if path.exists() else DEFAULT.copy()


def configure(d):
    c = {k: d.get(k) == 'on' for k in ('enabled', 'done', 'no_record', 'trash')}
    c.update(hours=int(d.get('hours', 24)), days=int(d.get('days', 90)))
    if not 1 <= c['hours'] <= 720 or not 1 <= c['days'] <= 3650:
        raise ValueError('Check grace hours and retention days.')
    if c['enabled'] and not any(c[k] for k in FINAL):
        raise ValueError('Choose an outcome to archive.')
    c['since'] = int(time.time())
    b.write(b.CONTROL / 'housekeeping.json', c)
    return c


def eligible(s, r, c):
    return (r['state'] in FINAL and c[r['state']] and r.get('sent_at')
            and not s.get('gmail_uncertain') and not b.review(s,r)
            and not any(m['ref']==r['ref'] for m in b.records.unsent(s))
            and re.fullmatch('req-[0-9a-f]{8}', r['ref']) and r.get('desk_in'))


def signature(s,r):
    return b.digest([s['profile']['email'],r['ref'],r['state'],r.get('log'),r.get('desk_in')])


def plan(s, c, now):
    rows = []
    for ref,r in s['requests'].items():
        if not eligible(s,r,c):
            continue
        since = max(c.get('since',now), r.get('settled_at',0))
        for i,m in enumerate(r['desk_in']):
            if m.get('ignored') or not m.get('body') or (m.get('truncated') and not m.get('raw_hash')):
                continue
            key = b.digest([ref,m.get('recorded_at'),m['sender'],m['subject'],m['body'],m.get('raw_hash')])
            saved = s.get('house_log',{}).get(key,{})
            if saved.get('trashed') or (saved and not c['trash']):
                continue
            if not m.get('raw_hash') and ref not in m['subject'].lower():
                continue
            action = 'Bin' if saved else 'Archive'
            due = since+c['hours']*3600
            if saved:
                due = max(due,saved['archived']+c['days']*86400)
            rows.append(dict(ref=ref,index=i,key=key,action=action,due=due,ready=now>=due,
                             version=signature(s,r),saved=saved))
    return sorted(rows,key=lambda x:x['due'])


def panel(s):
    c=config()
    rows=plan(s,c,time.time())
    return dict(**c, candidates=[dict(ref=x['ref'],action=x['action'],due=x['due']) for x in rows],
                status=s.get('house_status','No checks yet'))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def preserve(raw):
    folder=b.ROOT/'originals'
    folder.mkdir(mode=0o700,exist_ok=True)
    path=folder/(sha(raw)+'.eml')
    if not path.exists():
        with tempfile.NamedTemporaryFile(dir=folder,delete=False) as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        os.replace(f.name,path)
        fd=os.open(folder,os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    if path.is_symlink() or path.read_bytes()!=raw:
        raise ValueError('Original copy check failed')


def matches(s,ref,m,raw):
    if m.get('raw_hash'):
        return sha(raw)==m['raw_hash']
    msg=email.message_from_bytes(raw,policy=email.policy.default)
    mid=str(msg.get('Message-ID','')).strip()
    part=msg.get_body(('plain','html'))
    return (mid and mid in s.get('read',[]) and part is not None and not m.get('truncated')
            and set(re.findall('req-[0-9a-f]{8}',m['subject'].lower()))=={ref}
            and str(msg.get('From',''))==m['sender'] and str(msg.get('Subject',''))==m['subject']
            and str(part.get_content())==m['body'])


def folder(box,flag):
    names=[name for flags,_,name in box.list_folders() if flag in flags]
    if len(names)!=1:
        raise ValueError('Gmail special folder unavailable')
    return names[0]


def lookup(box,s,row):
    ref=row['ref']
    entry=s['requests'][ref]['desk_in'][row['index']]
    saved=row['saved']
    if saved:
        criteria=['X-GM-MSGID',str(saved['gmail'])]
    elif entry.get('mid') and re.fullmatch(r'<[!-~]{1,240}>',entry['mid']):
        criteria=['HEADER','Message-ID',entry['mid']]
    else:
        criteria=['HEADER','Subject',ref]
    ids=box.search(criteria)
    if not ids or len(ids)>24:
        return
    hits=[]
    for uid,info in box.fetch(ids,['X-GM-MSGID','X-GM-LABELS','FLAGS','RFC822.SIZE']).items():
        labels={x.lower() for x in info[b'X-GM-LABELS']}
        flags={x.lower() for x in info[b'FLAGS']}
        if (labels.intersection({br'\sent',br'\draft',br'\trash',br'\spam',br'\starred'})
                or flags.intersection({br'\flagged',br'\deleted',br'\draft'})
                or info[b'RFC822.SIZE']>LIMIT or (br'\inbox' in labels)==bool(saved)):
            continue
        raw=box.fetch([uid],['BODY.PEEK[]'])[uid][b'BODY[]']
        gid=int(info[b'X-GM-MSGID'])
        if len(raw)!=info[b'RFC822.SIZE'] or not matches(s,ref,entry,raw):
            continue
        if saved and (gid!=saved['gmail'] or sha(raw)!=saved['hash']):
            continue
        hits.append((uid,gid,raw))
    return hits[0] if len(hits)==1 else None


def mutate(box,uid,trash):
    if trash:
        box.move([uid],trash)
        return
    # A single UID in All Mail. Use a literal system label, never a thread or EXPUNGE.
    status,_=box._imap.uid('STORE',str(int(uid)),'-X-GM-LABELS.SILENT',r'(\Inbox)')
    if status!='OK':
        raise RuntimeError('Gmail label change failed')
    labels=box.fetch([uid],['X-GM-LABELS'])[uid][b'X-GM-LABELS']
    if br'\inbox' in {x.lower() for x in labels}:
        raise RuntimeError('Still in inbox')


def allowed():
    return b.receiving() and (b.CONTROL/'cutover').exists() and not (b.CONTROL/'run').exists()


def run(account,key,client):
    c=config()
    if not account.endswith('@gmail.com') or not c['enabled'] or not allowed():
        return
    with b.storage.one_at_a_time():
        s=b.storage.load()
        if s['profile']['email']!=account:
            return
        rows=[x for x in plan(s,c,time.time()) if x['ready']]
        if not rows:
            return
        start=s.get('house_cursor',0)%len(rows)
        rows=(rows[start:]+rows[:start])[:8]
        s['house_cursor']=start+len(rows)
        b.storage.save(s)
    changed=0
    with client('imap.gmail.com',ssl=True,ssl_context=ssl.create_default_context(),timeout=20) as box:
        box.login(account,key)
        box.select_folder(folder(box,br'\All'),readonly=False)
        for row in rows:
            if not allowed() or config()!=c:
                return
            found=lookup(box,s,row)
            if not found:
                continue
            uid,gid,raw=found
            trash=folder(box,br'\Trash') if row['saved'] else None
            if row['saved'] and not trash:
                continue
            with b.storage.one_at_a_time():
                live=b.storage.load()
                if not allowed() or c!=config() or row not in plan(live,c,time.time()):
                    continue
                log=live.setdefault('house_log',{})
                if not trash and any(x['gmail']==gid for x in log.values()):
                    continue
                preserve(raw)
                ref=row['ref']
                b.note(live,ref+' • Gmail '+row['action']+' requested • '+sha(raw)[:12])
                b.storage.save(live)
                if not allowed():
                    return
                mutate(box,uid,trash)
                if trash:
                    log[row['key']]['trashed']=int(time.time())
                else:
                    log[row['key']]=dict(archived=int(time.time()),gmail=gid,hash=sha(raw))
                b.note(live,ref+(' • Moved to Gmail Bin' if trash else ' • Archived in Gmail'))
                b.storage.save(live)
                changed+=1
    return f'{changed} changed, {len(rows)-changed} skipped after Gmail checks'


def after_sync(account,key):
    try:
        from imapclient import IMAPClient
        result=run(account,key,IMAPClient)
        if not result:
            return
    except (Exception,SystemExit) as exc:
        result='Check failed • '+type(exc).__name__
    try:
        with b.storage.one_at_a_time():
            s=b.storage.load()
            s['house_status']=b.now().isoformat(timespec='seconds')+' • '+result
            b.note(s,'Housekeeping • '+result)
            b.storage.save(s)
    except (Exception,SystemExit):
        print('Housekeeping status unavailable',flush=True)


if __name__=='__main__':
    after_sync(os.environ['HOUSE_ACCOUNT'],Path('/run/gmail-key').read_text().strip())
