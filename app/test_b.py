import os,tempfile,sys
from unittest.mock import patch
from datetime import datetime
from pathlib import Path
from starlette.testclient import TestClient
os.environ.update(GMAIL_USER="example@gmail.com",DAILY_LIMIT="5",DASH_PASSWORD="a"*40)
import scheduler
import mode as b, api, jobs, mailbase
from fuck_data_brokers import storage,person,tracker,records

with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ,FDB_HOME=temp,VIEW_KEY='v'*40,JOB_KEY='j'*40), patch('smtplib.SMTP_SSL') as smtp, patch.object(jobs.inbound,'inbox',return_value=[]) as inbox, patch('time.sleep'):
    api.PRIVATE=b.ROOT=b.CONTROL=Path(temp)
    b.now=lambda:datetime(2026,12,16,9,30)
    mail=smtp.return_value.__enter__.return_value
    mail.send_message.return_value={}
    s=storage.load()
    person.set_profile(s,'Test Example',mailbase.ACCOUNT,'','','United Kingdom','uk','test@example.org',True)
    for i in range(20):
        s['brokers'][str(i)]=dict(name='Example '+str(i),email=f'help{i}@example.org',website='')
    made=tracker.prepare(s,6)
    tracker.mark_sent(s,[r['ref'] for r in made])
    made[0].update(state='form',via='form')
    made[1].update(state='draft')
    made[2].update(state='answered')
    records.queue(s,s['profile'],s['brokers'][made[2]['broker']],made[2]['ref'],'answer-review','manual','never')
    made[3]['due_at']=1
    made[4]['due_at']=1
    inbox.return_value=[dict(ref=made[4]['ref'],kind='unconfirmed')]
    jobs.run(s,'dummy',570,False)
    mail.send_message.assert_not_called()
    (b.CONTROL/'cutover').touch()
    (b.CONTROL/'enabled').touch()
    assert scheduler.slot(datetime(2026,12,16,9,15))
    assert not scheduler.slot(datetime(2026,12,16,10,15))
    jobs.run(s,'dummy',570,False)
    mail.send_message.assert_not_called()
    jobs.run(s,'dummy',540,True)
    mail.send_message.assert_not_called()
    inbox.side_effect=OSError(101,'offline')
    try: jobs.run(s,'dummy',570,True)
    except OSError: pass
    mail.send_message.assert_not_called()
    inbox.side_effect=None
    result=jobs.run(s,'dummy',570,True)
    assert result['accepted']==5 and b.remaining(storage.load())==0,result
    assert mail.send_message.call_args_list[0].args[0]['Subject'].startswith('Re:')
    for i in (0,1,2,4):
        assert all(made[i]['ref'] not in call.args[0]['Subject'] for call in mail.send_message.call_args_list)
    jobs.run(s,'dummy',570,True)
    assert mail.send_message.call_count==5
    (b.CONTROL/"cutover").unlink()
    api.account.initialize(api.PRIVATE)
    with TestClient(api.app) as c:
        headers={'Authorization':'Bearer '+'j'*40}
        assert c.post('/tick').status_code==404
        assert c.get('/api/dashboard').status_code==401
        c.headers.update({'x-desk':'1'})
        assert c.post('/login',json=dict(user='admin',password='a'*40)).status_code==200
        assert c.get('/api/dashboard').json()['stats']['remaining_today']==0
        assert c.get('/report',headers={'Authorization':'Bearer '+'v'*40}).status_code==200
        assert c.post('/mcp',headers=headers).status_code==401
        rpc=c.post('/mcp',headers={'Authorization':'Bearer '+'v'*40,'Accept':'application/json, text/event-stream'},json={'jsonrpc':'2.0','id':1,'method':'tools/list','params':{}})
        assert len(rpc.json()['result']['tools'])==5
        assert len(api.fdb_manual_actions()['items'])==4
        def act(op,**kw):
            if op in ('form','resolve','reopen','approve','reject','revoke'):
                kw['revision']=act('detail',ref=kw['ref'])['revision']
            response=c.post('/api/action',json=dict(op=op,**kw))
            assert response.is_success,response.text
            return response.json()
        ref=made[0]['ref']
        assert act('detail',ref=ref)['incoming']==[]
        act('resolve',ref=ref)
        assert len(api.fdb_manual_actions()['items'])==3
        act('reopen',ref=ref)
        snap=act('backup')['name']
        act('form',ref=ref)
        assert storage.load()['requests'][ref]['state']=='sent'
        act('pause')
        act('restore',name=snap)
        assert storage.load()['requests'][ref]['state']=='form'
        act('exclude',key='1',excluded=True)
        assert '1' in storage.load()['skip']
        act('schedule',time='11:30',limit=8)
        assert b.start()==690 and b.limit()==8
        assert scheduler.slot(datetime(2026,12,16,11,45))
        assert c.post('/api/action',json={'op':'enable'}).status_code==400
        assert c.get('/desk.js').status_code==200 and c.get('/style.css').status_code==200
        assert c.post('/api/action',headers={'x-desk':'no'},json={'op':'backup'}).status_code==403
        replyref=made[2]['ref']
        token=act('detail',ref=replyref)['queue'][0]['hash']
        assert c.post('/api/action',json={'op':'approve','ref':replyref,'hash':token}).status_code==400
        (b.CONTROL/'cutover').touch()
        act('approve',ref=replyref,hash=token)
        assert any(m['ref']==replyref for m in b.eligible(storage.load()))
        state=storage.load()
        state['mail'][0]['body']='modified'
        assert not any(m['ref']==replyref for m in b.eligible(state))
        act('revoke',ref=replyref)
        assert not any(m['ref']==replyref for m in b.eligible(storage.load()))
        (b.CONTROL/'cutover').unlink()
        with patch.object(mailbase,'check'):
            act('gmail',password='a'*16)
        assert 'a'*16 not in c.get('/api/dashboard').text
        act('rotate')
        assert c.get('/report',headers={'Authorization':'Bearer '+'v'*40}).status_code==401
        c.post('/logout',json={})
        assert c.get('/api/dashboard').status_code==401
        c.headers.update({'x-desk':'1'})
        import account
        def sign(pw):
            return c.post('/login',json={'user':'admin','password':pw}).status_code
        old='a'*40
        new='A new long passphrase for testing 🔒'
        def change(current=old,password=new,confirm=new):
            return c.post('/api/password', json=dict(current=current,new=password,confirm=confirm)).status_code
        assert change()==401
        assert sign(old)==200
        other=c.cookies['desk']
        assert sign(old)==200
        assert change('bad')==403 and change(old,'short','short')==400
        assert change(old,new,'typo')==400 and change(old,old,old)==400
        assert c.post('/api/password',headers={'x-desk':'0'},json={}).status_code==403
        before=[(api.PRIVATE/k).read_bytes() for k in ('view-key','gmail-key','state.json')]
        assert change()==200
        assert c.get('/api/dashboard').status_code==401
        assert c.get('/api/dashboard',headers={'Cookie':'desk='+other}).status_code==401
        assert sign(old)==401
        account.initialize(api.PRIVATE)
        assert sign(new)==200
        assert new not in (api.PRIVATE/'admin.json').read_text()
        assert (api.PRIVATE/'admin.json').stat().st_mode & 0o777 == 0o600
        with account.exclusive(api.PRIVATE):
            account.save(api.PRIVATE,'a replacement password')
        assert c.get('/api/dashboard').status_code==401
        assert sign('a replacement password')==200
        assert before==[(api.PRIVATE/k).read_bytes() for k in ('view-key','gmail-key','state.json')]
        print('PASS password, session invalidation, restart, recovery, unchanged credentials and records')
    import automation,json,time
    b.now=lambda: datetime.now(b.ZoneInfo('Europe/London'))
    s=storage.load()
    s.pop('option_b_dispatch',None)
    s['gmail_attempts']={}
    storage.save(s)
    before={p:p.read_bytes() for p in b.ROOT.rglob('*') if p.is_file()}
    plan=api.action({'op':'plan'})
    assert len(plan['tomorrow'])==8 and before=={p:p.read_bytes() for p in before}
    assert not automation.health()['worker']
    (b.CONTROL/'cutover').touch()
    (b.CONTROL/'heartbeat').touch()
    api.action(dict(op='stop'))
    assert not b.enabled() and not b.receiving()
    api.action(dict(op='resume'))
    assert b.receiving() and not b.enabled()
    api.action(dict(op='mute'))
    assert not b.receiving()
    api.action(dict(op='reject',ref=replyref,hash=token,revision=api.action(dict(op='detail',ref=replyref))['revision']))
    assert not any(m['ref']==replyref and m['label']=='answer-review' for m in records.unsent(storage.load()))
    api.action(dict(op='prepare'))
    api.action(dict(op='enable'))
    plan=api.action(dict(op='plan'))
    assert len(plan['batch'])==8
    api.action(dict(op='run',hash=plan['token'],day=plan['day']))
    ticket=json.loads((b.CONTROL/'run').read_text())
    s=storage.load()
    s['skip'].append(s['requests'][plan['batch'][0]['ref']]['broker'])
    assert jobs.run(s,'dummy',0,False,ticket)['accepted']==0
    assert mail.send_message.call_count==5
    s['skip'].pop()
    assert jobs.run(s,'dummy',0,False,ticket)['accepted']==8
    assert jobs.run(s,'dummy',0,False,ticket)['accepted']==0
    assert mail.send_message.call_count==13
    assert not b.receiving()
    print('PASS no-write forecast, controls, rejection, manual staging, changed batch cancellation, cap and replay prevention')

with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ,FDB_HOME=temp,VIEW_KEY='v'*40):
    import activate
    api.PRIVATE=b.ROOT=b.CONTROL=Path(temp)
    assert not api.action(dict(op='dashboard'))['items']
    def blocked():
        try: activate.activate(api.PRIVATE)
        except SystemExit: return
        raise AssertionError('Unexpected activation')
    blocked()
    api.action(dict(op='profile',name='Jamie Example',email='example@gmail.com',email2='sample@example.org',place='uk'))
    blocked()
    s=storage.load()
    s['brokers']['demo']=dict(name='Demo',email='privacy@example.org',website='')
    storage.save(s)
    blocked()
    with patch.object(mailbase,'check'):
        api.action(dict(op='gmail',password='a'*16))
    s['gmail_attempts']={'2026-01-01':1}
    storage.save(s)
    blocked()
    del s['gmail_attempts']
    storage.save(s)
    activate.activate(api.PRIVATE)
    assert not api.locked() and not b.enabled()
    blocked()
    print('PASS clean campaign onboarding, verification and duplicate activation guards')

with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ,FDB_HOME=temp,VIEW_KEY='v'*40):
    import threads
    b.ROOT=b.CONTROL=api.PRIVATE=Path(temp)
    s=storage.load()
    person.set_profile(s,'Example Person',mailbase.ACCOUNT,'','','United Kingdom','uk','test@example.org',True)
    s['brokers']['demo']=dict(name='Example Inc',email='privacy@example.org',website='')
    r=tracker.prepare(s,1)[0]
    ref=r['ref']
    tracker.mark_sent(s,[ref])
    r.update(state='form',via='form',desk_in=[dict(sender='test@example.org',date='2026-12-01',subject='Legacy',body='Old message')])
    storage.save(s)
    def op(name,**kw):
        return api.action(dict(op=name,ref=ref,**kw))
    def revision():
        return op('detail')['revision']
    assert threads.summary(r)['unread']==1
    rev=revision()
    op('read',revision=rev)
    assert not op('dashboard')['items'][0]['thread']['unread']
    try: op('resolve',revision=rev)
    except ValueError: pass
    else: raise AssertionError('stale close')
    op('unread',revision=revision())
    op('note',revision=revision(),text='Private note 735')
    assert op('detail')['notes'][0]['text']=='Private note 735'
    assert 'Private note 735' not in str([op('dashboard'),api.fdb_request_history(ref),api.fdb_requests(),api.fdb_manual_actions()])
    assert 'Old message' not in str(op('dashboard'))
    for bad in (' ', 'a'*1001):
        try: op('note',revision=revision(),text=bad)
        except ValueError: pass
        else: raise AssertionError('invalid note')
    op('resolve',revision=revision())
    assert not op('detail')['review'] and not b.eligible(storage.load())
    op('note',revision=revision(),text='Still local')
    assert not op('detail')['review']
    current=revision()
    def inbound_sim(state,**kwargs):
        row=state['requests'][ref]
        return [jobs.inbound.read_message(state,state['profile'],{ref:row},set(),set(),ref,'domain',
                b'From: Contact <privacy@example.org>\r\nSubject: A question\r\n\r\nPlease contact us.')]
    with patch.object(jobs.inbound,'inbox',side_effect=inbound_sim),patch('smtplib.SMTP_SSL') as mail:
        jobs.run(storage.load(),'dummy',540,False)
        mail.assert_not_called()
    assert op('detail')['review'] and op('detail')['incoming'][-1]['kind']=='unconfirmed'
    try: op('form',revision=current)
    except ValueError: pass
    else: raise AssertionError('late reply allowed stale action')
    assert op('detail')['state']=='form'
    print('PASS legacy inbox, simulated IMAP reply, private notes, review reopening and stale action protection')

    import alerts, json
    (b.CONTROL/'heartbeat').touch()
    assert alerts.public()['provider']=='off'
    opts=dict(at='08:00',review='on',failure='on',daily='on',secret='token-private')
    for url in ('ftp://example.org','http://','http://user:pw@example.org','https://user:pw@example.org','https://example.org/#bad'):
        try: op('notifications',url=url,provider='webhook',**opts)
        except ValueError: pass
        else: raise AssertionError('unsafe URL')
    with patch.object(b,'now',return_value=datetime(2026,12,16,9,30)), patch.object(alerts.httpx,'stream') as stream:
        stream.return_value.__enter__.return_value.status_code=204
        for service in ('gotify','ntfy','webhook'):
            url='http://notify:8080/private-path'
            op('notifications',url=url,provider=service,**opts)
            assert 'token-private' not in str(alerts.public()) and alerts.public()['url']==url
            op('notifications',url=url,provider=service,**dict(opts,secret=''))
            assert alerts.settings()['secret']=='token-private'
            op('testAlert')
            alerts.tick()
            alerts.tick()
            stream.assert_called_once()
            args,kw=stream.call_args
            assert not kw['follow_redirects'] and 'token-private' not in args[1]
            if service=='gotify':
                assert args[1].endswith('/message') and kw['headers']['X-Gotify-Key']=='token-private'
            else:
                assert kw['headers']['Authorization']=='Bearer token-private'
            stream.reset_mock()
        s=storage.load()
        s['requests'][ref]['manual_flags'].append('use_form')
        s['requests'][ref]['desk_out']=[dict(date='2026-12-16',bounced=False)]
        s['reply_totals']={'2026-12-16':dict(replies=3,reported=1)}
        s['mail_bounces']=1
        storage.save(s)
        b.write(b.ROOT/'last-job.json',dict(stage='failed'))
        with patch.object(b,'now',return_value=datetime(2026,12,17,8,0)):
            alerts.tick()
            alerts.tick()
            payloads={call.kwargs['json']['event']:call.kwargs['json'] for call in stream.call_args_list}
            assert set(payloads)=={'daily','review','bounce','mail'} and stream.call_count==4
            assert payloads['daily']['counts']==dict(sent=1,replies=3,reported=1)
            assert ref not in str(payloads) and '@' not in str(payloads)
        stream.reset_mock()
        stream.return_value.__enter__.return_value.status_code=302
        (b.CONTROL/'listener-error').touch()
        alerts.tick()
        alerts.tick()
        assert 'failed' in alerts.public()['status'] and stream.call_count==1
        with patch('time.time',return_value=10**10):
            alerts.tick()
            assert stream.call_count==2
        op('notifications',url='https://example.org/new',provider='webhook',**dict(opts,secret=''))
        assert alerts.settings()['secret']==''
        op('notifications',provider='off')
        alerts.tick()
        assert stream.call_count==2 and not alerts.settings()
    print('PASS notification adapters, redaction, summary, review, failures, retry and disable')

    import insights,updates
    from datetime import date
    today=date(2026,12,16)
    def record(key,state,*history):
        return dict(key=key,state=state,sent='2026-12-01',history=list(history))
    rows=[record('a','done','2026-12-01  Reply: received.','2026-12-05  Reply: done.'),
          record('a','sent','2026-12-02  Reply: unconfirmed.'),
          record('b','bounced','2026-12-02  Reply: bounced.'),
          record('c','no_record','2026-12-06  Reply: no_record.'),
          record('d','form','2026-12-03  Reply: use_form.')]
    metrics=insights.summary(rows,13,6,today,today)
    assert metrics['average']==2.3 and metrics['median']==2 and metrics['samples']==3
    assert metrics['contacted']==4 and metrics['responded']==3 and metrics['deleted']==1
    assert metrics['missing']==1 and metrics['finish']=='2026-12-18'
    assert rows[0]['days']==0 and rows[0]['reported']=='2026-12-05'
    assert insights.summary([],0,6,today,today)['average'] is None
    teststate=storage.load()
    teststate['brokers'].update({k:dict(name=k,email='a@example.org') for k in ['eligible','excluded','app-1','b2b','alias','region']})
    teststate['skip']=['excluded']
    teststate['brokers']['b2b']['business']=True
    teststate['brokers']['alias']['same_as']='eligible'
    teststate['brokers']['region']['only']=['canada']
    before=b.digest(teststate)
    assert api.dashboard(teststate)['analytics']['remaining']==1
    assert b.digest(teststate)==before
    with patch.object(updates.httpx,'get') as get:
        updates.daily()
        get.assert_not_called()
        get.return_value.json.return_value=dict(tag_name='v99.0.0')
        api.action(dict(op='watchRelease',ref='on'))
        updates.daily()
        updates.daily()
        get.assert_called_once()
        assert get.call_args.args==(updates.SOURCE,) and updates.status()['available']
        get.return_value.json.return_value=dict(tag_name='v'+updates.VERSION)
        op('checkRelease')
        assert not updates.status()['available']
        get.side_effect=updates.httpx.ConnectError('offline')
        op('checkRelease')
        assert updates.status()['failed']
        api.action(dict(op='watchRelease',ref='off'))
        assert not updates.status()['automatic']
    print('PASS analytics, contact forecast, immutable campaign and opt-in releases')

    import local_ai,threading
    from http.server import BaseHTTPRequestHandler,HTTPServer
    calls=[]
    class OllamaStub(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_GET(self):
            calls.append((self.path,None))
            self.respond(dict(models=[dict(name='example:latest'),dict(name='remote:cloud'),
                                      dict(name='hidden',remote_host='elsewhere')]))
        def do_POST(self):
            payload=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            calls.append((self.path,payload))
            if self.path=='/api/show':
                self.respond(dict(capabilities=['completion']))
            else:
                self.respond(dict(message=dict(content=json.dumps(dict(
                    category='form',confidence='medium',summary='A preference form',next_step='Verify the sender',reply='Please clarify.')))))
        def respond(self,d):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(d).encode())
    def rejected_ai(name,**kw):
        try: op(name,**kw)
        except ValueError: return
        raise AssertionError('AI action unexpectedly allowed')
    assert not local_ai.config()
    for bad in ('http://192.0.2.5','http://169.254.169.254','http://user:pass@localhost','file:///tmp','http://localhost/admin'):
        rejected_ai('aiModels',endpoint=bad)
    with HTTPServer(('127.0.0.1',0),OllamaStub) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        endpoint='http://127.0.0.1:'+str(server.server_port)
        dest=dict(endpoint=endpoint,model='example:latest')
        rejected_ai('aiAnalyse',destination=dest,revision=revision(),excerpt='test')
        assert not calls
        assert op('aiModels',endpoint=endpoint)['models']==['example:latest']
        rejected_ai('aiSave',endpoint=endpoint,model='remote:cloud')
        op('aiSave',**dest)
        state=storage.load()
        state['requests'][ref]['desk_in'][-1]['body']='Example Person test@example.org https://example.org/token '+ref+' Please confirm.'
        storage.save(state)
        excerpt=op('detail')['excerpt']
        assert 'Please confirm.' in excerpt and not any(x in excerpt for x in ('@','Example Person','https',ref))
        rev=revision()
        opts=dict(revision=rev,destination=dest,excerpt='Please confirm.')
        with patch('smtplib.SMTP_SSL') as mail:
            out=op('aiAnalyse',**opts)
            assert out['reply']=='Please clarify.' and calls[-1][0]=='/api/chat'
            payload=calls[-1][1]
            assert payload['messages'][1]==dict(role='user',content='Please confirm.')
            assert 'Still local' not in str(payload) and ref not in str(payload) and 'tools' not in payload
            assert storage.load()==state
            op('aiKeep',revision=rev,destination=dest,text='Edited clarification')
            assert op('detail')['suggestion']['text']=='Edited clarification'
            assert records.unsent(storage.load())==records.unsent(state)
            assert 'Edited clarification' not in str(api.fdb_request_history(ref))
            mail.assert_not_called()
        rejected_ai('aiAnalyse',**opts)
        rev=revision()
        def late(*args):
            s=storage.load()
            s['requests'][ref]['desk_in'].append(dict(body='New reply',date='2026-12-17'))
            storage.save(s)
            return dict(message=dict(content=json.dumps(out)))
        with patch.object(local_ai,'verify'),patch.object(local_ai,'call',side_effect=late):
            rejected_ai('aiAnalyse',revision=rev,destination=dest,excerpt='Old message')
        assert op('detail')['stale']
        rejected_ai('aiKeep',revision=rev,destination=dest,text='Stale reply')
        op('aiDiscard',revision=revision())
        legacy=storage.load()
        legacy['requests'][ref].pop('desk_in')
        storage.save(legacy)
        old=dict(revision=revision(),destination=dest)
        count=len(calls)
        assert not op('detail')['incoming'] and not op('detail')['excerpt']
        rejected_ai('aiPreview',text=' ',**old)
        paste=op('aiPreview',text='Visit https://example.org/opt-out for test@example.org. Example Person',**old)['excerpt']
        assert 'Visit' in paste and '@' not in paste and 'https' not in paste and 'Example Person' not in paste
        assert len(calls)==count
        assert op('aiAnalyse',excerpt=paste,**old)['reply']=='Please clarify.'
        assert calls[-1][1]['messages'][1]['content']==paste
        assert storage.load()==legacy
        op('aiKeep',text='Local only',**old)
        assert op('detail')['suggestion']['text']=='Local only' and not op('detail')['incoming']
        assert records.unsent(storage.load())==records.unsent(legacy)
        op('aiDiscard',revision=revision())
        print('PASS legacy paste, preview, analysis and private draft without changing mail history')
        assert op('detail')['analysis']['origin']=='paste'
        def arrival(body):
            state=storage.load()
            incoming=dict(body=body,date='2026-12-19',sender='hidden@example.org')
            local_ai.mark(incoming)
            state['requests'][ref].setdefault('desk_in',[]).append(incoming)
            storage.save(state)
            return storage.load()
        arrival('Old reply')
        op('aiSave',mode='assisted',instructions='Two bullets',notify='on',**dest)
        assert not local_ai.tick() and not op('detail')['analysis']
        op('notifications',url='http://notify:8080/test',provider='webhook',at='08:00',review='on')
        prior=arrival('Verify test@example.org https://example.org/private')
        with patch('smtplib.SMTP_SSL') as mail:
            assert local_ai.tick() and not local_ai.tick()
            assert storage.load()==prior
            assert 'Two bullets' in str(calls[-1]) and 'example.org' not in str(calls[-1])
            result=op('detail')['analysis']
            assert result['status']=='suggested' and result['category']=='form'
            assert 'A preference form' not in str(api.fdb_request_history(ref))
            with patch.object(alerts,'post',return_value=True) as post:
                alerts.tick()
                alerts.tick()
                notices=[x.args[2:] for x in post.call_args_list if x.args[1]=='analysis']
                assert notices==[('New inbox analyses: 1. Check Unlisted.',dict(analysed=1))]
            op('aiAccept',id=result['id'])
            assert op('detail')['analysis']['status']=='accepted'
            rejected_ai('aiDismiss',id=result['id'])
            op('aiDismiss',id=op('detail')['analysis']['id'])
            assert op('detail')['analysis']['status']=='dismissed' and storage.load()==prior
            op('aiSave',mode='automatic',**dest)
            for i,(category,level,reply,expected) in enumerate([
                    ('acknowledgement','high','','automatic'),('processing','high','','automatic'),
                    ('acknowledgement','medium','','suggested'),('processing','high','Question','suggested'),
                    ('deletion_claim','high','','suggested'),('identity_check','high','','suggested')]):
                before=arrival('Message '+str(i))
                with patch.object(local_ai,'infer',return_value=dict(category=category,confidence=level,
                          reply=reply,summary='Example',next_step='Check')):
                    assert local_ai.tick() and op('detail')['analysis']['status']==expected
                    assert storage.load()==before
            arrival('Timeout')
            with patch.object(local_ai,'infer',side_effect=ValueError()):
                assert local_ai.tick() and not local_ai.tick()
                assert op('detail')['analysis']['status']=='failed'
            arrival('Cancelled')
            with patch.object(local_ai,'infer',side_effect=lambda *_: op('aiOff')):
                assert local_ai.tick() and not op('detail')['analysis']
            mail.assert_not_called()
        print('PASS intelligent inbox, consent, privacy, stale labels, count alerts, failure and unchanged campaign')
        op('aiOff')
        assert not local_ai.config() and not op('detail')['suggestion']
        server.shutdown()
    print('PASS Ollama HTTP stub, opt-in, redaction, model selection, private draft, stale reply and no mail')

with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ,FDB_HOME=temp,VIEW_KEY='v'*40), patch('smtplib.SMTP_SSL') as smtp:
    import outcomes, copy
    b.ROOT=b.CONTROL=api.PRIVATE=Path(temp)
    (b.CONTROL/'cutover').touch()
    s=storage.load()
    person.set_profile(s,'Example Person',mailbase.ACCOUNT,'','','United Kingdom','uk','test@example.org',True)
    s['brokers']['demo']=dict(name='Example Inc',email='privacy@example.org',rights_url='https://www.partner.example/privacy')
    r=tracker.prepare(s,1)[0]
    ref=r['ref']
    tracker.mark_sent(s,[ref])
    s['desk_processing']='autonomous'
    r['sent_ids']=['<outgoing@example.org>']
    base=copy.deepcopy(s)
    body='We do not hold any personal information or records matching the details provided in your request.'
    auth='mx.google.com; dkim=pass header.i=@partner.example; spf=pass smtp.mailfrom=desk@partner.example; dmarc=pass (p=NONE) header.from=partner.example'
    def arrive(auth=auth, parent='<outgoing@example.org>', sender='partner.example', text=body, state=None, extra=''):
        state=copy.deepcopy(base if state is None else state)
        raw=('From: Compliance <agent@'+sender+'>\r\nSubject: Re: '+r['subject']+'\r\nIn-Reply-To: '+parent+
             '\r\nAuthentication-Results: '+auth+'\r\n'+extra+'\r\n'+text).encode()
        def receive(state,**kw):
            row=state['requests'][ref]
            return [jobs.inbound.read_message(state,state['profile'],{ref:row},set(),set(),ref,'subject',raw)]
        with patch.object(jobs.inbound,'inbox',side_effect=receive):
            result=jobs.run(state,'dummy',540,False)
            assert not result['accepted']
        return storage.load()
    # A different mailbox on the broker domain, without a DMARC verdict.
    staff_base=copy.deepcopy(base)
    staff_base['brokers']['demo']['email']='compliance@broker.example'
    signed='mx.google.com; dkim=pass header.i=@broker.example; spf=pass smtp.mailfrom=desk@broker.example'
    def staff(auth=signed, **opts):
        opts.setdefault('state',staff_base)
        return arrive(auth=auth,sender='broker.example',**opts)['requests'][ref]
    import verdict, routing, json
    import local_ai
    aligned=signed+'; dmarc=pass header.from=broker.example'
    statement=('Hello,\n\nThank you for submitting your privacy request. Your request has been honored. '
               'Based on the IDs you provided, we have checked our systems and we do not hold any of your data. '
               'Additionally, we have added your IDs to an exclusion list.\n\n'
               'Also, if you share your social media handles, we will check our systems and delete those IDs as well, if they are present. '
               'We invite you to learn more about Example business, our technologies, and privacy practices, '
               'including the full range of opt-out options, by visiting our Privacy Policy: https://broker.example/privacy/.\nBest regards,')
    assert staff(aligned,text=statement+' Fictional Data Privacy Team')['state']=='no_record'
    assert staff(text='We do not hold any of your data.')['state']=='no_record'
    assert staff(aligned,text=statement,state=dict(staff_base,desk_processing='assisted'))['state']=='sent'
    preview21=op('reprocessPreview')['rows']
    assert preview21[0]['basis']=='explicit'
    op('reprocessApply',tokens=[preview21[0]['token']])
    assert op('detail')['state']=='no_record'
    for bad in (statement+' We still retain some data.',statement.replace('if you share','you must share'),
                '> '+statement,'We do not hold any of your data. However we need ID.'):
        assert staff(aligned,text=bad)['state']=='sent' and not op('reprocessPreview')['rows']
    assert staff('',text=statement)['state']=='sent'
    rules21={k:dict(routing.DEFAULT) for k in routing.TASKS}
    config21=dict(endpoint='http://localhost:11434',model='first',mode='automatic',routes=rules21,
                  pool={'second':dict(model='second',provider='openai',name='Check',endpoint='http://localhost:9000/v1')})
    routing.save(config21)
    op('routeSave',destination=local_ai.config(),routes=rules21,finalVerifier='second')
    claim21='We do not maintain your personal information.'
    def evaluate21(text=claim21,cat='no_record',confidence='medium',second=None,quote=None,auth=aligned,stale=False):
        (b.CONTROL/'analysis.json').unlink(missing_ok=True)
        row=staff(auth,text=text)
        assert row['state']=='sent',row['state']
        answer=dict(category=cat,confidence=confidence,evidence=quote or text)
        answers=[dict(answer,summary='Claim',next_step='Check',reply=''),second or dict(answer,confidence='high')]
        def complete(profile,messages,schema,tokens,root):
            val=answers.pop(0)
            if 'evidence' not in schema['required']:
                val.pop('evidence',None)
            if profile['model']=='second':
                assert messages[1]['content']==text and 'Claim' not in messages[0]['content']
            return dict(message=dict(content=json.dumps(val)))
        with patch.object(local_ai,'completion',side_effect=complete) as stub:
            assert local_ai.tick()
            if stale:
                changed=storage.load()
                changed['requests'][ref]['manual_flags'].append('wants_id')
                storage.save(changed)
            jobs.processing.consume()
            jobs.processing.consume()
            return storage.load()['requests'][ref]['state'],stub.call_count
    # v0.23 · final answer with a separate optional search
    none23='No records matching your request exist in our database.'
    work23=('Hello,\nWe have received your request regarding Fictional Person. '+none23+' '
            'No records matching your request have been collected, shared, sold or otherwise processed by our system. '
            'No records matching your request will be processed by our system in the future. '
            'Our system only processes company/work emails and the names associated with those emails. '
            'We do not process any other type of personal information including personal emails, home addresses, birthdays, etc... '
            'This is fully compliant with the CCPA Act of 2018 and other state and federal statutes.\n\n'
            'If you wish to provide a company/work email and company name combination 1) respond to this email or 2) use the link below, '
            'we will acknowledge your request and complete our response within 45 days of receipt. '
            'If we cannot complete the response within 45 days, we will notify you during that period. '
            'Otherwise please consider this matter closed.\nhttps://broker.example/search')
    row23=staff(aligned,text=work23)
    assert row23['state']=='no_record',row23['desk_in'][-1]
    assert row23['desk_in'][-1]['decision']['result']=='no_record'
    assert staff(aligned,text=none23+' Use the link below for more information.')['state']=='no_record'
    survey23=' You may use the link below to complete our feedback survey.'
    assert staff(aligned,text='We have deleted all your personal data.'+survey23)['state']=='done'
    for bad in (work23+'\nYou must verify your email.',none23+' Use the link below to confirm your identity.',
                'We opted you out.'+survey23,work23+'\nWe still hold some data.', '> '+work23):
        assert staff(aligned,text=bad)['state']=='sent' and not op('reprocessPreview')['rows']
    for opts in (dict(auth=''),dict(auth=aligned,parent='<other@example.org>')):
        assert staff(text=work23,**opts)['state']=='sent' and not op('reprocessPreview')['rows']
    staff(aligned,text=work23,state=dict(staff_base,desk_processing='assisted'))
    saved23=storage.load()
    entry23=saved23['requests'][ref]['desk_in'][-1]
    entry23.pop('candidate',None)
    entry23['step']='verified'
    saved23['requests'][ref]['log'].append('2026-01-01  Reply: click_link.')
    saved23['requests'][ref]['manual_flags'].append('unconfirmed')
    storage.save(saved23)
    assert not op('reprocessPreview')['rows']
    saved23['requests'][ref]['manual_flags'].remove('unconfirmed')
    storage.save(saved23)
    rows23=op('reprocessPreview')['rows']
    assert rows23 and rows23[0]['basis']=='link',op('reprocessPreview')
    op('reprocessApply',tokens=[rows23[0]['token']])
    assert op('detail')['state']=='no_record' and not op('reprocessPreview')['rows']
    print('PASS optional search, policy link, survey, required steps and saved link review')
    action23='Use the link below for next steps.'
    vote23=dict(category='no_record',confidence='high',action='optional',evidence=action23)
    with patch.object(local_ai,'completion',return_value=dict(message=dict(content=json.dumps(vote23)))) as models23:
        staff(aligned,text=none23+' Use the link below to verify your email.')
        assert not local_ai.tick() and not models23.called
        staff(aligned,text=none23+' '+action23)
        assert local_ai.tick(),op('reprocessPreview')
        assert models23.call_count==2 and not local_ai.tick()
        checked23=op('detail')['opinion']
        assert not checked23['kind'] and all(v['matched'] for v in checked23['votes'])
        assert op('detail')['state']=='sent' and not op('reprocessPreview')['rows']
    print('PASS ambiguous link, two independent opinions, no closure or repeat check')
    # v0.24 · independent quotes can support separate parts of the reply.
    import reviews
    def link24(text,quote,category='no_record',purpose='optional',first=none23,state=staff_base):
        (b.CONTROL/'opinions.json').unlink(missing_ok=True)
        staff(aligned,text=text,state=state)
        checks=[dict(message=dict(content=json.dumps(dict(category=category,confidence='high',action=purpose,evidence=q)))) for q in (first,quote)]
        with patch.object(local_ai,'completion',side_effect=checks) as models:
            assert local_ai.tick(),op('reprocessPreview')
            assert models.call_count==2
        return reviews.opinions()[ref]
    action24='You may use the link below to request another search.'
    body24=none23+' '+action24
    item24=link24(body24,action24)
    assert op('reprocessPreview')['rows'][0]['basis']=='consensus'
    s24=storage.load()
    row24=s24['requests'][ref]
    def allows24(item=item24,state=s24,cfg=local_ai.config()):
        return reviews.consensus(state,state['requests'][ref],item,cfg,automatic=True)
    assert allows24()=='no_record'
    for delta in (dict(confidence='medium'),dict(category='deletion_claim'),dict(action='required'),
                  dict(action='informational'),dict(evidence='link'),dict(model='first'),dict(matched=False)):
        bad24=copy.deepcopy(item24)
        bad24['votes'][1].update(delta)
        assert not allows24(bad24)
    assert not allows24(dict(item24,generation='old')) and not allows24(dict(item24,source='old'))
    assert not allows24(state=dict(s24,desk_processing='assisted'))
    assert not allows24(state=dict(s24,mail=[dict(ref=ref,label='reminder')]))
    assert not allows24(cfg=dict(local_ai.config(),mode='assisted'))
    for field in ('thread','aligned'):
        tmp24=copy.deepcopy(s24)
        tmp24['requests'][ref]['desk_in'][-1]['evidence'][field]=False
        assert not allows24(dict(item24,source=local_ai.source(tmp24['requests'][ref])),tmp24)
    jobs.processing.consume()
    jobs.processing.consume()
    assert op('detail')['state']=='no_record' and op('detail')['aiFinal']
    assert not op('reprocessPreview')['rows']
    deleted24='We have permanently erased all your personal data.'
    details24='Use the link below for more details.'
    link24(deleted24+' '+details24,details24,'deletion_claim','informational',deleted24)
    jobs.processing.consume()
    assert op('detail')['state']=='done'
    link24(body24+' We still hold your billing data.',action24)
    jobs.processing.consume()
    assert op('detail')['state']=='sent' and not op('reprocessPreview')['rows']
    live24=work23+'\nThank you,\nPrivacy Team'
    offer24='If you wish'+work23.split('If you wish')[1].split('receipt.')[0]+'receipt.'
    link24(live24,offer24)
    jobs.processing.consume()
    assert op('detail')['state']=='no_record'
    link24(live24,offer24)
    legacy24=reviews.opinions()
    for key in ('background','generation'):
        legacy24[ref].pop(key)
    legacy24[ref]['reason']='The request stays open.'
    b.write(b.CONTROL/'opinions.json',legacy24)
    jobs.processing.consume()
    assert op('detail')['state']=='sent'
    preview24=op('reprocessPreview')
    assert preview24['rows'] and preview24['rows'][0]['basis']=='consensus',preview24
    token24=preview24['rows'][0]['token']
    legacy24[ref]['votes'][1]['confidence']='low'
    b.write(b.CONTROL/'opinions.json',legacy24)
    try: op('reprocessApply',tokens=[token24])
    except ValueError: pass
    else: raise AssertionError('Stale consensus was applied')
    legacy24[ref]['votes'][1]['confidence']='high'
    b.write(b.CONTROL/'opinions.json',legacy24)
    op('reprocessApply',tokens=[token24])
    assert op('detail')['state']=='no_record' and 'closed' in op('detail')['opinion']['reason']
    print('PASS link consensus, independent evidence, assisted mode, stale votes and saved work-address offer')
    # Unknown trailing prose requires a human decision, never silent closure.
    link24(work23+'\nPrivacy portal: <https://broker.example/privacy>',offer24)
    jobs.processing.consume()
    assert op('detail')['state']=='no_record'
    link24(work23+'\nWe still store billing records.',offer24)
    jobs.processing.consume()
    p241=op('reprocessPreview')
    assert not p241['rows'] and 'Additional text follows' in p241['reviews'][0]['opinion']['reason'],p241
    detail241=op('detail')
    assert detail241['state']=='sent' and detail241['opinion']['manual']=='no_record'
    assert 'manual' not in reviews.opinions()[ref]
    op('outcome',choice='no_record',check=detail241['check'],revision=detail241['revision'])
    assert op('detail')['state']=='no_record' and not op('detail')['opinion'].get('manual')
    print('PASS link footer, unrecognised prose, manual decision and no automatic closure')
    # v0.22 · edited labels and historical original-only opinions
    import reviews
    def rejected22(name,**kw):
        try: op(name,**kw)
        except ValueError: return
        raise AssertionError(name+' should have failed')
    def label22():
        (b.CONTROL/'analysis.json').unlink(missing_ok=True)
        (b.CONTROL/'opinions.json').unlink(missing_ok=True)
        row=staff(aligned,text=claim21)
        label=local_ai.save_result(ref,row,local_ai.config(),dict(category='no_record',summary='Edited text',
            confidence='medium',next_step='Check',reply=''),'edited',None)
        op('aiAccept',id=label['id'])
        detail=op('detail')
        assert detail['state']=='sent' and detail['analysis']['status']=='accepted'
        return dict(id=detail['analysis']['id'],kind='no_record',confirmed=True,revision=detail['revision'])
    def model22(profile,messages,schema,tokens,root):
        assert messages[1]['content']==claim21 and 'Edited text' not in str(messages)
        return dict(message=dict(content=json.dumps(dict(category='no_record',confidence='high',evidence=claim21))))
    action22=label22()
    rejected22('closeLabel',**dict(action22,confirmed=False))
    rejected22('closeLabel',**dict(action22,kind='done'))
    rejected22('closeLabel',**dict(action22,id='old'))
    op('closeLabel',**action22)
    assert op('detail')['state']=='no_record'
    rejected22('closeLabel',**action22)
    action22=label22()
    pending22=op('reprocessPreview')
    assert not pending22['rows'] and pending22['reviews'][0]['reasons'] and not pending22['reviews'][0]['blocked']
    snapshot22=op('reviewExcerpt')
    assert snapshot22['excerpt']==claim21
    with patch.object(local_ai,'completion',side_effect=model22) as ask22:
        result22=op('reviewRun',token=snapshot22['token'])
        assert ask22.call_count==2 and result22['kind']=='no_record'
        rejected22('reviewRun',token=snapshot22['token'])
    assert op('detail')['analysis']['id']==action22['id'] and op('detail')['state']=='sent'
    assert op('detail')['opinion']==result22
    op('closeOpinion',**dict(action22,id=result22['id']))
    assert op('detail')['state']=='no_record'
    action22=label22()
    snapshot22=op('reviewExcerpt')
    def change22(*args):
        op('note',revision=revision(),text='Changed')
        return model22(*args)
    with patch.object(local_ai,'completion',side_effect=change22) as ask22:
        rejected22('reviewRun',token=snapshot22['token'])
        assert ask22.call_count==1
    rejected22('closeLabel',**action22)
    staff('',text=claim21)
    assert any('authentication' in x for x in op('reprocessPreview')['reviews'][0]['reasons'])
    rejected22('reviewExcerpt')
    (b.CONTROL/'analysis.json').unlink(missing_ok=True)
    (b.CONTROL/'opinions.json').unlink(missing_ok=True)
    print('PASS historical review reasons, edited labels, independent original-only verification, explicit confirmation and stale protection')
    assert evaluate21()==('no_record',2)
    assert op('detail')['analysis']['settled'] and op('detail')['aiFinal']
    assert evaluate21(confidence='high')==('no_record',1)
    assert evaluate21(confidence='low')==('sent',1)
    assert evaluate21(quote='Invented.')==('sent',1)
    assert evaluate21(stale=True)==('sent',2)
    assert evaluate21(second=dict(category='unclear',confidence='high',evidence=claim21))==('sent',2)
    assert evaluate21(second=dict(category='no_record',confidence='high',evidence='Invented.'))==('sent',2)
    assert evaluate21(auth='')==('sent',1)
    assert evaluate21(text='We purged all your personal data.',cat='deletion_claim',confidence='high')==('done',2)
    rules21['inbox']['local']=True
    op('routeSave',destination=local_ai.config(),routes=rules21,finalVerifier='second')
    assert evaluate21()==('sent',1)
    op('routeSave',destination=local_ai.config(),routes=rules21,finalVerifier='')
    assert evaluate21(confidence='high')==('sent',1)
    op('aiOff')
    smtp.assert_not_called()
    print('PASS scoped no-record replies, saved replay, dual evidence, conflicting models, stale holds and local-only verification')
    first=staff()
    assert first['state']=='no_record',first['desk_in'][-1]
    msg=first['desk_in'][-1]
    assert msg['corroborated'] and not msg['evidence']['aligned'] and msg['decision']['trust']=='Corroborated'
    assert staff(signed+'; dmarc=none header.from=broker.example',text='We have deleted all your personal data.')['state']=='done'
    for bad in [signed.replace('@broker.example','@other.example',1),signed.replace('dkim=pass','dkim=fail'),
                signed.replace('spf=pass','spf=softfail'),signed+'; dmarc=fail',signed+'; dmarc=temperror',
                signed+'; dmarc=unexpected',signed+'; dmarc = fail',signed+'; dkim=fail',signed.replace('mx.google.com','other.example')]:
        assert staff(bad)['state']=='sent',bad
        assert not op('reprocessPreview')['rows']
    for opts in [dict(parent='<different@broker.example>'),dict(text=body+' However we retain some records.'),
                 dict(text=body+' req-ffeeccaa'),dict(extra='Authentication-Results: mx.google.com; dkim=pass\r\n'),
                 dict(text='We are reviewing your request.\n> '+body),dict(text='We received your request.')]:
        assert staff(**opts)['state']=='sent',opts
        assert not op('reprocessPreview')['rows']
    shared=copy.deepcopy(staff_base)
    shared['brokers']['other']=dict(email='other@broker.example')
    assert staff(state=shared)['state']=='sent'
    held=copy.deepcopy(staff_base)
    held['requests'][ref]['manual_flags']=['unclear']
    assert staff(state=held)['state']=='sent' and not op('reprocessPreview')['rows']
    pending=copy.deepcopy(staff_base)
    pending['mail'].append(dict(ref=ref,label='reminder',to='compliance@broker.example',body='Example',subject='Pending'))
    assert staff(state=pending)['state']=='sent' and not op('reprocessPreview')['rows']
    assert staff(state=dict(staff_base,desk_processing='manual'))['state']=='sent'
    assisted=dict(staff_base,desk_processing='assisted')
    assert staff(state=assisted)['state']=='sent'
    preview=op('reprocessPreview')['rows']
    assert len(preview)==1 and preview[0]['basis']=='corroborated',preview
    saved=storage.load()
    old=copy.deepcopy(saved)
    old['requests'][ref]['desk_in'][-1]['evidence'].pop('dkim_fallback')
    storage.save(old)
    assert not op('reprocessPreview')['rows']
    storage.save(saved)
    op('reprocessApply',tokens=[preview[0]['token']])
    assert not op('reprocessPreview')['rows'] and op('detail')['state']=='no_record' and not storage.load()['mail']
    smtp.assert_not_called()
    print('PASS corroborated final replies, ambiguous authentication, holds, legacy evidence and saved review')
    original_state=copy.deepcopy(base)
    # Contact management regression
    import editor
    refused='We cannot process this request because the information in it indicates that you live outside the United States, in the United Kingdom. Example collects and processes U.S. data only.'
    assert editor.reason('Legally required to retain your records')=='Legal retention'
    assert editor.reason('We decline.\nFrom: You live outside our country')=='Other refusal'
    response=arrive(text=refused,state=original_state,sender='example.org')
    label='answer-refused'
    args=dict(ref=ref,label=label)
    assert response['requests'][ref]['state']=='answered', response['requests'][ref].get('manual_flags')
    # A final answer after a refused request and a rejected draft.
    saved_refusal=copy.deepcopy(response)
    records.clear_mail(saved_refusal,lambda x:x['label']==label,sent=False)
    old=saved_refusal['requests'][ref]
    old['manual_flags']=sorted(set(old.get('manual_flags',[])+['reply_rejected']))
    final_text=('Thank you for your follow-up ('+ref+'). We have searched our database using the details '
                'in your original request and can confirm that we do not hold any personal information associated with them.')
    def later(state=saved_refusal,text=final_text,**kw):
        opts=dict(sender='example.org',auth=auth.replace('partner.example','example.org'))
        return arrive(state=state,text=text,**{**opts,**kw})['requests'][ref]
    assert later()['state']=='no_record'
    assert op('detail')['incoming'][-1]['superseded'] and not op('detail')['review']
    assert later(text='We have deleted all your personal data.')['state']=='done'
    assert later(state=response)['state']=='answered' and storage.load()['mail']
    for opts in [dict(auth=''),dict(text=final_text+' However we retain some files.'),
                 dict(text=final_text+' Please verify your email address.'),dict(text=final_text+' req-ffffeeee'),
                 dict(text='We are checking.\n> '+final_text)]:
        assert later(**opts)['state']=='answered',opts
        assert not op('reprocessPreview')['rows']
    held=copy.deepcopy(saved_refusal)
    held['requests'][ref]['manual_flags'].append('wants_id')
    assert later(state=held)['state']=='answered' and not op('reprocessPreview')['rows']
    saved_refusal['desk_processing']='assisted'
    row=later()
    assert row['state']=='answered' and op('detail')['senderCheck']['classification']=='no_record'
    assert set(op('detail')['review'])=={'answered','refused','reply_rejected','unclear'}
    legacy=storage.load()
    entry=legacy['requests'][ref]['desk_in'][-1]
    for k in ['decision','delivery_notice','step','multipart']: entry.pop(k,None)
    storage.save(legacy)
    preview=op('reprocessPreview')['rows']
    assert len(preview)==1 and preview[0]['kind']=='no_record' and storage.load()==legacy
    token=preview[0]['token']
    for tokens in [[],[token,token],[token,'wrong']]:
        try: op('reprocessApply',tokens=tokens)
        except ValueError: pass
        else: raise AssertionError('Invalid selection')
    op('note',revision=revision(),text='Reviewed')
    try: op('reprocessApply',tokens=[token])
    except ValueError: pass
    else: raise AssertionError('Stale review')
    op('reprocessApply',tokens=[op('reprocessPreview')['rows'][0]['token']])
    assert not op('reprocessPreview')['rows'] and op('detail')['state']=='no_record'
    assert op('detail')['notes'][0]['text']=='Reviewed' and not storage.load()['mail']
    storage.save(response)
    print('PASS authenticated refusal follow-ups, review holds, saved preview and stale decisions')
    def read_editor(): return api.action(dict(op='editRead',**args))
    def rejected_editor(**kw):
        try: api.action(kw)
        except ValueError: return
        raise AssertionError('Should reject '+kw['op'])
    v=read_editor()
    assert v['kind']=='Location restriction' and 'voluntary deletion' in v['body'] and 'declined' in v['original']['body']
    assert not b.eligible(response)
    # Existing installations keep their queued wording until an explicit save.
    legacy=copy.deepcopy(response)
    legacy['requests'][ref].pop('reply_versions')
    legacy['mail'][0].update(v['original'])
    storage.save(legacy)
    old=read_editor()
    assert old['body']==v['original']['body'] and old['suggested']==v['body']
    def approve_current():
        d=api.action(dict(op='detail',ref=ref))
        api.action(dict(op='approve',ref=ref,hash=d['queue'][0]['hash'],revision=d['revision']))
    approve_current()
    grant=read_editor()
    assert grant['approved']
    v=api.action(dict(op='editRevoke',revision=grant['revision'],**args))
    assert not v['approved'] and not b.eligible(storage.load())
    save=dict(op='editSave',revision=v['revision'],subject='Follow-up ['+ref+']',body='Please confirm whether you hold any matching records.',**args)
    for sub in ['No reference',ref+'\r\nBcc: extra@example.org',ref+' req-deadbeef']:
        rejected_editor(**dict(save,subject=sub))
    rejected_editor(**dict(save,body=' '))
    rejected_editor(**dict(save,label='request'))
    rejected_editor(**dict(save,revision=old['revision']))
    cfg=dict(endpoint='http://localhost:11434',model='sample')
    with patch.object(local_ai,'config',return_value=cfg),patch.object(local_ai,'private_config',return_value=cfg),patch.object(local_ai,'connect'),patch.object(local_ai,'verify'),patch.object(local_ai,'call') as model:
        excerpt=api.action(dict(save,op='editPreview',body='Test test@example.org'))['excerpt']
        assert 'live outside' in excerpt and 'test@example.org' not in excerpt
        model.return_value={'message':{'content':'{"body":"Rewritten"}'}}
        rewrite=dict(save,op='editRewrite',destination=cfg,instructions='Make it brief',excerpt=excerpt)
        assert api.action(rewrite)['body']=='Rewritten'
        assert read_editor()['body']==old['body'] and 'Make it brief' in str(model.call_args)
        rejected_editor(**dict(rewrite,destination={}))
    api.action(save)
    rejected_editor(**save)
    assert not b.eligible(storage.load())
    changed=read_editor()
    assert changed['original']==v['original'] and changed['subject']==save['subject']
    api.action(dict(save,revision=changed['revision'],**changed['original']))
    assert read_editor()['body']==old['body']
    api.action(dict(save,revision=read_editor()['revision']))
    approve_current()
    ready=b.eligible(storage.load())
    assert len(ready)==1 and ready[0]['body']==save['body'] and ready[0]['to']=='privacy@example.org'
    assert not b.eligible(arrive(state=storage.load(),text='We received your updated request.'))
    storage.save(copy.deepcopy(base))
    print('PASS new and legacy refusals, redacted rewrite stub, revoke, history, restore, exact approval and stale protection')
    import contacts
    original_state=copy.deepcopy(base)
    orig=original_state['requests'][ref]
    orig['desk_out']=[dict(to='privacy@example.org',subject=orig['subject'],body=orig['body'],label='request',date='2026-12-01')]
    target='privacy.compliance@example.org'
    redirect=('Thank you for contacting Example. You have reached the incorrect email address for removal requests. '
              'All privacy inquiries should be directed to our Privacy Compliance Department at:\n'+target+
              '\nKindly resend your request to the email address above.\n______ From: user@example.org')
    state=arrive(text=redirect,state=original_state,sender='example.org')
    detail=api.action(dict(op='detail',ref=ref))
    assert detail['suggestedContact']==target and detail['contact']['active']=='privacy@example.org', detail['review']
    assert 'redirect' in detail['review'] and not b.eligible(state)
    assert not contacts.candidate(redirect.split('______')[0]+' or second@example.org')
    cmd=dict(op='contact',key='demo',stamp=detail['contact']['stamp'],action='requeue',
             address=target,ref=ref,revision=detail['revision'])
    def denied(**changes):
        try: api.action(cmd|changes)
        except ValueError: return
        raise AssertionError('Unsafe contact change')
    denied(address='privacy@example.org')
    denied(address='one@example.org\nBcc: two@example.org')
    denied(revision='stale')
    api.action(cmd)
    denied()
    state=storage.load()
    msg=b.eligible(state)
    assert len(msg)==1 and msg[0]['to']==target and msg[0]['ref']==ref and msg[0]['body']==orig['body']
    for change in ('tamper','hold','limit','excluded','uncertain'):
        alt=copy.deepcopy(state)
        row=alt['requests'][ref]
        if change=='tamper': row['body']+='Changed'
        if change=='hold': row['manual_flags']=['stranger']
        if change=='limit': alt['gmail_attempts']={mailbase.day():b.limit()}
        if change=='excluded': alt['skip']=['demo']
        if change=='uncertain': alt['gmail_uncertain']={'ref':ref}
        assert not b.eligible(alt),change
    changed=arrive(state=state,text="Thank you for contacting us.")
    assert not b.eligible(changed) and not changed["requests"][ref].get("desk_requeue")
    storage.save(state)
    def refreshed(state):
        return contacts.roster.take(state,{'demo':dict(name='Example Inc',email='updated@example.org')})
    with patch.object(contacts.roster,'load_brokers',refreshed):
        contacts.refresh(state)
    assert b.eligible(state)==msg
    alt=copy.deepcopy(state)
    contacts.change(alt,dict(key='demo',action='restore',stamp=b.digest(alt['brokers']['demo'])))
    assert alt['brokers']['demo']['email']=='updated@example.org' and not b.eligible(alt)
    mail=smtp.return_value.__enter__.return_value
    mail.send_message.return_value={}
    smtp.assert_not_called()
    mailbase.deliver(state,msg,'dummy',lambda:True)
    mail.send_message.assert_called_once()
    assert not records.unsent(state) and state['requests'][ref]['state']=='sent'
    assert state['requests'][ref]['desk_out'][-1]['to']==target and not b.reasons(state,state['requests'][ref])
    smtp.reset_mock()
    storage.save(copy.deepcopy(base))
    print('PASS address redirect, exact resend, refresh, restore, stale approval, caps, single mock delivery')
    def decide(choice,d=None,**kw):
        d=d or op('detail')
        return op('outcome',choice=choice,revision=d['revision'],check=d['check'],**kw)
    def blocked(choice,d=None):
        try: decide(choice,d)
        except ValueError: return
        raise AssertionError('Unsafe decision')
    with patch.object(local_ai,'mark') as mark:
        verified=arrive()
        assert verified['requests'][ref]['state']=='no_record' and not op('detail')['review']
        assert op('detail')['incoming'][-1]['verified_alternate']
        assert op('dashboard')['items'][0]['state']=='no_record'
        mark.assert_not_called()
        arrive(text='What is this?')
        mark.assert_called_once()
    for change in (dict(parent='<wrong@example.org>'),dict(auth=''),dict(auth=auth.replace('mx.google.com','untrusted.example')),
                   dict(auth=auth.replace('dmarc=pass','dmarc=fail')),dict(auth=auth.replace('partner.example','other.example')),
                   dict(auth='bad.example; dmarc=pass',extra='Authentication-Results: '+auth+'\r\n'),
                   dict(sender='partner.example.attacker.test',auth=auth.replace('partner.example','partner.example.attacker.test')),
                   dict(text=body+' req-12345678')):
        assert arrive(**change)['requests'][ref]['state']=='sent'
    saved=arrive(auth='')
    row=saved['requests'][ref]
    row['desk_in'][-1].pop('evidence')
    saved['mail']=[dict(ref=ref,label='reminder',subject='test',body='test')]
    storage.save(saved)
    d=op('detail')
    info=d['senderCheck']
    assert info['canReplay'] and info['website'] and info['classification']=='no_record' and not info['evidence']
    op('note',revision=d['revision'],text='Independently checked')
    blocked('replay',d)
    decide('replay')
    assert op('detail')['state']=='no_record' and not records.unsent(storage.load()) and not op('detail')['review']
    assert 'desk_domains' not in storage.load()
    blocked('done')
    storage.save(saved)
    decide('remember')
    assert op('detail')['senderCheck']['approved']
    other=copy.deepcopy(base)
    other['brokers']['demo']['rights_url']=''
    other['desk_domains']=storage.load()['desk_domains']
    assert arrive(state=other)['requests'][ref]['state']=='no_record'
    assert arrive(state=other,auth='')['requests'][ref]['state']=='sent'
    decide('forget',domain='partner.example')
    assert not op('detail')['senderCheck']['approved']
    for choice,expected in [('received','acknowledged'),('waiting','sent'),('ignore','sent'),('done','done'),('no_record','no_record')]:
        storage.save(saved)
        decide(choice)
        after=storage.load()
        assert after['requests'][ref]['state']==expected and not op('detail')['review']
        assert not b.eligible(after,True)
        assert not after.get('gmail_attempts')
    saved['gmail_uncertain']=dict(ref=ref)
    storage.save(saved)
    blocked('no_record')
    smtp.assert_not_called()
    print('PASS sender evidence, authenticated alternate, legacy no-record replay, domain approval, holds and manual outcomes')

    import processing
    def receipt(level='assisted',sender='example.org',subject='(Request ID: ABCDEFGHJ) Request logged successfully',
                body='Your privacy enquiry is in our queue.',duplicate=False,passed=True,parent=''):
        state=copy.deepcopy(base)
        state['desk_processing']=level
        if duplicate:
            state['requests']['req-11111111']=dict(state['requests'][ref],ref='req-11111111')
        evidence=auth.replace('partner.example',sender) if passed else ''
        raw=('From: Agent <team@'+sender+'>\r\nSubject: '+subject+'\r\nAuthentication-Results: '+evidence+'\r\n'+('In-Reply-To: '+parent+'\r\n' if parent else '')+'\r\n'+body).encode()
        def receive(state,**kw):
            row=state['requests'][ref]
            return [jobs.inbound.read_message(state,state['profile'],{ref:row},set(),set(),ref,
                    'subject' if ref in subject else 'domain',raw)]
        with patch.object(jobs.inbound,'inbox',side_effect=receive):
            jobs.run(state,'dummy',540,False)
        return storage.load()['requests'][ref]
    # Production mailbox handling with synthetic Gmail messages, no network.
    progress=receipt(subject='Request ID: ZXCDE123',body='Your request is currently under review.')
    assert progress['state']=='acknowledged' and progress['due_at']==r['due_at']
    assert progress['desk_in'][-1]['routine']=='progress'
    assert receipt(subject='Request ID: ZXCDE123',body='Your request is under review. Please verify your email address.')['state']=='sent'
    assert op('dashboard')['items'][0]['externalStep']=='verified'
    assert receipt(subject='Request ID: ZXCDE123',body='Your request is currently under review.',duplicate=True)['state']=='sent'
    assert receipt(subject='Request ID: ZXCDE123',body='Your request is currently under review.',passed=False)['state']=='sent'
    assert receipt(subject='Request ID: ZXCDE123',body='Your request is currently under review.',level='manual')['state']=='sent'
    for phrase,outcome in [('We have deleted all your personal data.','done'),('We have no records for you.','no_record')]:
        args=dict(subject='Your privacy request',body=phrase,level='autonomous',parent='<outgoing@example.org>')
        assert receipt(**args)['state']==outcome
        audit=op('detail')['incoming'][-1]['decision']
        assert audit['reference']=='absent' and audit['sender'] and audit['thread'] and audit['after']==outcome
        for change in [dict(parent=''),dict(passed=False),dict(duplicate=True),dict(level='assisted'),dict(level='manual'),
                       dict(subject='Other request'),dict(body=phrase+' Except billing records.'),dict(body=phrase+' req-ffffffff'),
                       dict(body=phrase+' Please verify your email address.'),dict(parent='<wrong@example.org>')]:
            assert receipt(**{**args,**change})['state']=='sent',change
    mixed=receipt(level='autonomous',subject='Re: '+r['subject'],body='We have deleted all your personal data. Please verify your email address.')
    assert mixed['state']=='sent' and mixed['desk_in'][-1]['step']=='verified'
    op('recordStep',revision=revision(),kind='verified',ticket='TEST-STEP')
    assert op('dashboard')['items'][0]['stepRecorded'] and op('detail')['held']
    op('undoStep',revision=revision(),kind='verified')
    assert not op('dashboard')['items'][0]['stepRecorded']
    def batch(state,**kw):
        items=[]
        for message in ('Please verify your email address.', 'We have deleted all your personal data.'):
            raw=('From: team@example.org\r\nSubject: Re: '+r['subject']+'\r\nAuthentication-Results: '+
                 auth.replace('partner.example','example.org')+'\r\n\r\n'+message).encode()
            items.append(jobs.inbound.read_message(state,state['profile'],state['requests'],set(),set(),ref,'subject',raw))
        return items
    with patch.object(jobs.inbound,'inbox',side_effect=batch):
        jobs.run(copy.deepcopy(base),'dummy',540,False)
    assert op('detail')['state']!='done' and op('detail')['incoming'][-1]['batch_hold']
    print('PASS progress triage, changed subjects, step holds and decision evidence')

    row=receipt()
    assert row['state']=='acknowledged' and row['their_ref']=='ABCDEFGHJ' and not op('detail')['held']
    assert row['due_at']==r['due_at']
    assert receipt(duplicate=True)['state']=='sent'
    assert receipt(passed=False)['state']=='sent'
    assert receipt(level='manual')['state']=='sent'
    assert receipt(body='Please click this link to verify your identity.')['state']=='sent'
    assert receipt(subject='Out of office '+ref,body='I am on annual leave.')['state']=='sent'
    assert not op('detail')['held']
    assert receipt(subject='Re: '+r['subject'],body=body)['state']=='sent'
    assert receipt(level='autonomous',subject='Re: '+r['subject'],body=body)['state']=='no_record'
    assert receipt(level='autonomous',subject='Re: '+r['subject'],body=body,passed=False)['state']=='sent'
    # Simulate the v0.10 manual acknowledgement with a retained sender hold.
    receipt(passed=False)
    old=storage.load()
    row=old['requests'][ref]
    row['desk_in'][0].pop('evidence')
    row['desk_in'][0]['truncated']=True
    outcomes.apply(old,row,'received','Manual outcome')
    storage.save(old)
    assert processing.recovery(old)==[ref] and not b.review(old,row)
    dash=op('dashboard')
    assert dash['items'][0]['held'] and dash['recover']==[ref]
    op('processing',level='autonomous',recover=dash['recoverKey'])
    healed=storage.load()
    assert not op('detail')['held'] and op('detail')['ticket']=='ABCDEFGHJ'
    assert healed['requests'][ref]['due_at']==r['due_at'] and not processing.recovery(healed)
    healed['requests'][ref]['due_at']=1
    tracker.chase(healed)
    assert b.eligible(healed,True)[0]['label']=='reminder'
    row['manual_flags'].append('bounced')
    assert not processing.recovery(old)
    receipt(passed=False)
    decide('received')
    assert not op('detail')['held'] and op('detail')['state']=='acknowledged'
    # Local AI can only apply an authenticated, ambiguous receipt in Autonomous mode.
    cfg=dict(mode='automatic',generation='sample',model='example')
    b.write(b.CONTROL/'ollama.json',cfg)
    for passed in (False,True):
        row=receipt(level='autonomous',subject='Follow-up '+ref,body='The team has your file.',passed=passed)
        with local_ai.guard():
            local_ai.save_result(ref,row,cfg,dict(category='processing',confidence='high',reply='',summary='Pending',next_step='Wait'),'inbox',None)
        processing.consume()
        processing.consume()
        assert op('detail')['state']==('acknowledged' if passed else 'sent')
        assert op('detail')['held']!=passed
        assert op('detail')['aiReceipt']==passed
    smtp.assert_not_called()
    print('PASS processing modes, legacy hold recovery, AI boundaries, receipts, deadlines and reminders')
    # Personal-inbox steps must work without a saved reply or mailbox access.
    storage.save(base)
    before=storage.load()
    rev=revision()
    assert not op('detail')['incoming']
    op('recordStep',revision=rev,kind='verified',ticket='TEST-CASE_123')
    assert op('detail')['steps']['verified']['ticket']=='TEST-CASE_123'
    for k,t,v in [('submitted','',rev),('verified','',revision()),('submitted','https://example.org/link',revision()),('done','',revision())]:
        try: op('recordStep',revision=v,kind=k,ticket=t)
        except ValueError: pass
        else: raise AssertionError('Invalid external step accepted')
    op('recordStep',revision=revision(),kind='submitted')
    after=storage.load()
    assert set(after['requests'][ref].pop('desk_steps'))=={'verified','submitted'} and before==after
    assert 'TEST-CASE_123' not in str([op('dashboard'),api.fdb_request_history(ref),api.fdb_requests()])
    op('undoStep',revision=revision(),kind='verified')
    assert list(op('detail')['steps'])==['submitted']
    for status in ('done','no_record','draft','bounced','form'):
        closed=copy.deepcopy(before)
        closed['requests'][ref]['state']=status
        storage.save(closed)
        try: op('recordStep',revision=revision(),kind='verified')
        except ValueError: pass
        else: raise AssertionError('Recorded on inactive request')
    smtp.assert_not_called()
    print('PASS external verification and form records, privacy, stale submissions, undo and unchanged reminders')

# Use only synthetic Gmail responses. No network, messages or live campaign files.
import housekeeping as hk
from unittest.mock import MagicMock
with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ,FDB_HOME=temp):
    api.PRIVATE=b.ROOT=b.CONTROL=Path(temp)
    (b.CONTROL/'cutover').touch()
    s=storage.load()
    person.set_profile(s,'Test Example','test@gmail.com','','','United Kingdom','uk','test@example.org',True)
    s['brokers']['test']=dict(name='Example',email='help@example.org',website='')
    row=tracker.prepare(s,1)[0]
    ref=row['ref']
    tracker.mark_sent(s,[ref])
    row['state']='done'
    raw=f'From: help@example.org\r\nSubject: Re: {ref}\r\nMessage-ID: <x@example.org>\r\n\r\nDeleted'.encode()
    msg=dict(subject='Re: '+ref,sender='help@example.org',body='Deleted',date='2026-12-01',kind='done')
    row['desk_in']=[msg]
    s['read']=['<x@example.org>']
    storage.save(s)
    assert hk.matches(s,ref,msg,raw) and not hk.matches(s,ref,msg,raw+b'!')
    assert not hk.matches(s,ref,dict(msg,truncated=True),raw)
    assert hk.matches(s,ref,dict(msg,raw_hash=hk.sha(raw)),raw)
    client=MagicMock()
    box=client.return_value.__enter__.return_value
    box.list_folders.return_value=[((br'\All',),b'/','All'),((br'\Trash',),b'/','Bin')]
    box.search.return_value=[51]
    metadata={b'X-GM-MSGID':42,b'FLAGS':(),b'X-GM-LABELS':(br'\Inbox',),b'RFC822.SIZE':len(raw)}
    def fetch(ids,fields):
        if fields==['BODY.PEEK[]']: return {51:{b'BODY[]':raw}}
        if fields==['X-GM-LABELS']: return {51:{b'X-GM-LABELS':()}}
        return {51:metadata}
    box.fetch.side_effect=fetch
    box._imap.uid.return_value=('OK',[])
    def clean():
        return hk.run('test@gmail.com','fake',client)
    clean()
    client.assert_not_called()
    api.action(dict(op='housekeeping',enabled='on',done='on',no_record='on'))
    assert not clean()
    client.assert_not_called()
    c=hk.config()
    for state in ('acknowledged','sent','form','refused','bounced'):
        assert not hk.eligible(s,dict(row,state=state),c)
    assert hk.eligible(s,dict(row,state='no_record'),c)
    assert not hk.eligible(s,dict(row,late_reply=True),c)
    assert not hk.eligible(dict(s,gmail_uncertain={'ref':ref}),row,c)
    assert len(hk.panel(s)['candidates'])==1
    with patch.object(hk.time,'time',return_value=c['since']+86401):
        metadata[b'FLAGS']=(br'\Flagged',)
        assert '0 changed' in clean()
        metadata[b'FLAGS']=()
        with patch.object(hk,'preserve',side_effect=OSError):
            try: clean()
            except OSError: pass
            else: raise AssertionError('Disk failure ignored')
        box._imap.uid.assert_not_called()
        assert '1 changed' in clean()
        assert (b.ROOT/'originals'/(hk.sha(raw)+'.eml')).read_bytes()==raw
        assert not clean()
        box._imap.uid.assert_called_once_with('STORE','51','-X-GM-LABELS.SILENT',r'(\Inbox)')
        hk.configure(dict(enabled='on',done='on',trash='on'))
        assert not clean()
    with patch.object(hk.time,'time',return_value=c['since']+93*86400):
        assert '0 changed' in clean()
        metadata[b'X-GM-LABELS']=()
        (b.CONTROL/'master-paused').touch()
        assert not clean()
        (b.CONTROL/'master-paused').unlink()
        assert '1 changed' in clean()
        assert not clean()
        box.move.assert_called_once_with([51],'Bin')
    print('PASS housekeeping off, grace, holds, exact copies, failed disk, archive once, retention and Bin')

import correspondence as cr
with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ,FDB_HOME=temp), patch('smtplib.SMTP_SSL') as smtp:
    b.ROOT=b.CONTROL=api.PRIVATE=Path(temp)
    (b.CONTROL/'cutover').touch()
    (b.CONTROL/'enabled').touch()
    s=storage.load()
    person.set_profile(s,'Test Example',mailbase.ACCOUNT,'','','United Kingdom','uk','test@example.org',True)
    s['brokers']['demo']=dict(name='Example Inc',email='privacy@example.org')
    r=tracker.prepare(s,1)[0]
    ref=r['ref']
    tracker.mark_sent(s,[ref])
    r['sent_ids']=['<outgoing@example.org>']
    r['desk_out']=[dict(to='privacy@example.org',label='request',bounced=False,date=mailbase.day())]
    s['desk_processing']='autonomous'
    cfg=dict(mode='automatic',generation='sample',model='example')
    b.write(b.CONTROL/'ollama.json',cfg)
    auth='mx.google.com; dkim=pass header.i=@example.org; dmarc=pass header.from=example.org'
    cr.configure(s,dict(mode='automatic',consent=cr.SAFE,delay=1))
    body='We offer an advertising opt-out.'
    raw=('From: privacy@example.org\r\nSubject: Re: '+r['subject']+'\r\nIn-Reply-To: <outgoing@example.org>\r\nAuthentication-Results: '+auth+'\r\n\r\n'+body).encode()
    def inject(state,**kw):
        return [jobs.inbound.read_message(state,state['profile'],{ref:state['requests'][ref]},set(),set(),ref,'subject',raw)]
    with patch.object(jobs.inbound,'inbox',side_effect=inject):
        jobs.run(s,'dummy',540,False)
    s=storage.load()
    r=s['requests'][ref]
    assert cr.recipient(s,r),r
    a=local_ai.save_result(ref,r,cfg,dict(category='advertising_opt_out',confidence='high',reply=cr.SAFE,summary='Ads',next_step='Clarify'),'inbox',None)
    original=copy.deepcopy(s)
    for field,value in [('reply','Withdraw my request.'),('confidence','low'),('category','identity_check'),('origin','paste')]:
        assert not cr.stage(s,{ref:dict(a,**{field:value})})
    jobs.processing.consume()
    staged=storage.load()
    assert len(staged['mail'])==1 and staged['requests'][ref]['reply_grant']['auto']
    staged['requests'][ref]['reply_grant']['after']=1
    assert b.eligible(staged)[0]['body']==cr.SAFE
    edit=dict(ref=ref,label=cr.LABEL)
    ai_grant=api.action(dict(op="editRead",**edit))
    assert ai_grant["approved"]
    ai_open=api.action(dict(op="editRevoke",revision=ai_grant["revision"],**edit))
    api.action(dict(op="editSave",revision=ai_open["revision"],subject="Question "+ref,body="Please clarify.",**edit))
    revision_state=storage.load()
    assert not records.unsent(revision_state) and not cr.stage(revision_state,{ref:a})
    proposal=cr.view(revision_state)[0]
    assert proposal["subject"]=="Question "+ref and proposal["body"]=="Please clarify."
    cr.action(revision_state,dict(op="replyApprove",tokens=[proposal["token"]]))
    assert not b.eligible(revision_state)
    revision_state["requests"][ref]["reply_grant"]["after"]=1
    assert b.eligible(revision_state)[0]["subject"]==proposal["subject"]
    storage.save(staged)
    with patch.object(jobs.inbound,'inbox',side_effect=inject):
        jobs.run(staged,'dummy',540,False)
    assert not records.unsent(staged) and not cr.view(staged)
    assert cr.stage(s,{ref:a}), (r,outcomes.inspect(s,r))
    assert not cr.stage(s,{ref:a}) and not b.eligible(s)
    assert cr.view(s)[0]['queued']
    cr.action(s,dict(op='replyCancel',tokens=[cr.view(s)[0]['token']]))
    assert not cr.stage(s,{ref:a}) and not records.unsent(s)
    cr.configure(s,dict(mode='draft'))
    assert not cr.view(s)
    cr.configure(s,dict(mode='approval',delay=1))
    token=cr.view(s)[0]['token']
    r['desk_suggestion']=dict(text='Can you clarify?',analysis=a['id'],source=a['source'])
    try: cr.action(s,dict(op='replyApprove',tokens=[token]))
    except ValueError: pass
    else: raise AssertionError('accepted stale approval')
    cr.action(s,dict(op='replyApprove',tokens=[cr.view(s)[0]['token']]))
    assert not b.eligible(s)
    r['reply_grant']['after']=1
    assert b.eligible(s)[0]['body']=='Can you clarify?'
    for field in ('new','target','cap','tamper','closed','auth'):
        alt=copy.deepcopy(s)
        row=alt['requests'][ref]
        if field=='new': row['desk_in'].append(dict(row['desk_in'][0]))
        if field=='target': alt['brokers']['demo']['email']='other@example.org'
        if field=='cap': alt['gmail_attempts']={mailbase.day():b.limit()}
        if field=='tamper': alt['mail'][0]['body']='Changed'
        if field=='closed': row['state']='done'
        if field=='auth': row['desk_in'][0]['evidence']['aligned']=False
        assert not b.eligible(alt),field
    smtp.assert_not_called()
    mail=smtp.return_value.__enter__.return_value
    mail.send_message.return_value={}
    assert len(mailbase.deliver(s,b.eligible(s),'dummy',lambda:True))==1
    mail.send_message.assert_called_once()
    assert s['gmail_attempts'][mailbase.day()]==1 and not cr.view(s) and not records.unsent(s)
    assert r['desk_out'][-1]['body']=='Can you clarify?' and r['state']==original['requests'][ref]['state']
    print('PASS AI permissions, authenticated clarification, delay, veto, stale edits, recipient, cap and one mock handoff')

# OpenAI-compatible provider tests. Local transport only and fictional responses.
with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,FDB_HOME=tmp,VIEW_KEY='z'*40), patch('smtplib.SMTP_SSL') as smtp:
    import compat
    api.PRIVATE=b.ROOT=b.CONTROL=Path(tmp)
    (b.CONTROL/'cutover').touch()
    s=storage.load()
    person.set_profile(s,'Example Person',mailbase.ACCOUNT,'','','United Kingdom','uk','test@example.org',True)
    s['brokers']['demo']=dict(name='Example Inc',email='privacy@example.org')
    r=tracker.prepare(s,1)[0]
    ref=r['ref']
    tracker.mark_sent(s,[ref])
    r.update(state='answered',desk_in=[dict(sender='privacy@example.org',subject='Test',
        date='2026-12-10',kind='refused',body='Hello Example Person, we cannot process this.')])
    records.queue(s,s['profile'],s['brokers']['demo'],ref,'answer-refused','Re: '+r['subject'],'Please clarify.')
    storage.save(s)
    calls=[]
    token='fictional-test-key'
    class Gateway(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_GET(self):
            calls.append((self.path,self.headers.get('Authorization'),None))
            if self.path.startswith('/redirect'):
                self.send_response(302)
                self.send_header('Location','/api/models')
                self.end_headers()
            else:
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"data":[{"id":"siwc/gpt-test"},{"id":"workspace-model"}]}')
        def do_POST(self):
            payload=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            calls.append((self.path,self.headers.get('Authorization'),payload))
            if self.headers.get('Authorization')!='Bearer '+token:
                self.send_error(401)
                return
            answer=dict(category='refusal',confidence='medium',summary='Declined',next_step='Check reason',reply='')
            if 'Rewrite only' in payload['messages'][0]['content']:
                answer=dict(body='Please check your records.')
            text=json.dumps(answer) if payload['model']!='invalid' else 'invalid'
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(dict(choices=[dict(message=dict(content=text),finish_reason='stop')])).encode())
    with HTTPServer(('127.0.0.1',0),Gateway) as srv:
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        url='http://127.0.0.1:'+str(srv.server_port)
        options=dict(provider='openai',endpoint=url+'/api',model='siwc/gpt-test',apiKey=token)
        for raw in ('http://user:pass@localhost/api','http://169.254.169.254/v1','http://8.8.8.8/v1',
                    url+'/api?secret=x',url+'/api/../v1',url+'/v1/chat/completions'):
            rejected_ai('aiModels',**dict(options,endpoint=raw))
        rejected_ai('aiModels',**dict(options,endpoint=url+'/redirect'))
        assert len(calls)==1
        assert op('aiModels',**options)['models']==['siwc/gpt-test','workspace-model']
        assert calls[-1]==('/api/models','Bearer '+token,None)
        op('aiTest',**dict(options,endpoint=url+'/v1/'))
        assert not local_ai.config() and calls[-1][0]=='/v1/chat/completions'
        assert 'Example Person' not in str(calls) and ref not in str(calls)
        assert set(calls[-1][2])=={'model','messages','stream'}
        op('aiSave',**options)
        dest=local_ai.config()
        assert dest['hasKey'] and token not in json.dumps(op('dashboard'))
        assert (b.CONTROL/'ai-provider.json').stat().st_mode & 0o777==0o600
        reuse=dict(options,apiKey='',connection=dest['connection'])
        op('aiModels',**reuse)
        assert calls[-1][1]=='Bearer '+token
        op('aiModels',**dict(reuse,endpoint=url+'/api/v1'))
        assert calls[-1]==('/api/v1/models',None,None)
        rejected_ai('aiSave',**dict(reuse,clearKey=True))
        rejected_ai('aiSave',**dict(reuse,model='invalid'))
        assert local_ai.config()==dest
        assert op('aiAnalyse',destination=dest,revision=revision(),excerpt=op('detail')['excerpt'])['category']=='refusal'
        assert calls[-1][0]=='/api/chat/completions' and 'Example Person' not in str(calls[-1][2])
        label='answer-refused'
        v=op('editRead',label=label)
        assert op('editRewrite',label=label,revision=v['revision'],destination=dest,excerpt='Rewrite please')['body']=='Please check your records.'
        assert storage.load()==s
        op('aiSave',**dict(reuse,mode='assisted'))
        rejected_ai('aiAnalyse',destination=dest,revision=revision(),excerpt='Stale')
        m=dict(r['desk_in'][0],body='Example Person, please review.')
        local_ai.mark(m)
        r['desk_in'].append(m)
        storage.save(s)
        assert local_ai.tick() and not local_ai.tick()
        assert local_ai.results()[ref]['provider']=='openai' and token not in str(local_ai.results())
        assert storage.load()==s
        op('aiOff')
        assert not local_ai.config() and not (b.CONTROL/'ai-provider.json').exists()
        smtp.assert_not_called()
        srv.shutdown()
    print('PASS OpenAI-compatible routes, key isolation, chat test, analysis, rewrites, background processing and no mail')

# Pool and routing, including actual HTTP failure handling with synthetic model responses.
import routing
with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,FDB_HOME=tmp,VIEW_KEY='q'*40), patch('smtplib.SMTP_SSL') as smtp:
    api.PRIVATE=b.ROOT=b.CONTROL=Path(tmp)
    (b.CONTROL/'cutover').touch()
    traces=[]
    class Routed(OllamaStub):
        def do_POST(self):
            payload=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            traces.append((self.path,self.headers.get('Authorization'),payload['model']))
            if self.path=='/api/show':
                self.respond(dict(capabilities=['completion']))
                return
            if self.path=='/v1/chat/completions' and status:
                self.send_error(status)
                return
            item=dict(category='refusal',confidence='medium',summary='Example',next_step='Review',reply='Please clarify.')
            if 'Rewrite only' in payload['messages'][0]['content']:
                item=dict(body='Edited response.')
            result=dict(message=dict(content=json.dumps(item)))
            self.respond(result if self.path=='/api/chat' else dict(choices=[result]))
    with HTTPServer(('127.0.0.1',0),Routed) as srv:
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        url='http://127.0.0.1:'+str(srv.server_port)
        status=0
        default=dict(endpoint=url,model='example:latest')
        op('aiSave',**default)
        assert local_ai.config()==default
        gateway=dict(provider='openai',model='siwc-test',apiKey=token,endpoint=url+'/v1')
        api.action(dict(op='aiAdd',name='Gateway',destination=default,**gateway))
        c=local_ai.config()
        key=next(iter(c['pool']))
        assert token not in str(c) and not c.get('routes')
        op('aiCheckSaved',destination=c,id=key)
        assert traces[-1][1]=='Bearer '+token
        rules={k:dict(routing.DEFAULT) for k in routing.TASKS}
        for task in ('inbox','receipt'):
            rules[task]['local']=True
        for task in ('legal','refusal','draft','rewrite'):
            rules[task]=dict(primary=key,fallback='default',local=False)
        rejected_ai('routeSave',destination=c,routes=dict(rules,inbox=dict(rules['inbox'],fallback=key)))
        rejected_ai('routeSave',destination=c,routes=dict(rules,inbox=dict(rules['inbox'],primary=key)))
        op('routeSave',destination=c,routes=rules)
        rejected_ai('routeSave',destination=c,routes=rules)
        c=local_ai.config()
        rejected_ai('aiRemove',destination=c,id=key)
        rejected_ai('aiSave',routingId=c['routingId'],**gateway)
        assert local_ai.config()==c
        traces.clear()
        for text,task in [('Other topic','inbox'),('Request received','receipt')]:
            result=local_ai.infer(c,text)
            assert result['route']['task']==task and result['route']['draftSkipped'] and result['reply']==''
        assert all(path.startswith('/api/') and not auth for path,auth,_ in traces)
        for text,task in [('We cannot process this','refusal'),('Legal obligation','legal')]:
            result=local_ai.infer(c,text)
            assert result['route']['task']==task and result['route']['profile']=='Gateway'
        for status in (429,503):
            traces.clear()
            result=local_ai.infer(c,'Request denied')
            assert result['route']['fallback'] and result['route']['model']==default['model']
            assert [x[0] for x in traces]==['/v1/chat/completions','/api/show','/api/chat']
        status=401
        traces.clear()
        try: local_ai.infer(c,'Request denied')
        except ValueError: pass
        else: raise AssertionError('Authentication error bypassed')
        assert len(traces)==1
        status=0
        with patch.object(local_ai,'connect',side_effect=routing.Unavailable('offline')):
            try: local_ai.infer(c,'Received')
            except routing.Unavailable: pass
            else: raise AssertionError('Local-only task failed open')
        assert len(traces)==1
        rules['inbox']['local']=False
        op('routeSave',destination=c,routes=rules)
        c=local_ai.config()
        result=local_ai.infer(c,'Other topic')
        assert result['route']['draftRoute']['model']=='siwc-test'
        assert any(x['fallback']==2 for x in routing.usage().values())
        status=0
        s=storage.load()
        person.set_profile(s,'Example Person',mailbase.ACCOUNT,'','','United Kingdom','uk','test@example.org',True)
        s['brokers']['demo']=dict(name='Example Inc',email='privacy@example.org')
        r=tracker.prepare(s,1)[0]
        ref=r['ref']
        tracker.mark_sent(s,[ref])
        r.update(state='answered',desk_in=[dict(body='We cannot process this.',sender='privacy@example.org',kind='refused')])
        records.queue(s,s['profile'],s['brokers']['demo'],ref,'answer-refused','Re: '+r['subject'],'Please clarify.')
        storage.save(s)
        v=op('editRead',label='answer-refused')
        rewritten=op('editRewrite',label='answer-refused',revision=v['revision'],destination=c,excerpt='Please clarify.')
        assert rewritten['route']['profile']=='Gateway' and rewritten['body']=='Edited response.'
        assert storage.load()==s
        result=op('aiAnalyse',revision=revision(),destination=c,task='legal',excerpt='Example question')
        assert result['model']=='siwc-test' and result['route']['task']=='legal'
        assert token not in str(op('dashboard'))
        assert token not in str(routing.usage()) and 'Other topic' not in str(routing.usage())
        op('routeSave',destination=c,routes={k:dict(routing.DEFAULT) for k in routing.TASKS})
        op('aiRemove',destination=local_ai.config(),id=key)
        assert token not in str(local_ai.private_config())
        op('aiOff')
        smtp.assert_not_called()
        srv.shutdown()
    print('PASS routing, fallback, local-only isolation, no auth retry, usage and connection removal')
