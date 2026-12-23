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
            or entry.get('step') or entry.get('delivery_notice') or entry.get('truncated') or entry.get('ignored') or entry.get('kind') not in ROUTINE+('stranger','received')
            or info['classification'] not in ('received','unclear') or not entry.get('body')):
        return ''
    ev=info['evidence']
    domain=info['domain']
    if not ev.get('aligned') or not ev.get('single') or not domain or domain in inbound.SHARED_MAIL:
        return ''
    text=entry['subject']+' '+html.unescape(re.sub(r'<[^>]{1,500}>',' ',entry['body']))
    refs=set(re.findall(r'req-[a-f0-9]{8}',text.lower()))
    if ticket(entry) and r.get('their_ref') and ticket(entry)!=r['their_ref']:
        return ''
    if (refs and refs!={r['ref']}) or RISK.search(text) or re.search(r'\b(?:not (?:been |yet )?(?:accepted|received|logged|processing|registered|submitted)|never|failed to|before we can|unless|declined|cancelled|rejected|invalid)\b',text,re.I) or not (info['strong'] or domain==info['registered']):
        return ''
    progress=bool(not entry.get('html') and PROGRESS.fullmatch(' '.join(entry['body'].split()))
                  and not CONFLICT.search(entry['subject']) and not re.search(r'[?]|https?://',entry['subject'],re.I))
    matched=info['reference'] or ev.get('thread')
    if not matched and not (domain==info['registered'] and unique(s,r,domain) and ticket(entry) and (ACK.search(text) or progress)):
        return ''
    if AWAY.search(text):
        return 'away'
    if progress:
        return 'progress'
    if ACK.search(text) or info['classification']=='received' or model:
        return 'received'
    return ''


def record(s,r,entry,kind,origin):
    if kind in ('received','progress'):
        r['state']='acknowledged'
        records.log(r,'Reply: received.')
    if ticket(entry):
        r.setdefault('their_ref',ticket(entry))
    action=origin+(' · Out of office, deadline retained' if kind=='away' else ' · Progress recorded, deadline retained' if kind=='progress' else ' · Receipt recorded, deadline retained')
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
        import correspondence, verdict, reviews
        saved=reviews.opinions()
        if correspondence.stage(s,items):
            changed=True
        for ref,r in s['requests'].items():
            item=local_ai.current(items,ref,r)
            opinion=reviews.current(saved,r)
            if opinion and opinion.get('background') and not item:
                kind=reviews.consensus(s,r,opinion,cfg,automatic=True)
                if kind:
                    reviews.settle(s,r,opinion,kind,automatic=True)
                    changed=True
                    continue
            if verdict.consume(s,r,cfg,item):
                changed=True
                continue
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
                r['desk_receipt_ai']=item['source']
                record(s,r,entry,'received','Authenticated reply + AI')
                changed=True
        if changed and b.master() and not (b.CONTROL/'run').exists():
            b.storage.save(s)

# Only plain, self-contained progress reports qualify for the extra receipt path.
PROGRESS = re.compile(
    r"(?:your (?:privacy |deletion |erasure |data removal )?request (?:is (?:currently )?(?:under review|in progress|being reviewed|being processed)|has been (?:assigned to our privacy team|forwarded to our privacy team))"
    r"|we are (?:currently )?(?:reviewing|processing) your (?:privacy |deletion |erasure )?request)"
    r"(?:[.!] we will (?:contact you|follow up|be in touch|notify you)(?: once (?:complete|completed))?)?[.!]?", re.I)
VERIFY = re.compile(r"\b(?:(?:confirm|verify|validate) (?:your |the )?(?:e-?mail(?: address)?|identity)|(?:email|identity) verification (?:is )?required|verification link)\b", re.I)
ACTION = re.compile(r"\b(?:fill (?:in|out)|complete|submit|use) (?:our |the |this |a )?(?:online |privacy |request |opt-out )*form\b", re.I)
CONFLICT = re.compile(r"\b(?:not|never|no|failed|denied|declined|cannot|withdrawn|cancelled|rejected|incomplete|expired|except|unless|if|before|but|however|only|verify|confirm|click|link|form|provide|send|visit|reply|must|need|please)\b",re.I)


def step_hint(entry):
    if entry.get('ignored') or entry.get('kind') in ('bounced','delayed','unreadable'):
        return ''
    body=html.unescape(re.sub(r'<[^<>]+>', ' ', entry.get('body') or '')) if entry.get('html') else entry.get('body','')
    text=' '.join((entry.get('subject','')+' '+(body or '')).split())
    if VERIFY.search(text) or entry.get('kind')=='click_link':
        return 'verified'
    if entry.get('kind')=='use_form' or ACTION.search(text):
        return 'submitted'
    return ''


def threaded_final(s,r,entry,info):
    """A changed subject needs an exact sent Message-ID and an unambiguous sender."""
    ev=info['evidence']
    domain=info['domain']
    return bool(entry['kind']=='unconfirmed' and not entry.get('html') and not entry.get('robot')
                and not entry.get('truncated') and not entry.get('ignored')
                and domain and domain==info['registered'] and domain not in inbound.SHARED_MAIL
                and ev.get('aligned') and ev.get('single') and ev.get('thread')
                and not entry.get('multipart') and not entry.get('delivery_notice')
                and re.fullmatch(r'(?:re: )?(?:your )?(?:privacy|deletion|erasure|data removal) request(?: (?:update|completed|response))?',entry['subject'].strip(),re.I)
                and unique(s,r,domain)
                and re.fullmatch(r'(?:we (?:have )?(?:deleted|erased) all your personal (?:data|information)|we do not hold any personal (?:data|information) (?:about|on) you|we have no records (?:for|about) you)\.?',' '.join(entry['body'].split()),re.I))


def explain(s,r,entry,original,prior):
    """Freeze the intake decision separately from later AI labels or manual changes."""
    kind=entry['kind']
    ev=entry['evidence']
    domain=addresses.plain_domain(addresses.sender(entry['sender']))
    registered=addresses.email_domain(s['brokers'][r['broker']].get('email'))
    refs=set(re.findall(r'req-[a-f0-9]{8}',(entry['subject']+' '+entry['body']).lower()))
    trust='High' if ev.get('aligned') and ev.get('single') else 'Unverified'
    if entry.get('link_reason'):
        why=entry['link_reason']
        if entry.get('link_result') and entry.get('corroborated'):
            trust='Corroborated'
        if kind=='click_link' and not entry.get('step'):
            why+=' Check processing mode, sender evidence and holds.'
    elif entry.get('corroborated'):
        trust='Corroborated'
        why='DKIM matched the unique broker domain, original message ID, subject and reference. No DMARC verdict was available.'
    elif entry.get('explicit'):
        why='Python matched an explicit no-record statement for the supplied identifiers and verified the original thread.'
    elif entry.get('superseded'):
        why='Authenticated final reply matched this request and superseded the earlier refusal.'
    elif kind in ('done','no_record'):
        why='Authenticated original thread with a changed subject' if entry.get('thread_final') else (
             'Authenticated alternate domain, reference and original thread matched' if entry.get('verified_alternate') else 'Authenticated registered domain and request reference matched')
    elif kind=='received':
        why={'away':'Out of office','progress':'Progress update'}.get(entry.get('routine'),'Receipt')+' from an authenticated sender. Deadline retained.'
    elif kind in ('bounced','delayed','unreadable'):
        why='Delivery or message reading problem. Check the original in Gmail.'
    elif prior in ('done','no_record'):
        why='New reply after completion. Check whether the previous outcome still applies.'
    elif entry.get('step'):
        why='Possible verification or form step. Check the original before acting.'
    elif kind=='redirect':
        why='A new destination needs independent verification.'
    elif kind=='refused':
        why='Refusal detected. Review the response before approving any follow-up.'
    elif entry.get('batch_hold'):
        why='An earlier message in this sync still needs review.'
    elif entry.get('processing')=='manual':
        why='Manual processing was selected when the reply arrived.'
    elif entry.get('corroboration_hold'):
        why=entry['corroboration_hold']
    elif ev.get('dkim_fallback') and entry.get('processing')=='assisted':
        why='DKIM matched the sender domain. Assisted mode leaves final outcomes for review.'
    elif not ev.get('aligned') and ev.get('dmarc_absent'):
        why='Gmail did not report DMARC. The additional DKIM or message checks did not pass.'
    elif not ev.get('aligned') or not ev.get('single'):
        why='Sender authentication was missing, ambiguous or unsuccessful.'
    elif refs and refs!={r['ref']}:
        why='Conflicting request references.'
    elif domain!=registered:
        why='Alternate sender did not qualify for automatic handling.'
    elif entry.get('processing')!='autonomous' and entry.get('candidate') in ('done','no_record'):
        why='Assisted mode leaves final outcomes for review.'
    elif not refs and not ev.get('thread'):
        why='No matching request reference or original thread.'
    else:
        why='The wording, request state or existing holds did not allow automatic handling.'
    return dict(original=original,trust=trust,mode=entry['processing'],before=prior,after=r['state'],result=kind,reason=why,
                sender=bool(ev.get('aligned') and ev.get('single')),thread=bool(ev.get('thread')),
                reference='matched' if refs=={r['ref']} else 'conflict' if refs else 'absent')
