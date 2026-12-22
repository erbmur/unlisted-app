import json, re, os, time, tempfile
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from email.utils import getaddresses
from fuck_data_brokers import storage, tracker, records, templates, person, clock
from mailbase import CAP, day, validate

ROOT = Path('/data')
CONTROL = Path('/control')
def now():
    return datetime.now(ZoneInfo('Europe/London'))

def write(path, data):
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as tmp:
        json.dump(data, tmp)
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name, path)

def enabled():
    return master() and (CONTROL/"enabled").is_file() and (CONTROL/'cutover').is_file()

def status():
    file = ROOT/'last-job.json'
    return dict(last_job=json.loads(file.read_text()) if file.exists() else None,
                queued=any((CONTROL/name).exists() for name in ("run","sync")), automatic_mode=enabled())

def reasons(s, r):
    ref = r['ref']
    reasons = set(r.get('manual_flags', []))
    if r['state'] in ('done','no_record'):
        return ['new_reply_after_completion'] if r.get('late_reply') else []
    if r['state'] not in ('draft','sent','acknowledged'):
        reasons.add(r['state'])
    if r['state']=='draft' and r.get('sent_at') and not r.get('desk_requeue'):
        reasons.add('redirected')
    if r.get('via')=='form':
        reasons.add('form')
    for line in r.get('log',[])[r.get('desk_routed_log',0):]:
        m = re.search(r'  Reply: ([a-z_]+)\.',line)
        if m and m[1] not in ('received','done','no_record'):
            reasons.add(m[1])
    for item in s.get('mail',[]):
        if item['ref']==ref and item['label']!='reminder':
            reasons.add(item['label'])
    if s['brokers'][r['broker']].get('unseen'):
        reasons.add('unseen')
    if s.get('gmail_uncertain',{}).get('ref')==ref:
        reasons.add('uncertain_delivery')
    return sorted(reasons)

def rows(s):
    result=[]
    for ref,r in s['requests'].items():
        result.append(dict(ref=ref,broker=s['brokers'][r['broker']]['name'],state=r['state'],
            originally_sent=bool(r.get('sent_at')), sent=clock.day(r['sent_at']) if r.get('sent_at') else None,
            due=clock.day(r['due_at']) if r.get('due_at') and r['state'] in ('sent','acknowledged') else None,
            review=review(s,r)))
    return result

def remaining(s):
    return max(0,limit()-s.get('gmail_attempts',{}).get(day(),0))

def summary(s):
    data=tracker.status(s)
    allrows=rows(s)
    return dict(**{k:data[k] for k in ('brokers_known','requests','by_state','overdue')},
        pending_emails=len(records.unsent(s)),original_requests_sent=sum(i['originally_sent'] for i in allrows),
        manual_reviews=sum(bool(i['review']) for i in allrows),mcp_can_send=False,
        daily_cap=limit(),remaining_today=remaining(s),delivery_paused=bool(s.get('gmail_uncertain')),**status())

def eligible(s,forecast=False):
    if not forecast: validate(s)
    result=[]
    for m in records.unsent(s):
        r=s['requests'][m['ref']]
        key=r['broker']
        b=s['brokers'][key]
        if m['label']=='ai-reply':
            import correspondence, local_ai
            if correspondence.valid(s,m,local_ai.results()):
                result.append(m)
            continue
        if (reasons(s,r) and not permit(s,m)) or key in s.get('skip',[]) or key.startswith('app-') or b.get('same_as'):
            continue
        addr=m['to']
        if not re.fullmatch(r'[a-zA-Z0-9_.+%-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',addr):
            r.setdefault('manual_flags',[]).append('check_address')
            continue
        if permit(s,m):
            pass
        elif m['label']=='request' and r['state']=='draft' and r.get('sent_at'):
            if r.get('desk_requeue')!=digest(m) or b.get('desk_override')!=addr:
                continue
        elif m['label']=='request' and r['state']=='draft' and not r.get('sent_at'):
            expected=tracker.write_letter(s['profile'],b,key,person.law_of(s),r['ref'],False)
            if (m['subject'],m['body'])!=expected:
                r.setdefault('manual_flags',[]).append('check_template')
                continue
        elif m['label']=='reminder' and r['state'] in ('sent','acknowledged') and r.get('sent_at') and 0<r.get('due_at',0)<clock.now():
            # Recreate the standard template so a queued reminder can't carry a custom reply.
            m['subject'],m['body']=templates.reminder_letter(s['profile'],b,r['law'],r)
            for q in s.get('mail',[]):
                if q['ref']==r['ref'] and q['label']=='reminder':
                    q.update(subject=m['subject'],body=m['body'])
        else:
            continue
        result.append(m)
    result.sort(key=lambda m:{'reminder':0,'ai-reply':1}.get(m['label'],2))
    return result if forecast else result[:remaining(s)]

def config():
    return json.loads((CONTROL/'schedule.json').read_text()) if (CONTROL/'schedule.json').exists() else {'limit':CAP,'start':540}

def start():
    return config()['start']

def limit():
    return config()['limit']

def digest(item):
    import hashlib
    return hashlib.sha256(json.dumps(item,sort_keys=True).encode()).hexdigest()

def review(s,r):
    flags=reasons(s,r)
    if 'uncertain_delivery' in flags:
        return flags
    return [] if r.get('desk_resolved')==digest([flags,len(r.get('log',[])),len(r.get('desk_in',[]))]) else flags

def note(s,text):
    s['desk_log']=([{'date':now().isoformat(timespec='seconds'),'text':text}]+s.get('desk_log',[]))[:200]

def permit(s,m):
    r=s['requests'][m['ref']]
    return (m['label'].startswith('answer-') or m['label']=='final-notice') and r['state'] in ('answered','refused') and r.get('desk_approval')==digest(m) and not s['brokers'][r['broker']].get('unseen')

def master():
    return not (CONTROL/'master-paused').exists()

def receiving():
    return master() and not (CONTROL/'receive-off').exists()

def fresh(name,seconds=100):
    path=CONTROL/name
    return path.exists() and 0<=time.time()-path.stat().st_mtime<seconds
