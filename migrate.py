"""Offline state merge for a single FDB campaign and its preview."""
import json, sys, re
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

def unique(items):
    result={}
    for k,v in items:
        if k in result: raise ValueError('Duplicate JSON key')
        result[k]=v
    return result

def load(path):
    return json.loads(path.read_text(),object_pairs_hook=unique)

def require(condition,text):
    if not condition: raise ValueError(text)

def merge(s,old,checked):
    p=s['profile']
    require(p==old['profile'],'Profiles differ. Compare the preview and FDB before switching.')
    require(p.get('reply_only') is True and p.get('email2') and not p.get('alias_domain')
            and p['email'].endswith('@gmail.com') and checked['email']==p['email'],'Check the dedicated Gmail profile and test Gmail in Settings.')
    require(not any(x.get('gmail_uncertain') for x in (s,old)),'Reconcile uncertain delivery first.')
    require(s['brokers'] and set(old['requests'])<=set(s['requests']),'Missing source brokers or request history.')
    active=set()
    for ref,r in s['requests'].items():
        k=r['broker']
        require(ref==r['ref'] and re.fullmatch('req-[0-9a-f]{8}',ref) and k in s['brokers'],'Invalid reference or missing broker.')
        if r['state'] not in ('done','no_record'):
            canonical=s['brokers'][k].get('same_as') or k
            require(canonical not in active,'Duplicate active broker request.')
            active.add(canonical)
        r.pop('desk_approval',None)
        if ref in old['requests']:
            prior=old['requests'][ref]
            require(prior['broker']==k and prior.get('sent_at')==r.get('sent_at'),'Conflicting sender history for '+ref)
            for field in ('desk_in','desk_out'):
                for msg in prior.get(field,[]):
                    if msg not in r.setdefault(field,[]):r[field].append(msg)
    queued=set()
    for m in s.get('mail',[]):
        item=m['ref'],m['label']
        require(item[0] in s['requests'] and item not in queued,'Invalid or repeated queued message.')
        queued.add(item)
    counts=s.setdefault('gmail_attempts',{})
    for state in (s,old):
        for date,n in state.get('gmail_attempts',{}).items():
            require(isinstance(n,int) and n>=0,'Invalid attempt count')
            counts[date]=max(counts.get(date,0),n)
    london=ZoneInfo('Europe/London')
    today=datetime.now(london).date().isoformat()
    sent=sum(bool(r.get('sent_at')) and datetime.fromtimestamp(r['sent_at'],london).date().isoformat()==today for r in s['requests'].values())
    counts[today]=max(sent,counts.get(today,0))
    for key in ('option_b_dispatch','option_b_prepared'):
        if old.get(key)==today:s[key]=today
    s['skip']=sorted(set(s.get('skip',[]))|set(old.get('skip',[])))
    s['desk_log']=(old.get('desk_log',[])+s.get('desk_log',[]))[:200]
    print('Requests',len(s['requests']),'• Active',len(active),'• Attempts today',counts[today],'• Dispatched today',s.get('option_b_dispatch')==today)
    return s

if __name__=='__main__':
    src=Path('../fdb/data')
    try:
        state=merge(load(src/'state.json'),load(Path('data/state.json')),load(Path('control/checked.json')))
        if len(sys.argv)>1:
            (Path(sys.argv[1])/'data/state.json').write_text(json.dumps(state))
    except (ValueError,TypeError,KeyError,OSError) as exc:
        raise SystemExit('Migration stopped • '+str(exc))
