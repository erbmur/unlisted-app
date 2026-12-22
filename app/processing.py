"""Campaign decisions are kept separate from model labels and sending permission."""
import re
import html
import mode as b
from fuck_data_brokers import addresses, inbound, records, replies

LEVELS = ('manual','assisted','autonomous')
ROUTINE = ('unconfirmed','unclear','unknown')
TICKET = re.compile(r'\b(?:request|ticket|case)\s+(?:id|number)\s*[:#]\s*([A-Z0-9][A-Z0-9_-]{3,39})(?![\w-])',re.I)
ACK = re.compile(r'\b(?:request (?:was |has been )?(?:logged|received|registered|submitted|is being processed)|we (?:have )?received your (?:privacy |deletion |erasure )?request|processing your request)\b',re.I)
AWAY = re.compile(r'\b(?:out of (?:the )?office|away from (?:the )?office|on annual leave)\b',re.I)
RISK = re.compile(r'\b(?:verif\w*|click|action required|additional information|identity|passport|payment|complete the form|refus\w*|denied|unable|cannot|failed|rejected|deleted|erased|no records?|confirm your|please (?:provide|send|reply|visit|complete))\b',re.I)


def level(s):
    return s.get('desk_processing','assisted')


def ticket(entry):
    m=TICKET.search(entry.get('subject',''))
    if m and not m[1].lower().startswith('req-') and (m[1].isupper() or any(ch.isdigit() for ch in m[1])):
        return m[1]
    return ''


def log(s,r,action):
    s['desk_actions']=([dict(ref=r['ref'],date=b.now().isoformat(timespec='seconds'),action=action)]
                      +s.get('desk_actions',[]))[:150]


def unique(s,r,domain):
    matches=[row for row in s['requests'].values() if row.get('sent_at') and row['state'] not in inbound.CLOSED
             and addresses.email_domain(s['brokers'][row['broker']].get('email'))==domain]
    return len(matches)==1 and matches[0]['ref']==r['ref']


def regular(s,r,entry,info,model=False):
    if (level(s)=='manual' or r['state'] not in ('sent','acknowledged') or r.get('via')=='form'
            or not r.get('sent_at') or s.get('gmail_uncertain') or r.get('answers')
            or entry.get('truncated') or entry.get('ignored') or entry.get('kind') not in ROUTINE+('stranger','received')
            or info['classification'] not in ('received','unclear') or not entry.get('body')):
        return ''
    ev=info['evidence']
    domain=info['domain']
    if not ev.get('aligned') or not ev.get('single') or not domain or domain in inbound.SHARED_MAIL:
        return ''
    text=entry['subject']+' '+html.unescape(re.sub(r'<[^>]{1,500}>',' ',entry['body']))
    refs=set(re.findall(r'req-[a-f0-9]{8}',text.lower()))
    if (refs and refs!={r['ref']}) or RISK.search(text) or not (info['strong'] or domain==info['registered']):
        return ''
    matched=info['reference'] or ev.get('thread')
    if not matched and not (domain==info['registered'] and unique(s,r,domain) and ticket(entry) and ACK.search(text)):
        return ''
    if AWAY.search(text):
        return 'away'
    if ACK.search(text) or info['classification']=='received' or model:
        return 'received'
    return ''


def record(s,r,entry,kind,origin):
    if kind=='received':
        r['state']='acknowledged'
        records.log(r,'Reply: received.')
    if ticket(entry):
        r.setdefault('their_ref',ticket(entry))
    action=origin+(' · Out of office, deadline retained' if kind=='away' else ' · Receipt recorded, deadline retained')
    records.log(r,action)
    log(s,r,action)


def recoverable(s,r):
    # v0.10 stored a review marker and an explicit manual decision but kept the sender flag.
    history=r.get('log',[])
    messages=r.get('desk_in',[])
    if (r['state']!='acknowledged' or not history or not history[-1].endswith('  Manual outcome • received')
            or b.reasons(s,r)!=['unconfirmed'] or b.review(s,r) or len(messages)!=1
            or s.get('gmail_uncertain') or not r.get('due_at') or not r.get('sent_at')):
        return False
    entry=messages[-1]
    domain=addresses.plain_domain(addresses.sender(entry.get('sender')))
    return bool(entry.get('kind')=='unconfirmed' and not entry.get('ignored') and not entry.get('evidence')
                and domain and domain not in inbound.SHARED_MAIL and unique(s,r,domain)
                and domain==addresses.email_domain(s['brokers'][r['broker']].get('email'))
                and ticket(entry) and ACK.search(entry['subject']) and not RISK.search(entry['subject']))


def recovery(s):
    return [ref for ref,r in s['requests'].items() if recoverable(s,r)]


def settings(s,d):
    choice=d.get('level')
    if choice not in LEVELS:
        raise ValueError('Choose a reply processing mode.')
    if d.get('recover'):
        refs=recovery(s)
        if not refs or d['recover']!=b.digest(refs) or (b.CONTROL/'run').exists():
            raise ValueError('Review the current list again.')
        for ref in refs:
            r=s['requests'][ref]
            r['manual_flags'].remove('unconfirmed')
            r.pop('desk_resolved',None)
            r.setdefault('their_ref',ticket(r['desk_in'][-1]))
            records.log(r,'Restored reminder eligibility after manual acknowledgement.')
            log(s,r,'Previously acknowledged · Reminder hold removed')
    s['desk_processing']=choice


def consume():
    # Only the scheduler main thread writes campaign state. Model inference never holds this lock.
    import local_ai, outcomes
    if not b.master() or not (b.CONTROL/'cutover').exists():
        return
    with b.storage.one_at_a_time(wait=0), local_ai.guard():
        cfg=local_ai.config()
        if cfg.get('mode')!='automatic':
            return
        s=b.storage.load()
        if level(s)!='autonomous':
            return
        changed=False
        items=local_ai.results()
        import correspondence
        if correspondence.stage(s,items):
            changed=True
        for ref,r in s['requests'].items():
            item=local_ai.current(items,ref,r)
            if (not item or item['status']!='automatic' or item['origin']!='inbox'
                    or item.get('generation')!=cfg.get('generation') or not r.get('desk_in')
                    or r.get('desk_resolved') or r.get('desk_decision')==item['source']
                    or not set(b.reasons(s,r))<=set(ROUTINE) or not b.reasons(s,r)):
                continue
            entry=r['desk_in'][-1]
            if entry.get('processing')!='autonomous' or len(r['desk_in'])!=1 or entry.get('kind') not in ROUTINE or entry.get('ai_generation')!=cfg.get('generation'):
                continue
            if regular(s,r,entry,outcomes.inspect(s,r),model=True)=='received':
                r['manual_flags']=[x for x in r.get('manual_flags',[]) if x!=entry['kind']]
                r['desk_decision']=item['source']
                record(s,r,entry,'received','Authenticated reply + local AI')
                changed=True
        if changed and b.master() and not (b.CONTROL/'run').exists():
            b.storage.save(s)
