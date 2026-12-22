"""Local reply approvals. Only the existing, capped mail worker can deliver."""
import re
import secrets
import time
from email.utils import parseaddr

import mode as b
import local_ai
import outcomes

LABEL='ai-reply'
SAFE='Please confirm whether you hold personal data matching my original request and, if so, whether you have erased it.'
DEFAULT=dict(mode='draft',delay=60)
RISK=re.compile(r'(?i)\b(?:verify|verification|identity|identification|login|password|payment|fee|document|refus\w*|denied|delete\w*|eras\w*|no records|complete\w*|automated|automatic reply|do not reply|unsubscribe|form|attach\w*|confirm your|provide|consent|withdraw)\b')


def settings(s):
    return s.get('reply_policy',DEFAULT)


def public(s):
    c=settings(s)
    return dict(mode=c['mode'],delay=c['delay'],wording=SAFE)


def configure(s,d):
    mode=d.get('mode')
    delay=int(d.get('delay','60'))
    if mode not in ('draft','approval','automatic') or not 1<=delay<=10080:
        raise ValueError('Choose a reply mode and delay of 1 to 10080 minutes.')
    if mode=='automatic' and (d.get('consent')!=SAFE or local_ai.config().get('mode')!='automatic'
                              or s.get('desk_processing')!='autonomous'):
        raise ValueError('Enable Automatic inbox analysis and Autonomous processing, then confirm the wording.')
    for ref in s['requests']:
        cancel(s,ref,'settings changed')
    s['reply_policy']=dict(mode=mode,delay=delay,generation=secrets.token_hex(12))
    b.note(s,'Reply permissions • '+mode)


def cancel(s,ref,reason):
    r=s['requests'][ref]
    if not r.pop('reply_grant',None) and not any(x['ref']==ref and x['label']==LABEL for x in s.get('mail',[])):
        return
    s['mail']=[x for x in s.get('mail',[]) if x['ref']!=ref or x['label']!=LABEL]
    b.note(s,ref+' • Reply cancelled • '+reason)


def recipient(s,r):
    broker=s['brokers'][r['broker']]
    addr=broker.get('email','')
    if (not addr or not re.fullmatch(r'[a-zA-Z0-9_.+%-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',addr)
            or broker.get('unseen') or broker.get('same_as') or r['broker'].startswith('app-')
            or r['broker'] in s.get('skip',[]) or s.get('gmail_uncertain')
            or r['state'] not in ('sent','acknowledged') or not r.get('sent_at') or r.get('via')=='form'
            or not r.get('desk_in') or not r.get('subject') or r['ref'] not in r['subject']
            or not any(m.get('to')==addr and not m.get('bounced') and m.get('label')=='request' for m in r.get('desk_out',[]))
            or any(m['ref']==r['ref'] and m['label']!=LABEL for m in s.get('mail',[]))):
        return
    m=r['desk_in'][-1]
    ev=m.get('evidence',{})
    if (not ev.get('single') or not ev.get('aligned') or not ev.get('thread')
            or m.get('ignored') or m.get('truncated') or m.get('robot')
            or m.get('kind') in ('bounced','delayed','unreadable','done','no_record')
            or parseaddr(m['sender'])[1].lower()!=addr.lower()
            or re.search('no[._-]?reply|mailer-daemon|postmaster',addr,re.I)
            or not outcomes.inspect(s,r)['reference']):
        return
    if any(out.get('label')==LABEL and (other['broker']==r['broker'] or str(out.get('to','')).lower()==addr.lower())
           for other in s['requests'].values() for out in other.get('desk_out',[])):
        return
    return addr


def proposal(s,r,items):
    policy=settings(s)
    if policy['mode']=='draft' or not r.get('desk_in'):
        return
    item=local_ai.current(items,r['ref'],r)
    if (not item or item.get('status') in ('failed','dismissed') or item.get('category')=='suspicious'
            or not item.get('reply','').strip() or item.get('origin')=='paste'):
        return
    target=recipient(s,r)
    if not target:
        return
    saved=r.get('desk_suggestion',{})
    if saved.get('source')==item['source'] and saved.get('analysis')!=item['id']:
        return
    edited=saved.get("source")==item["source"] and saved.get("analysis")==item["id"]
    text=saved.get("text") if edited else item["reply"].strip()
    subject=saved.get("subject") if edited else None
    if not text or len(text)>3000 or re.search(r'[\x00-\x08\x0b-\x1f\x7f\u202a-\u202e\u2066-\u2069]',text):
        return
    p=dict(ref=r['ref'],broker=s['brokers'][r['broker']]['name'],to=target,
           subject=subject or 'Re: '+r['subject'],body=text,label=LABEL)
    p['token']=b.digest([p,item['id'],item['source'],r['state'],r.get('log'),r.get('manual_flags'),
                         r.get('desk_resolved'),r.get('desk_steps'),s['profile']['email'],policy])
    return p


def automatic(s,r,item,p):
    cfg=local_ai.config()
    m=r['desk_in'][-1]
    info=outcomes.inspect(s,r)
    return (settings(s)['mode']=='automatic' and s.get('desk_processing')=='autonomous'
            and cfg.get('mode')=='automatic' and cfg.get('generation')==item.get('generation')==m.get('ai_generation')
            and m.get('reply_epoch')==settings(s).get('generation') and m.get('reply_epoch')
            and m.get('processing')=='autonomous' and len(r['desk_in'])==1 and not m.get('html')
            and not r.get('desk_steps') and not r.get('reminded')
            and m.get('kind')=='unclear' and info['classification']=='unclear' and info['subject']
            and not r.get('desk_suggestion') and not r.get('desk_resolved') and not r.get('answers')
            and set(r.get('manual_flags',[]))<= {'unclear'} and not r.get('reply_veto')
            and item.get('origin')=='inbox' and item.get('status')=='suggested'
            and item.get('category')=='advertising_opt_out' and item.get('confidence')=='high'
            and p['body']==SAFE and len(m['body'])<=4000 and not RISK.search(m['body'])
            and bool(re.search(r'(?i)\bopt[ -]?out\b',m['body']) and re.search(r'(?i)\b(?:ads|advertising|targeted ads)\b',m['body'])))


def queue(s,p,auto):
    r=s['requests'][p['ref']]
    if any(q['label']==LABEL and s['brokers'][s['requests'][q['ref']]['broker']].get('email','').lower()==p['to'].lower() for q in s.get('mail',[])):
        raise ValueError('A reply is already queued for this recipient.')
    s.setdefault('mail',[]).append({k:p[k] for k in ('ref','label','subject','body')})
    r['reply_grant']=dict(token=p['token'],auto=auto,after=int(time.time())+settings(s)['delay']*60)
    b.note(s,p['ref']+(' • Automatic clarification queued' if auto else ' • Exact reply approved'))


def valid(s,m,items,wait=True):
    r=s['requests'][m['ref']]
    g=r.get('reply_grant')
    if g and g['auto'] and not b.receiving():
        return False
    if not g or (wait and time.time()<g['after']):
        return False
    p=proposal(s,r,items)
    return bool(p and p['token']==g['token'] and {k:v for k,v in p.items() if k!='token'}==m
                and (not g['auto'] or automatic(s,r,items[m['ref']],p)))


def clean(s):
    pending=[m for m in b.records.unsent(s) if m['label']==LABEL]
    if not pending or s.get('gmail_uncertain'):
        return
    items=local_ai.results()
    for m in pending:
        if not valid(s,m,items,False):
            cancel(s,m['ref'],'mail or approval changed')


def stage(s,items):
    if settings(s)['mode']!='automatic' or not b.enabled() or not b.receiving():
        return False
    changed=False
    for ref,r in s['requests'].items():
        if r.get('reply_grant') or ref not in items or not r.get('desk_in'):
            continue
        p=proposal(s,r,items)
        if p and automatic(s,r,items[ref],p):
            try:
                queue(s,p,True)
                changed=True
            except ValueError:
                continue
    return changed


def view(s):
    items=local_ai.results()
    pending={m['ref']:m for m in b.records.unsent(s) if m['label']==LABEL}
    rows=[]
    for ref,r in s['requests'].items():
        if ref in pending:
            m=pending[ref]
            g=r.get('reply_grant',{})
            rows.append(dict(m,queued=True,auto=g.get('auto'),after=g.get('after'),token=b.digest([m,g]),
                             stale=not valid(s,m,items,False)))
        else:
            p=proposal(s,r,items)
            if p:
                rows.append(dict(p,queued=False))
    return rows


def action(s,d):
    if s.get('gmail_uncertain') or (b.CONTROL/'run').exists():
        raise ValueError('Resolve pending dispatch or uncertain delivery first.')
    if d['op']=='replySettings':
        configure(s,d)
        return 'Reply permissions saved. Sending settings unchanged.'
    tokens=d.get('tokens')
    if not isinstance(tokens,list) or not 1<=len(tokens)<=20 or not all(isinstance(t,str) for t in tokens):
        raise ValueError('Choose 1 to 20 replies.')
    rows=[p for p in view(s) if p['token'] in tokens]
    stop=d['op']=='replyCancel'
    if len(rows)!=len(tokens) or any(p['queued']!=stop for p in rows):
        raise ValueError('Replies changed. Refresh and check again.')
    for p in rows:
        if stop:
            s['requests'][p['ref']]['reply_veto']=True
            cancel(s,p['ref'],'revoked by you')
        else:
            queue(s,p,False)
    return 'Replies cancelled.' if stop else 'Approved for a future dispatch. Nothing sent now.'
