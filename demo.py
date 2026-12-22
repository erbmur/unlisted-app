import json
from pathlib import Path
names=['Orchid Index','Alder Reach','Blue Finch Analytics','Meridian Exchange','Oakline Data','Reed Archive','Holloway Metrics','Westpoint Signals','New Leaf Research','Redwood Ledger','Cascade Atlas','Birchline','Fern Exchange','Evergreen Grid','Lakewood Archive']
items=[]
for i,state in enumerate(['form','sent','sent','acknowledged','done','sent','no_record','done']):
    ref='req-'+str(20261000+i)
    log=['2026-12-01  Request created','2026-12-02  Submitted by email']
    if state!='sent': log+=['2026-12-05  '+dict(form='Referred to preference form',acknowledged='Receipt acknowledged',done='Broker reported deletion',no_record='No record found')[state]]
    if i==2:log+=['2026-12-06  Message could not be verified']
    items.append(dict(ref=ref,state=state,broker=names[i],sent='2026-12-02',due='2027-01-01' if state in ('sent','acknowledged') else None,history=log,review={0:['form'],2:['unconfirmed']}.get(i,[])))
sample=dict(items=items,brokers=[dict(name=n,email=i!=11) for i,n in enumerate(sorted(names))],stats=dict(original_requests_sent=8,brokers_known=len(names),manual_reviews=2,remaining_today=2,daily_cap=5,pending_emails=0,overdue=0))
for r in items:r['key']=r['broker']
for row in sample['brokers']:row['key']=row['name']
sample.update(preview=True,profile=dict(name='Jamie Example',email='privacy@example.org',email2='lookup@example.org',country='United Kingdom',place='uk'),places={'uk':'United Kingdom'},jobs=[],events=[],backups=[],fingerprint='example',config={'start':540,'limit':5},details={r['ref']:dict(subject='Privacy request',body='Please delete the records associated with my account and confirm the result.',sent=[],incoming=[dict(sender='contact@example.org',date='2026-12-05',subject='Your privacy request',body='You can review your advertising preferences on our website.')] if r['state']=='form' else [],queue=[]) for r in items})
sample.update(automation=dict(master=False,receive=True,listener=False,worker=False,next=None,queued=[]),plan=dict(pending=[],batch=[],failed=[],tomorrow=[dict(key=n,broker=n,label="request",to="privacy@example.org",subject="Data removal request",body="Please remove my personal data and confirm the outcome.") for n in names[8:13]]))
for i,r in enumerate(items):
    d=sample['details'][r['ref']]
    if i in (0,3,4,6,7):
        d['sent']=[dict(date=r['sent'],subject=d['subject'],body=d['body'],to='privacy@example.org')]
    if i in (3,4,6,7):
        kind,subject,body={
            'acknowledged':('received','Request received','We received your request and will respond after our review.'),
            'done':('done','Your records have been removed','We have removed the records associated with your details.'),
            'no_record':('no_record','No matching data','We could not find any matching records.')
        }[r['state']]
        d['incoming'].append(dict(date='2026-12-05',subject=subject,body=body,sender='service@example.org',kind=kind,read_local=i!=3))
    if i==0:
        d['incoming'][0].update(kind='use_form',recorded_at='2026-12-07T10:13:00+00:00')
        d['notes']=[dict(date='2026-12-07T11:00:00+00:00',text='Check whether their preferences page also covers deletion.')]
    last=(d['incoming'] or [{}])[-1]
    if last:
        d['senderCheck']=dict(domain='example.org',registered='example.org',domains=[],website=False,reference=False,classification=last['kind'])
    r['thread']=dict(count=len(d['incoming']),unread=sum(not m.get('read_local') for m in d['incoming']),last=last.get('recorded_at',last.get('date','')),subject=last.get('subject',''),sender=last.get('sender',''),notes=len(d.get('notes',[])))
items[0].update(externalStep='submitted',stepRecorded=False)
sample['details'][items[0]['ref']]['incoming'][0]['decision']=dict(original='use_form',result='use_form',mode='assisted',before='sent',after='form',sender=True,reference='matched',thread=True,reason='Possible verification or form step. Check the original before acting.')
from app.insights import summary
from datetime import date
for row in items:
    if row["state"]!="sent": row["history"].append("2026-12-05  Reply: "+{"form":"use_form","acknowledged":"received"}.get(row["state"],row["state"])+".")
sample["analytics"]=summary(items,6,5,date(2026,12,16),date(2026,12,15))
sample["routingTasks"]=dict(inbox="Inbox classification",receipt="Routine acknowledgements",refusal="Complex refusals",legal="Legal interpretation",draft="Drafting responses",rewrite="Rewriting emails")
sample["ai"]=dict(model="Offline example",endpoint="offline demo")
for d in sample["details"].values():
    if d["incoming"]: d["excerpt"]=d["incoming"][-1]["body"]
html=Path('app/index.html').read_text().replace('<link rel="icon" href="/icon.svg">','').replace('<link rel="stylesheet" href="/style.css">','<style>'+Path('app/style.css').read_text()+'</style>').replace('<script src="/desk.js"></script>','<script>'+Path('app/desk.js').read_text().replace('sample=null;', 'sample='+json.dumps(sample)+';')+'</script>')
Path('Unlisted-Demo.html').write_text(html)
