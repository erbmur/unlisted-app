"""Human-approved contact routing. No model output is ever used as a recipient."""
import html
import re
from unittest.mock import patch
from fuck_data_brokers import roster, records, person, outbound
import mode as b

LOCAL = r'[a-zA-Z0-9_+%-]+(?:\.[a-zA-Z0-9_+%-]+)*'
HOST = r'[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?'
EMAIL = LOCAL + '@(?:' + HOST + r'\.)+[a-zA-Z]{2,63}'
REDIRECT = re.compile(r'\b(?:incorrect|wrong) (?:e-?mail )?address|\b(?:re-?send|re-?submit|forward|direct(?:ed)?)\b.{0,100}\b(?:request|inquir|address|privacy|to\b)',re.I|re.S)
ROUTING = {'moved','redirect','redirected','unclear','unconfirmed','stranger','unknown','check_address'}


def candidate(text, ai=False):
    plain=html.unescape(re.sub(r'<[^>]{1,500}>',' ',text))
    plain=re.split(r'(?im)^\s*(?:>|On .{1,300} wrote:|From:|-----Original Message)|_{5,}',plain)[0]
    if not ai and not REDIRECT.search(plain):
        return ''
    found={m.lower() for m in re.findall(r"(?<![\w.+%/@=-])"+EMAIL+r"(?![\w@-]|\.\w)",plain)}
    return found.pop() if len(found)==1 else ''


def refresh(s):
    # Overlay before roster.take can convert drafts into forms or discard mail.
    original=roster.take
    def take(state,found):
        found=dict(found)
        for key,row in state['brokers'].items():
            if row.get('desk_override') and key in found:
                row['desk_registry']=found[key].get('email','')
                found[key]=dict(found[key],email=row['desk_override'])
        return original(state,found)
    with patch.object(roster,'take',take):
        return roster.load_brokers(s)


def view(row):
    return dict(active=row.get('email',''),registry=row.get('desk_registry',row.get('email','')),
                custom=row.get('desk_override',''),stamp=b.digest(row))


def suggestion(s,r,analysis):
    if not r.get('desk_in'):
        return ''
    entry=r['desk_in'][-1]
    if entry.get('truncated'):
        return ''
    addr=candidate(entry.get('body',''),(analysis or {}).get('category')=='redirect')
    own=s.get('profile') or {}
    if any(addr and addr in str(value).lower() for value in own.values()):
        return ''
    return addr


def change(s,d):
    key=d['key']
    row=s['brokers'][key]
    current=view(row)
    action=d['action']
    if action not in ('save','restore','requeue') or current['stamp']!=d.get('stamp'):
        raise ValueError('Contact changed. Reopen the broker.')
    if s.get('gmail_uncertain') or row.get('same_as') or row.get('unseen'):
        raise ValueError('Resolve delivery or directory checks first.')
    addr=current['registry'] if action=='restore' else d['address'].strip()
    if addr and (len(addr)>254 or len(addr.split('@')[0])>64 or not re.fullmatch(EMAIL,addr)):
        raise ValueError('Enter a single valid email address.')
    if not addr and action!='restore':
        raise ValueError('Enter a privacy email address.')
    linked=[r for r in s['requests'].values() if r['broker']==key]
    if any(m['ref']==r['ref'] for r in linked for m in s.get('mail',[])):
        raise ValueError('Review queued follow-ups before changing the contact.')
    drafts=[r for r in linked if r['state']=='draft' and r.get('via')!='form']
    if drafts and not addr:
        raise ValueError('Cannot remove the address of a queued draft.')
    if action=='requeue':
        r=s['requests'][d['ref']]
        queue=[m for m in records.unsent(s) if m['ref']==r['ref']]
        if d.get('revision')!=b.digest([r,queue]) or r['broker']!=key:
            raise ValueError('Conversation changed. Review it again.')
        if (key in s.get('skip',[]) or key.startswith('app-') or r.get('via')=='form'
                or not r.get('sent_at') or r['state'] not in ('sent','acknowledged','draft')
                or r.get('answers') or r.get('reminded') or set(b.reasons(s,r))-ROUTING
                or any(x is not r for x in drafts) or r.get('desk_requeue')):
            raise ValueError('Request already queued or blocked. Check the request and Outbox.')
        sent=[m for m in r.get('desk_out',[]) if m.get('label')=='request' and not m.get('bounced')]
        if not sent or any(m['to'].lower()==addr.lower() for m in sent):
            raise ValueError('Choose a new address for a previously sent request.')
        original=sent[-1]
        if (original['subject'],original['body'])!=(r.get('subject'),r.get('body')) or r['ref'] not in original['subject']:
            raise ValueError('Original letter changed. Review it first.')
        r.update(state='draft',manual_flags=[],desk_routed_log=len(r.get('log',[])))
        r.pop('desk_resolved',None)
        records.log(r,'Approved original letter for redelivery to a verified contact.')
        drafts=[r]
    if action=='restore':
        row.pop('desk_override',None)
        row.pop('desk_registry',None)
    else:
        row.update(desk_registry=current['registry'],desk_override=addr)
    row['email']=addr
    for item in linked:
        item.pop('desk_approval',None)
        item.pop('desk_requeue',None)
    for item in drafts:
        item['draft']=outbound.write_draft(person.for_broker(s['profile'],row),addr,item['subject'],item['body'],item['ref'],'request')
    if action=='requeue':
        message=next(m for m in records.unsent(s) if m['ref']==r['ref'])
        r['desk_requeue']=b.digest(message)
        return r['ref']+' • Original letter queued for the next eligible dispatch'
    return row['name']+(' • Registry contact restored' if action=='restore' else ' • Contact saved')
