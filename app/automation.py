"""Planning runs inside the web process's campaign lock, never the worker."""
import copy
from datetime import timedelta
from unittest.mock import patch
from fuck_data_brokers import clock, outbound, tracker, records
import mode as b
from mailbase import day

def health():
    t=b.now()
    first=t.replace(hour=0,minute=0,second=0,microsecond=0)+timedelta(minutes=b.start())
    upcoming=next((x,label) for d in (0,1) for offset,label in [(0,'Prepare'),(15,'Dispatch'),(30,'Fallback')]
                  if (x:=first+timedelta(days=d,minutes=offset)).timestamp()>t.timestamp())
    return dict(master=b.master(),receive=not (b.CONTROL/'receive-off').exists(),
                worker=b.fresh('heartbeat'),listener=b.receiving() and b.fresh('listening'),
                next=upcoming[0].isoformat() if b.enabled() else None,phase=upcoming[1],
                queued=[k for k in ['sync','run'] if (b.CONTROL/k).exists()])

def ready(s):
    if s.get('gmail_uncertain') or s.get('option_b_dispatch')==day():return []
    return b.eligible(copy.deepcopy(s),forecast=True)[:b.remaining(s)]

def plan(s):
    batch=ready(s)
    def view(m,reason):
        return dict(m,key=s['requests'][m['ref']]['broker'],reason=reason)
    pending=[view(m,'Ready' if m in batch else 'Held or deferred') for m in records.unsent(s)]
    future=copy.deepcopy(s)
    t=b.now().replace(hour=0,minute=0,second=0,microsecond=0)+timedelta(days=1,minutes=b.start())
    tomorrow=[]
    if not s.get('gmail_uncertain'):
        with patch.object(clock,'now',return_value=int(t.timestamp())),patch.object(outbound,'write_draft',return_value=''):
            tracker.chase(future)
            room=b.limit()-len(b.eligible(future,True))
            if room>0:tracker.prepare(future,room)
            for m in b.eligible(future,True)[:b.limit()]:
                tomorrow.append(dict(m,key=future['requests'][m['ref']]['broker'],reason='Projected'))
    import correspondence
    return dict(approvals=correspondence.view(s),pending=pending,tomorrow=tomorrow,batch=batch,token=b.digest(batch),day=day(),
        dispatched=s.get('option_b_dispatch')==day(),uncertain=(s.get('gmail_uncertain') or {}).get('ref'),
        failed=[r['ref'] for r in s['requests'].values() if r['state']=='bounced' or any(m.get('bounced') for m in r.get('desk_out',[])) or 'bounced' in r.get('manual_flags',[])])
