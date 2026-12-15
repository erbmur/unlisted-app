"""Activate monitoring for a fresh installation only."""
import json
from pathlib import Path
import mode as b
from fuck_data_brokers import storage

def activate(private):
    with storage.one_at_a_time():
        s=storage.load()
        if any((b.CONTROL/name).exists() for name in ('cutover','enabled','run','heartbeat')):
            raise SystemExit('Already activated or pending work exists.')
        if any(s.get(k) for k in ('requests','mail','gmail_attempts','gmail_uncertain','read')):
            raise SystemExit('Existing campaign detected. Use the migration guide.')
        profile=s.get('profile') or {}
        if not profile.get('reply_only') or not profile.get('email2') or not profile.get('email','').endswith('@gmail.com') or profile.get('alias_domain'):
            raise SystemExit('Save your dedicated Gmail profile first.')
        if not s.get('brokers'):
            raise SystemExit('Refresh the directory first.')
        checked=b.CONTROL/'checked.json'
        if not (checked.is_file() and json.loads(checked.read_text()).get('email')==profile['email']
                and (private/'gmail-key').is_file() and len((private/'gmail-key').read_text().strip())==16):
            raise SystemExit('Verify Gmail in Settings first.')
        (b.CONTROL/'cutover').touch(mode=0o600,exist_ok=False)
        print('Monitoring ready. Sending remains off.')

if __name__=='__main__':
    activate(Path('/private'))
