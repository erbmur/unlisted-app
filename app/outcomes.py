"""Conservative cross-domain handling. No network, model, sending or drafting."""
import html
import re
from urllib.parse import urlsplit

import mode as b
import processing
import threads, verdict, link_context
from fuck_data_brokers import addresses, inbound, person, records, replies

FINAL = ('done', 'no_record')
CLEAR = FINAL + ('received',)
WAITING = ('sent', 'acknowledged')


def sites(broker):
    domains = set()
    for key in ('website', 'rights_url'):
        try:
            u = urlsplit(addresses.web_address(broker.get(key)))
            if u.hostname and not u.username and not u.password:
                domains.add(u.hostname.removeprefix('www.'))
        except ValueError:
            continue
    return domains


def headers(msg, r):
    # Use only Gmail's first Authentication-Results, never ARC or quoted text.
    sender = addresses.sender(msg['From'])
    domain = addresses.plain_domain(sender)
    single = (len(msg.get_all('From', [])) == 1 and not msg['From'].defects
              and len(msg['From'].addresses) == 1 and len(msg.get_all('Subject', [])) == 1)
    parent = str(msg.get('In-Reply-To', '')).strip()
    thread = bool(len(msg.get_all('In-Reply-To', [])) == 1
                  and re.fullmatch(r'<[^<>\s]+@[^<>\s]+>', parent)
                  and parent in (r.get('sent_ids') or []))
    auth = ' '.join(str(msg.get('Authentication-Results', '')).lower().split())
    checks = {k:'unknown' for k in ('dkim','spf','dmarc')}
    aligned = set()
    seen=set()
    clean=bool(single and domain and len(msg.get_all('Authentication-Results',[]))==1)
    signer=''
    # Only missing DMARC or explicit none can qualify. A parse error is not absence.
    parts = auth.split(';')
    if parts[0].strip() == 'mx.google.com' and domain and single:
        for part in parts[1:]:
            raw_part=part
            part = re.sub(r'\([^()]*\)', ' ', part).strip()
            m = re.match(r'(spf|dkim|dmarc)=(\w+)\b', part)
            if (not m and re.search(r'\b(?:spf|dkim|dmarc)\b',raw_part)) or '(' in part or ')' in part:
                clean=False
            if not m or '(' in part or ')' in part:
                continue
            k, value = m.groups()
            if (k in seen or not re.match(r'^(spf|dkim|dmarc)=\w+(?:\s|$)',part)
                    or re.search(r'\b(?:dkim|spf|dmarc)\s*=',part[m.end():])
                    or value not in {'dkim':('pass',),'spf':('pass','none'),'dmarc':('none',)}[k]):
                clean=False
            seen.add(k)
            if k=='dkim' and value=='pass':
                ids=re.findall(r'\sheader\.([di])=(\S+)',part)
                if (ids and len(dict(ids))==len(ids)
                        and all((v if key=='d' else v.rpartition('@')[2] if '@' in v else '')==domain
                                for key,v in ids)):
                    signer=domain
            if value not in ('pass','fail','softfail','none','neutral','temperror','permerror'):
                continue
            checks[k] = value
            field = {'dkim':r'header\.[id]', 'spf':r'smtp\.mailfrom', 'dmarc':r'header\.from'}[k]
            prefix = '' if k == 'dmarc' else r'(?:[^\s@]*@)?'
            if value == 'pass' and re.search(r'\s'+field+'='+prefix+re.escape(domain)+r'(?:\s|$)',part):
                aligned.add(k)
    passed = ('dmarc' in aligned and checks['dmarc']=='pass'
              and any(k in aligned and checks[k]=='pass' for k in ('dkim','spf'))
              and not inbound.fails_sender_checks(msg))
    absent=('dmarc' not in seen and not re.search(r'\bdmarc\b',auth) and parts[0].strip()=='mx.google.com')
    fallback=bool(clean and signer and (absent or checks['dmarc']=='none') and not inbound.fails_sender_checks(msg))
    return dict(thread=thread, authentication=checks, aligned=passed, single=single,
                dkim_domain=signer, dkim_fallback=fallback, dmarc_absent=absent)


def inspect(s, r):
    broker = s['brokers'][r['broker']]
    trusted = s.get('desk_domains',{}).get(r['broker'],[])
    entry = (r.get('desk_in') or [{}])[-1]
    sender = addresses.sender(entry.get('sender'))
    domain = addresses.plain_domain(sender)
    own = addresses.email_domain(broker.get('email'))
    evidence = entry.get('evidence',{})
    safe_domain = bool(domain and '.' in domain and domain not in inbound.SHARED_MAIL
                       and domain not in {addresses.email_domain(v) for v in person.own_emails(s['profile'])}
                       and evidence.get('single',True))
    subject = entry.get('subject','')
    body = entry.get('body') or ''
    refs = set(re.findall(r'req-[a-f0-9]{8}', (subject+' '+body).lower()))
    match = refs == {r['ref']} and r['ref'] in subject.lower()
    plain = html.unescape(re.sub(r'<[^<>]+>', ' ', body)) if entry.get('html') else body
    classification = 'unavailable'
    if plain and not entry.get('truncated') and len(plain)<=replies.READ_LIMIT:
        try:
            words = replies.without_our_words(plain,replies.our_letters(s,r))
            classification = replies.classify(words,s.get('learned',()))
            if classification in FINAL and replies.left_out(person.for_broker(s['profile'],broker),words,r['body']):
                classification = 'partial'
        except (KeyError,TypeError,ValueError):
            classification = 'unavailable'
    if entry.get('routine') in ('received','progress'):
        classification='received'
    elif entry.get('routine')=='away':
        classification='out_of_office'
    original = r.get('subject','')
    subject_match = bool(original and ' '.join(re.sub(r'(?i)^(?:re:\s*)+', '', subject).split()).casefold()
                         == ' '.join(original.split()).casefold())
    website = domain in sites(broker)
    approved = domain in trusted
    strong = bool(safe_domain and match and (website or approved) and evidence.get('thread')
                  and evidence.get('aligned') and entry.get('kind')=='stranger'
                  and not entry.get('html') and not entry.get('ignored') and not entry.get('truncated'))
    explicit=bool(classification=='unclear' and entry.get('candidate')=='unclear' and not entry.get('html')
                  and verdict.plain_result(body) and not replies.left_out(person.for_broker(s['profile'],broker),body,r['body']))
    if explicit:
        classification='no_record'
    link=link_context.read(entry)
    if link.get('kind') and classification=='click_link':
        classification=link['kind']
    return dict(link=link,explicit=explicit,domain=domain, registered=own, website=website, approved=approved,
                domains=trusted, remember=safe_domain and not approved and domain!=own,
                reference=match, subject=subject_match, evidence=evidence, classification=classification,
                strong=strong, canReplay=bool(not link and match and classification in CLEAR
                    and not entry.get('ignored') and entry.get('kind') not in ('bounced','delayed','unreadable')))


def apply(s, r, kind, reason):
    if kind in FINAL:
        records.clear_mail(s,lambda item:item['ref']==r['ref'],sent=False)
        r['state']=kind
        r['settled_at']=int(b.time.time())
    elif kind in ('received','waiting'):
        if r['state'] not in WAITING:
            raise ValueError('Only open waiting requests can change receipt status.')
        r['state']='acknowledged' if kind=='received' else 'sent'
    else:
        raise ValueError('Unsupported outcome.')
    r.pop('desk_approval',None)
    if kind!='waiting':
        records.log(r,'Reply: '+kind+'.')
    records.log(r,reason+' • '+kind)
    if kind in FINAL:
        r.pop('desk_resolved',None)
    else:
        # Resolve this review visibly without removing any sending holds.
        r['desk_resolved']=b.digest([b.reasons(s,r),len(r.get('log',[])),len(r.get('desk_in',[]))])



# A previous refusal and its rejected draft are historical, not sender evidence.
REFUSAL_FLAGS = {'answered', 'refused', 'reply_rejected'}
QUALIFIED = re.compile(
    r'\b(?:except|excluding|unless|however|although|but|if|only|partial\w*|still|retain\w*|'
    r'pending|cannot|unable|declin\w*|refus\w*|denied|will delete|verify|verification|'
    r'click|action required|please (?:provide|submit|reply|confirm)|opt.out|suppression)\b|\?',re.I)


def followup(s,r,saved=False):
    """Return a final outcome only for the latest authenticated reply after refusal."""
    messages=r.get('desk_in',[])
    if (r['state'] not in ('answered','refused') or not r.get('sent_at') or r.get('via')=='form'
            or s.get('gmail_uncertain') or r.get('late_reply') or r.get('desk_requeue')
            or set(r.get('answers',[]))-{'refused'} or len(messages)<2
            or any(m['ref']==r['ref'] for m in s.get('mail',[]))):
        return ''
    flags=set(b.reasons(s,r))
    allowed=REFUSAL_FLAGS|({'unclear'} if saved else set())
    if flags-allowed or 'refused' not in flags or (saved and (not b.review(s,r) or 'unclear' not in flags)):
        return ''
    previous,entry=messages[-2:]
    if (previous.get('kind')!='refused' or entry.get('kind')!='unclear'
            or not entry.get('raw_hash') or entry.get('candidate') not in FINAL
            or entry.get('html') or entry.get('ignored') or entry.get('truncated')
            or entry.get('delivery_notice') or entry.get('batch_hold') or processing.step_hint(entry)):
        return ''
    info=inspect(s,r)
    ev=info['evidence']
    domain=info['domain']
    body=entry.get('body') or ''
    refs=set(re.findall(r'req-[a-f0-9]{8}',(entry.get('subject','')+' '+body).lower()))
    if (not domain or domain!=info['registered'] or domain in inbound.SHARED_MAIL
            or not ev.get('aligned') or not ev.get('single') or refs!={r['ref']}
            or not (ev.get('thread') or info['reference'])
            or info['classification']!=entry['candidate']):
        return ''
    # Never promote a quoted claim, a qualified answer or a custom learned phrase alone.
    fresh=re.split(r'(?im)^\s*(?:>|From:|On .{1,300} wrote:|-----Original Message)|_{5,}',body)[0]
    plain=' '.join(fresh.split())
    if (not plain or QUALIFIED.search(plain) or replies.classify(plain)!=info['classification']
            or (not ev.get('thread') and r['ref'] not in plain.lower())):
        return ''
    return info['classification']


def settle_followup(s,r,kind,saved=False):
    reason='Reviewed saved follow-up' if saved else 'Automatic authenticated follow-up'
    apply(s,r,kind,reason+' superseded the earlier refusal')
    processing.log(s,r,reason+' · '+kind.replace('_',' '))


def corroboration(s,r,entry,info,saved=False):
    """Narrow exception for final outcomes only. Never promote the general aligned flag."""
    ev=info['evidence']
    domain=info['domain']
    if (not ev.get('dkim_fallback') or not ev.get('single') or not ev.get('thread')
            or ev.get('authentication',{}).get('dkim')!='pass'
            or ev.get('authentication',{}).get('dmarc')!=('unknown' if ev.get('dmarc_absent') else 'none')):
        return 'Requires a verified DKIM domain and original message ID.'
    if (not domain or domain!=info['registered'] or domain!=ev.get('dkim_domain')
            or domain in inbound.SHARED_MAIL or not processing.unique(s,r,domain)
            or domain in {addresses.email_domain(v) for v in person.own_emails(s['profile'])}
            or any(k!=r['broker'] and addresses.email_domain(row.get('email'))==domain
                   for k,row in s['brokers'].items())):
        return 'Sender must match one unique registered broker domain.'
    if not info['reference'] or not info['subject']:
        return 'Original subject and request reference must both match.'
    if (r['state'] not in WAITING or not r.get('sent_at') or r.get('via')=='form'
            or r.get('answers') or r.get('late_reply') or r.get('desk_requeue')
            or s.get('gmail_uncertain') or any(m['ref']==r['ref'] for m in s.get('mail',[]))):
        return 'Request state or outstanding mail requires review.'
    flags=set(b.reasons(s,r))
    if saved:
        if (flags!={'unclear'} or not b.review(s,r) or not entry.get('clear_before')
                or entry.get('decision',{}).get('result')!='unclear'):
            return 'Existing holds or incomplete decision history.'
    elif flags:
        return 'An existing review hold requires attention.'
    if (entry.get('kind')!='unclear' or not entry.get('raw_hash')
            or any(entry.get(k) for k in ('robot','html','truncated','ignored','batch_hold','delivery_notice','step'))
            or processing.step_hint(entry) or info['classification'] not in FINAL
            or entry.get('candidate')!=info['classification']):
        return 'Only a clear, complete final reply qualifies.'
    fresh=re.split(r'(?im)^\s*(?:>|From:|On .{1,300} wrote:|-----Original Message)|_{5,}',entry['body'])[0]
    plain=' '.join(fresh.split())
    if not plain or QUALIFIED.search(plain) or replies.classify(plain)!=info['classification']:
        return 'The unquoted reply needs review.'
    return ''


def settle_corroborated(s,r,kind,saved=False):
    reason=('Reviewed saved' if saved else 'Automatic')+' corroborated reply · DKIM domain, original thread and reference matched'
    apply(s,r,kind,reason)
    processing.log(s,r,reason+' · '+kind.replace('_',' '))


def settle_link(s,r,kind,saved=False):
    info=inspect(s,r)
    if info['link'].get('kind')!=kind or info['classification']!=kind:
        raise ValueError('The linked reply has changed.')
    why=('Reviewed saved reply' if saved else 'Automatic')+' · '+info['link']['reason']
    apply(s,r,kind,why)
    processing.log(s,r,why)


def candidates(s):
    rows=[]
    for ref,r in s['requests'].items():
        kind=followup(s,r,saved=True)
        basis='refusal'
        if not kind and r.get('desk_in') and r['state'] in WAITING:
            entry=r['desk_in'][-1]
            if entry.get('kind')=='click_link':
                info=inspect(s,r)
                if (info['link'].get('kind') and info['classification']==info['link']['kind']
                        and verdict.eligible(s,r,entry,info,True)):
                    rows.append(dict(ref=ref,basis='link',broker=s['brokers'][r['broker']]['name'],
                                     kind=info['classification'],reason=info['link']['reason'],
                                     token=b.digest([r,'link',info['link'],s['brokers'][r['broker']]])))
                continue
            if entry.get('kind')!='unclear':
                continue
            info=inspect(s,r)
            if info['explicit'] and verdict.eligible(s,r,entry,info,True):
                kind='no_record'
                basis='explicit'
            elif entry.get('evidence',{}).get('dkim_fallback'):
                if not corroboration(s,r,entry,info,saved=True):
                    kind=info['classification']
                    basis='corroborated'
        if kind:
            rows.append(dict(ref=ref,basis=basis,broker=s['brokers'][r['broker']]['name'],kind=kind,
                             token=b.digest([r,basis,kind,s['brokers'][r['broker']]])))
    return rows



def process(s,r,entry,result):
    if result['kind']=='click_link':
        info=inspect(s,r)
        link=info['link']
        if not link:
            return
        entry['link_reason']=link['reason']
        entry['link_conflict']=link['purpose']=='conflict'
        if link.get('kind'):
            entry['step']=''
            if (processing.level(s)=='autonomous' and info['classification']==link['kind']
                    and verdict.eligible(s,r,entry,info,False)):
                settle_link(s,r,link['kind'])
                entry.update(kind=link['kind'],link_result=True,corroborated=not info['evidence'].get('aligned'))
                result.update(kind=link['kind'],meaning=replies.MEANING[link['kind']])
        return
    if processing.level(s)=='autonomous':
        final=followup(s,r)
        if final:
            settle_followup(s,r,final)
            entry.update(kind=final,superseded=True)
            result.update(kind=final,meaning=replies.MEANING[final])
            return
    if (r['state'] not in WAITING or s.get('gmail_uncertain') or processing.level(s)=='manual'
            or result['kind'] not in ('stranger','unconfirmed','unclear')):
        return
    if entry.get('step') or entry.get('delivery_notice'):
        return
    info=inspect(s,r)
    kind=info['classification']
    entry['clean_intake']=not bool(b.reasons(s,r))
    if info['explicit']:
        if processing.level(s)=='autonomous' and verdict.eligible(s,r,entry,info,False):
            verdict.settle(s,r)
            entry.update(kind=kind,explicit=True,corroborated=not info['evidence'].get('aligned'))
            result.update(kind=kind,meaning=replies.MEANING[kind])
        return
    if info['evidence'].get('dkim_fallback'):
        entry['clear_before']=not bool(b.reasons(s,r))
        entry['corroboration_hold']=corroboration(s,r,entry,info)
        if processing.level(s)=='autonomous' and not entry['corroboration_hold']:
            settle_corroborated(s,r,kind)
            entry.update(kind=kind,corroborated=True)
            result.update(kind=kind,meaning=replies.MEANING[kind])
            return
    routine=processing.regular(s,r,entry,info)
    if routine and not b.reasons(s,r):
        processing.record(s,r,entry,routine,'Python')
        entry.update(kind='received',routine=routine)
        result.update(kind='received',meaning='Deadline retained')
        return
    direct=(entry.get('candidate')==kind and info['reference'] and info['domain']==info['registered']
            and info['evidence'].get('aligned') and not entry.get('html'))
    threaded=kind in FINAL and processing.threaded_final(s,r,entry,info)
    if (processing.level(s)=='autonomous' and (info['strong'] or direct or threaded) and kind in FINAL and not b.reasons(s,r)
            and r.get('via')!='form' and not r.get('answers')
            and r.get('sent_at') and not any(x['ref']==r['ref'] for x in s.get('mail',[]))):
        apply(s,r,kind,'Automatic sender check passed')
        processing.log(s,r,'Python · '+kind.replace('_',' '))
        entry.update(kind=kind,verified_alternate=info['strong'],thread_final=threaded)
        result.update(kind=kind,meaning=replies.MEANING[kind])


def decide(s,r,queue,d):
    info=inspect(s,r)
    if d.get('revision')!=threads.revision(r,queue) or d.get('check')!=b.digest(info):
        raise ValueError('Message or sender evidence changed. Reopen the conversation.')
    action=d.get('choice')
    if action=='forget':
        if d.get('domain') not in info['domains']:
            raise ValueError('Unknown domain.')
        info['domains'].remove(d['domain'])
        records.log(r,'Removed a broker-specific sender domain.')
        return 'Domain approval removed'
    if (not r.get('sent_at') or r['state'] in FINAL+('draft','bounced',)
            or s.get('gmail_uncertain') or (b.CONTROL/'run').exists()):
        raise ValueError('Check delivery, queued dispatch and current state first.')
    if action=='ignore':
        if not r.get('desk_in'):
            raise ValueError('No saved reply.')
        r['desk_in'][-1]['ignored']=True
        r.pop('desk_approval',None)
        records.log(r,'Latest reply ignored by user. Holds retained.')
        r['desk_resolved']=b.digest([b.reasons(s,r),len(r.get('log',[])),len(r['desk_in'])])
        return 'Message ignored. Campaign state unchanged'
    if action in ('replay','remember'):
        if not info['canReplay'] or (action=='remember' and not info['remember']):
            raise ValueError('This reply needs an explicit manual decision.')
        if action=='remember':
            s.setdefault('desk_domains',{}).setdefault(r['broker'],[]).append(info['domain'])
            records.log(r,'Approved a sender domain for this broker.')
        kind=info['classification']
        apply(s,r,kind,'User verified sender and reprocessed saved reply')
    else:
        kind=action
        apply(s,r,kind,'Manual outcome')
    if kind=='received' and r.get('desk_in'):
        last=r['desk_in'][-1]
        if processing.ticket(last):
            r.setdefault('their_ref',processing.ticket(last))
        if (len(r['desk_in'])==1 and last.get('kind') in processing.ROUTINE
                and set(b.reasons(s,r))=={last['kind']} and not r.get('via')):
            r['manual_flags']=[x for x in r.get('manual_flags',[]) if x!=last['kind']]
            records.log(r,'User verified receipt. Reminder hold removed.')
            r.pop('desk_resolved',None)
    processing.log(s,r,'Reviewed · '+kind.replace('_',' '))
    return 'Recorded '+kind.replace('_',' ')+'. No email sent'
