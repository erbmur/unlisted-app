import os, sys, ssl, smtplib, imaplib, tempfile, time, json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from email.utils import getaddresses
from unittest.mock import patch, MagicMock
from fuck_data_brokers import storage, tracker, records, person, outbound, inbound

ACCOUNT = os.getenv('GMAIL_USER','')
CAP = int(os.getenv('DAILY_LIMIT','5'))
if not 1 <= CAP <= 20: raise ValueError('Daily limit must be 1 to 20')
SMTP, IMAP = 'smtp.gmail.com', 'imap.gmail.com'
os.environ.update(FDB_SMTP_USER=ACCOUNT, FDB_SMTP_HOST=SMTP, FDB_SMTP_PORT='465',
                  FDB_IMAP_HOST=IMAP, FDB_IMAP_FOLDERS='INBOX')


def require(ok, msg):
    if not ok:
        raise SystemExit(msg)


def validate(state):
    p = person.need_profile(state)
    require(p['email'] == ACCOUNT and p.get('reply_only') is True and p.get('email2')
            and not p.get('alias_domain'), 'Check reply-only sender, lookup address and alias settings.')


def check(key):
    context = ssl.create_default_context()
    with smtplib.SMTP_SSL(SMTP, 465, timeout=30, context=context, local_hostname='localhost') as mail:
        mail.login(ACCOUNT, key)
        require(mail.noop()[0] == 250, 'SMTP NOOP failed')
    print('SMTP 465 login OK')
    with imaplib.IMAP4_SSL(IMAP, 993, timeout=30, ssl_context=context) as mail:
        mail.login(ACCOUNT, key)
        require(mail.select('INBOX', readonly=True)[0] == 'OK', 'Cannot open INBOX')
    print('IMAP 993 read-only INBOX OK. No mail sent.')


def day():
    return datetime.now(ZoneInfo('Europe/London')).date().isoformat()


def deliver(state, approved, key, enabled):
    # Keep the upstream callback that updates request history, including bounces.
    # Limit the final SMTP handoff so queued follow-ups cannot bypass the cap.
    import mode as b
    original = outbound.smtp_send
    def guarded(profile, items, password, sent):
        for num, expected in enumerate(approved):
            if num:
                time.sleep(2)
            item = dict(expected, sender=ACCOUNT)
            require(item in items and enabled(), 'Queue changed. Review again.')
            addr = item['to']
            require(getaddresses([addr]) == [('', addr)] and addr.count('@') == 1
                    and not any(c.isspace() for c in addr), 'Unexpected recipient format.')
            if expected['label']=='ai-reply':
                import correspondence, local_ai
                require(correspondence.valid(state,expected,local_ai.results()) and enabled(),'Reply approval changed')
            today = day()
            counts = state.setdefault('gmail_attempts', {})
            require(counts.get(today, 0) < b.limit() and not state.get('gmail_uncertain'), 'Paused')
            counts[today] = counts.get(today, 0) + 1
            state['gmail_uncertain'] = {'ref': item['ref'], 'label': item['label']}
            storage.save(state)
            def record(message, bounced=False):
                state.pop('gmail_uncertain')
                r=state['requests'][message['ref']]
                r.pop('desk_approval',None)
                r.pop('desk_requeue',None)
                if message['label']=='ai-reply':
                    r.pop('reply_grant',None)
                    r['reply_veto']=True
                r.setdefault('desk_out',[]).append({k:message[k] for k in ('subject','body','to','label')} | dict(date=day(),recorded_at=b.now().isoformat(timespec='seconds'),bounced=bounced))
                b.note(state, message['ref']+(' bounced' if bounced else ' submitted to Gmail'))
                sent(message, bounced)
            original(profile, [item], password, record)
            require(not state.get('gmail_uncertain'), 'Delivery unconfirmed')
    with patch.object(outbound, 'smtp_send', guarded):
        return tracker.send_all(state, len(state["requests"]), key)


