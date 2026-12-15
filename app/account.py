"""Single local admin. Store a salted verifier on the persistent private mount."""
import fcntl
import getpass
import hashlib
import json
import os
import secrets
import tempfile
from contextlib import contextmanager
from pathlib import Path

@contextmanager
def exclusive(folder):
    with (folder/'admin.lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield

def derive(password, salt):
    return hashlib.scrypt(password.encode('utf-8'),salt=salt,n=32768,r=8,p=3,
                          maxmem=64*1024*1024,dklen=32).hex()

def save(folder, password):
    salt=secrets.token_bytes(16)
    record={'version':1,'salt':salt.hex(),'hash':derive(password,salt)}
    with tempfile.NamedTemporaryFile('w',dir=folder,delete=False) as temp:
        json.dump(record,temp)
        temp.flush()
        os.fsync(temp.fileno())
    os.replace(temp.name,folder/'admin.json')
    (folder/'admin.initialized').touch(mode=0o600)

def initialize(folder):
    with exclusive(folder):
        if not (folder/'admin.json').exists():
            if (folder/'admin.initialized').exists():
                raise RuntimeError('Missing admin verifier. Use local recovery.')
            save(folder,os.environ['DASH_PASSWORD'])

def revision(folder):
    return json.loads((folder/'admin.json').read_text())['salt']

def verify(folder, password, expected=None):
    if not isinstance(password,str) or len(password)>1024:
        return None
    r=json.loads((folder/'admin.json').read_text())
    if r['version']!=1 or (expected is not None and expected!=r['salt']):
        return None
    actual=derive(password,bytes.fromhex(r['salt']))
    return r['salt'] if secrets.compare_digest(actual,r['hash']) else None

def validate(new, confirmation):
    if not isinstance(new,str) or not 15<=len(new)<=256 or not new.strip():
        raise ValueError('Use 15 to 256 characters for your new password.')
    if new!=confirmation:
        raise ValueError('The new passwords do not match.')

def change(folder, expected, current, new, confirmation):
    validate(new,confirmation)
    with exclusive(folder):
        if not verify(folder,current,expected):
            return False
        if current==new:
            raise ValueError('Choose a different password.')
        save(folder,new)
        return True

if __name__=='__main__':
    import sys
    if sys.argv[1:]!=['reset'] or not sys.stdin.isatty():
        raise SystemExit('Use docker compose exec web python account.py reset in a terminal.')
    folder=Path(os.environ.get('DESK_PRIVATE','/private'))
    new=getpass.getpass('New dashboard password (15–256 characters): ')
    try:
        validate(new,getpass.getpass('Repeat new password: '))
    except ValueError as exc:
        raise SystemExit(str(exc))
    with exclusive(folder):
        save(folder,new)
    print('Dashboard password reset. Sign in again on all devices.')
