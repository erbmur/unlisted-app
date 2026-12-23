import traceback, sys, time, json, os
from pathlib import Path
import httpx
import mode as b
import housekeeping, threading, correspondence
house_wake=threading.Event()
import local_ai, outcomes, processing
from fuck_data_brokers import inbound,tracker,storage
from mailbase import validate, deliver, day

class CheckedInbox(__import__('imaplib').IMAP4_SSL):
    def search(self, *args):
        status,data=super().search(*args)
        if status!='OK' or not data or data[0] is None:
            raise OSError('IMAP search failed')
        return status,data

    def fetch(self,*args):
        status,data=super().fetch(*args)
        if status!='OK' or not data or not any(isinstance(x,tuple) for x in data):
            raise OSError('IMAP fetch failed')
        return status,data


import contacts, editor

def run(s,key,minute,live,manual=None):
    validate(s)
    missing=[]
    from unittest.mock import patch
    import email,email.policy
    original=inbound.read_message
    upstream=inbound.replies.read_reply
    def gated(state,ref,text):
        row=state['requests'][ref]
        if row['state'] in housekeeping.FINAL:
            return dict(ref=ref,broker=state['brokers'][row['broker']]['name'],kind='unclear',answer=None,meaning='Review later reply')
        words=inbound.replies.without_our_words(text,inbound.replies.our_letters(state,row))
        kind=inbound.replies.classify(words,state.get('learned',()))
        if kind=='moved' or (kind!='bounced' and contacts.candidate(words)):
            return dict(ref=ref,broker=state['brokers'][row['broker']]['name'],kind='redirect',answer=None,
                        meaning='Verify the suggested address before resending')
        if (kind=='click_link' and processing.level(state)!='manual'
                and outcomes.link_context.read(dict(kind=kind,body=text))):
            # Defer link decisions until the complete message and sender evidence are available.
            return dict(ref=ref,broker=state['brokers'][row['broker']]['name'],kind=kind,answer=None,
                        meaning='Check whether action is required',candidate=kind)
        if kind=='bounced':
            return upstream(state,ref,text)
        if (processing.level(state)=='manual' or kind in outcomes.CLEAR+('unclear',)):
            # Defer changes until the original message headers have been checked.
            return dict(ref=ref,broker=state['brokers'][row['broker']]['name'],kind='unclear',answer=None,
                        meaning='Check the reply',candidate=kind)
        result=upstream(state,ref,text)
        editor.tailor(state,row,words,result)
        return result
    pending_reviews=set()
    def capture(*args,**kwargs):
        previous={k:r['state'] for k,r in s['requests'].items()}
        result=original(*args,**kwargs)
        if result and result.get('ref') in s['requests']:
            r=s['requests'][result['ref']]
            correspondence.cancel(s,r['ref'],'new incoming message')
            if previous.get(result['ref']) in housekeeping.FINAL:
                r['late_reply']=True
                r.pop('desk_resolved',None)
            r.pop('desk_approval',None)
            try:
                msg=email.message_from_bytes(args[7],policy=email.policy.default)
                part=msg.get_body(('plain','html'))
                body=str(part.get_content()) if part else 'No text part'
                entry=dict(raw_hash=housekeeping.sha(args[7]),mid=str(msg.get('Message-ID','')).strip()[:250],subject=str(msg.get('subject',''))[:300],sender=str(msg.get('from',''))[:300],body=body[:16000],truncated=len(body)>16000,
                           date=b.now().date().isoformat(),recorded_at=b.now().isoformat(timespec='seconds'),
                           kind=result.get('kind','unknown'),read_local=False)
                r['desk_in']=(r.get('desk_in',[])+[entry])[-10:]
                entry['reply_epoch']=correspondence.settings(s).get('generation')
                entry['robot']=bool(msg.get('Auto-Submitted','no').lower()!='no' or msg.get('List-Id')
                                    or msg.get('Precedence') or msg.get('Reply-To') or msg.get('List-Unsubscribe'))
                entry['processing']=processing.level(s)
                entry['html']=bool(part and part.get_content_subtype()=='html')
                entry['truncated'] |= len(str(msg.get('from','')))>300 or len(str(msg.get('subject','')))>300
                entry['evidence']=outcomes.headers(msg,r)
                entry['multipart']=msg.is_multipart()
                entry['delivery_notice']=args[6]=='bounce' or any(x.get_content_type()=='message/delivery-status' for x in msg.walk())
                original_kind=entry['kind']
                if result.get('candidate'):
                    entry['candidate']=result['candidate']
                entry['step']=processing.step_hint(entry)
                if (r['state'] in outcomes.WAITING and entry['kind'] in ('stranger','unconfirmed','unclear')
                        and contacts.candidate(body)):
                    entry['kind']=result['kind']='redirect'
                elif r['ref'] in pending_reviews:
                    entry['batch_hold']=True
                else:
                    outcomes.process(s,r,entry,result)
                entry['decision']=processing.explain(s,r,entry,original_kind,previous.get(r['ref']))
                if entry.get('link_conflict') and entry.get('processing')=='autonomous':
                    local_ai.mark(entry)
                if entry['kind']=='redirect' or (entry['kind']=='refused' and local_ai.config().get('routes')):
                    local_ai.mark(entry)
                if entry['kind'] in ('unclear','unconfirmed','stranger','unknown'):
                    if outcomes.inspect(s,r)['classification'] not in outcomes.CLEAR:
                        local_ai.mark(entry)
            except Exception:
                r.pop('desk_resolved',None)
            if result.get('kind') not in ('received','done','no_record'):
                pending_reviews.add(r['ref'])
        return result
    with patch.object(inbound,'read_message',capture), patch.object(inbound.replies,'read_reply',gated):
        events=inbound.inbox(s,password=key,missing=missing,connect=CheckedInbox)
    if missing:
        raise RuntimeError('INBOX unavailable')
    for event in events:
        if event.get("kind")=="bounced": s["mail_bounces"]=s.get("mail_bounces",0)+1
        totals=s.setdefault("reply_totals",{}).setdefault(day(),dict(replies=0,reported=0))
        if event.get("kind") not in ("unconfirmed","unreadable","bounced","delayed"):
            totals["replies"]+=1
            totals["reported"]+=int(event.get("kind")=="done" and s["requests"].get(event.get("ref"),{}).get("state")=="done")
        r=s['requests'].get(event.get('ref'))
        kind=event.get('kind','unknown')
        if r:
            r.pop('desk_requeue',None)
            r.pop('desk_approval',None)
            r.pop('desk_resolved',None)
            b.note(s,r['ref']+' • '+kind)
        if r and kind not in ('received','done','no_record'):
            r['manual_flags']=sorted(set(r.get('manual_flags',[])+[kind]))
    correspondence.clean(s)
    storage.save(s)
    result=dict(processed=len(events),created=0,accepted=0,reminders=0)
    if s.get('gmail_uncertain'):
        result['paused']='uncertain_delivery'
    elif manual is not None:
        import automation
        batch=automation.ready(s)
        def allowed():
            return b.enabled() and manual['expires']>time.time() and manual['day']==day() and (b.CONTROL/'cutover').exists()
        if batch and allowed() and b.digest(batch)==manual['token']:
            s['option_b_dispatch']=day()
            storage.save(s)
            done=deliver(s,batch,key,allowed)
            result['accepted']=sum('(bounced' not in item for item in done)
        else:
            result['paused']='Queue changed, disabled or expired'
    elif live:
        result['reminders']=len(tracker.chase(s)['reminders'])
        batch=b.eligible(s)
        if b.start()<=minute<b.start()+60 and s.get('option_b_prepared')!=day():
            room=b.remaining(s)-len(batch)
            if room>0:
                result['created']=len(tracker.prepare(s,room))
            s['option_b_prepared']=day()
            batch=b.eligible(s)
        storage.save(s)
        if b.start()+15<=minute<b.start()+60 and batch and s.get('option_b_dispatch')!=day():
            s['option_b_dispatch']=day()
            storage.save(s)
            done=deliver(s,batch,key,lambda:b.enabled() and b.start()+15<=b.now().hour*60+b.now().minute<b.start()+60)
            result['accepted']=sum('(bounced' not in item for item in done)
    result['manual']=sum(bool(row['review']) for row in b.rows(s))
    return result

def work(source,manual=None):
    now=b.now()
    meta=dict(started=now.isoformat(),stage='sync',source=source)
    try:
        b.write(b.ROOT/'last-job.json',meta)
        with storage.one_at_a_time():
            s=storage.load()
            result=run(s,Path('/run/gmail-key').read_text().strip(),now.hour*60+now.minute,source=='tick' and b.enabled(),manual)
        meta.update(result,stage='complete')
        house_wake.set()
    except (Exception,SystemExit) as exc:
        meta.update(stage='failed',error=type(exc).__name__,errno=getattr(exc,'errno',None),
                    location=[f.name+':'+str(f.lineno) for f in traceback.extract_tb(exc.__traceback__)[-5:]])
    meta['ended']=b.now().isoformat()
    b.write(b.ROOT/'last-job.json',meta)
    logfile=b.ROOT/'job-history.json'
    b.write(logfile,([meta]+(json.loads(logfile.read_text()) if logfile.exists() else []))[:80])
    print(json.dumps(meta),flush=True)

