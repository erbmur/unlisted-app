"""Optional, aggregate-only notifications. One worker owns the delivery journal."""
import json
import re
import secrets
import time
from datetime import timedelta
from urllib.parse import urlsplit

import httpx
import mode as b
import local_ai


def read(path):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return {}


def settings():
    return read(b.CONTROL/'notifications.json')


def public():
    c = settings()
    last = read(b.CONTROL/'notification-status.json')
    return dict(url=c.get('url', ''), provider=c.get('provider', 'off'), at=c.get('at', '08:00'),
                **{k:c.get(k, True) for k in ('daily', 'review', 'failure')},
                status=last.get('status') if last.get('id') == c.get('id') else None)


def configure(d, state):
    provider = d.get('provider')
    path = b.CONTROL/'notifications.json'
    if provider == 'off':
        path.unlink(missing_ok=True)
        return dict(message='Notifications disabled. Destination and token removed.')
    if provider not in ('gotify', 'ntfy', 'webhook'):
        raise ValueError('Choose a notification service.')
    old = settings()
    url = d.get('url', '').strip()
    token = d.get('secret', '').strip()
    if provider == old.get('provider') and (not url or url == old['url']):
        url = old['url']
        token = token or old['secret']
    try:
        parsed = urlsplit(url)
        valid = (parsed.scheme in ('http', 'https') and parsed.hostname and parsed.port != 0
                 and parsed.username is None and not parsed.fragment
                 and len(url) <= 2048 and re.fullmatch(r'[!-~]+', url)
                 and chr(92) not in url and httpx.URL(url).host == parsed.hostname)
    except (ValueError, httpx.InvalidURL):
        valid = False
    if not valid:
        raise ValueError('Enter a full HTTP or HTTPS destination without embedded credentials or fragments.')
    if provider == 'gotify' and (not token or parsed.query):
        raise ValueError('Enter the Gotify base URL without a query and supply an app token.')
    if provider == 'ntfy' and (not parsed.path.strip('/') or parsed.query):
        raise ValueError('Include the ntfy topic in the URL without query parameters.')
    if not re.fullmatch(r'[!-~]{0,1024}', token):
        raise ValueError('Check the token format.')
    at = d.get('at', '')
    if not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]', at):
        raise ValueError('Choose a London time.')
    prefs = {k:d.get(k)=='on' for k in ('daily','review','failure')}
    if not any(prefs.values()):
        raise ValueError('Select at least one event or choose Off.')
    b.write(path, dict(provider=provider, url=url, secret=token, at=at, **prefs,
                       id=secrets.token_hex(16), baseline=snapshot(state),
                       since=b.now().date().isoformat()))
    return dict(message='Preferences saved. Refresh after a test to see delivery status.')


def snapshot(s):
    flags = {}
    bounces = s.get('mail_bounces',0)
    for ref,r in s['requests'].items():
        review = b.review(s,r)
        if review and r['state'] != 'bounced' and 'uncertain_delivery' not in review:
            flags[b.digest(ref)] = b.digest([review, r.get('desk_in', [{}])[-1].get('recorded_at')
                                             if r.get('desk_in') else None])
        bounces += sum(bool(m.get('bounced')) for m in r.get('desk_out',[]))
    ai={}
    try:
        cfg=local_ai.config()
        if cfg.get('notify'):
            for ref,item in local_ai.results().items():
                if item.get('origin')=='inbox' and item.get('generation')==cfg.get('generation') and item.get('category'):
                    ai[b.digest(ref)]=item['source']
    except (ValueError,OSError,AttributeError):
        pass
    return dict(ai=ai,flags=flags, bounces=bounces, uncertain=bool(s.get('gmail_uncertain')))


def post(c, event, message, counts):
    url = c['url']
    headers = {}
    payload = dict(title='Unlisted', message=message)
    if c['provider'] == 'gotify':
        url = url.rstrip('/')+'/message'
        headers['X-Gotify-Key'] = c['secret']
        body = dict(json=dict(payload, priority=5))
    else:
        if c['secret']:
            headers['Authorization'] = 'Bearer '+c['secret']
        if c['provider'] == 'ntfy':
            headers['Title'] = 'Unlisted'
            body = dict(content=message.encode())
        else:
            body = dict(json=dict(payload, event=event, counts=counts))
    with httpx.stream('POST',url,headers=headers,timeout=6,follow_redirects=False,
                      trust_env=False,**body) as response:
        return 200 <= response.status_code < 300


def tick():
    c = settings()
    if not c or not b.master():
        return
    now = b.now()
    path = b.CONTROL/'notification-status.json'
    journal = read(path)
    if journal.get('id') != c['id']:
        journal = dict(id=c['id'], previous=c['baseline'], pending={})
    queue = journal['pending']
    test = read(b.CONTROL/'notification-test.json')
    if test.get('id') == c['id'] and test['nonce'] != journal.get('tested'):
        queue['test'] = ['Test notification from Unlisted.', {}]
        journal['tested'] = test['nonce']
    s = b.storage.load()
    prev = journal['previous']
    current = snapshot(s)
    completed=sum(prev.get('ai',{}).get(k)!=v for k,v in current['ai'].items())
    if not current['ai']:
        queue.pop('analysis',None)
    elif completed:
        n=completed+queue.get('analysis',['',{'analysed':0}])[1]['analysed']
        queue['analysis']=[f"New inbox analyses: {n}. Check Unlisted.",dict(analysed=n)]
    count = sum(prev['flags'].get(k)!=v for k,v in current['flags'].items())
    if c['review'] and count:
        queue['review'] = [f"Requests needing review: {len(current['flags'])}. Open Review in Unlisted.",
                           dict(open=len(current['flags']))]
    job = read(b.ROOT/'last-job.json')
    if job.get('stage') == 'sync' and b.fresh('heartbeat',180) and time.time()-(b.ROOT/'last-job.json').stat().st_mtime<180:
        return  # Never alert on the temporary SMTP reservation.
    if c['failure']:
        if current['bounces'] > prev['bounces']:
            queue['bounce'] = ['Mail bounced. Check delivery in Unlisted.', dict(bounced=current['bounces'])]
        if current['uncertain'] and not prev['uncertain']:
            queue['uncertain'] = ['Delivery uncertain. Check Gmail before retrying.', {}]
        failed = job.get('stage')=='failed'
        if failed and not journal.get('failed'):
            queue['mail'] = ['Mailbox job failed. Check Gmail access and the job in Settings.', {}]
        journal['failed'] = failed
        disconnected = b.receiving() and (b.CONTROL/'listener-error').exists()
        if disconnected and not journal.get('disconnected'):
            queue['listener'] = ['Gmail listener disconnected. Check connectivity and app password.', {}]
        journal['disconnected'] = disconnected
    journal['previous'] = current
    yesterday = (now.date()-timedelta(days=1)).isoformat()
    if (c['daily'] and yesterday >= c['since'] and now.strftime('%H:%M') >= c['at']
            and journal.get('summary') != yesterday):
        totals = s.get('reply_totals',{}).get(yesterday,{})
        sent = sum(m.get('date')==yesterday and not m.get('bounced')
                   for r in s['requests'].values() for m in r.get('desk_out',[]))
        counts = dict(sent=sent, replies=totals.get('replies',0), reported=totals.get('reported',0))
        queue['daily'] = [yesterday+' | Sent: {sent} | Replies: {replies} | Deletions reported: {reported}'.format(**counts),counts]
        journal['summary'] = yesterday
    if journal != read(path):
        b.write(path, journal)
    for event,(message,counts) in list(queue.items()):
        if settings().get('id') != c['id'] or not b.master():
            return
        if journal.get('retry',{}).get(event,0)>time.time() and event!='test':
            continue
        try:
            ok = post(c,event,message,counts)
        except Exception:
            ok = False
        journal['status'] = now.strftime('%Y-%m-%d %H:%M')+' · '+event+(' delivered' if ok else ' failed')
        if ok or event=='test':
            del queue[event]
            journal.setdefault('retry',{}).pop(event,None)
        else:
            journal.setdefault('retry',{})[event] = time.time()+900
        b.write(path,journal)


def loop():
    while True:
        try:
            tick()
            import updates
            updates.daily()
        except (Exception,SystemExit):
            print('Notification check failed. Check local configuration.',flush=True)
        time.sleep(20)
