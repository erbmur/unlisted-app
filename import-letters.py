"""Copy matching text, never modify the source stack."""
import email,email.policy,sys,re,json,os
from pathlib import Path
dest=Path('data/state.json')
s=json.loads(dest.read_text())
folder=Path(sys.argv[1])
count=0
for ref,r in s['requests'].items():
    if not re.fullmatch('req-[a-f0-9]{8}',ref) or not r.get('sent_at') or r.get('desk_out'):continue
    path=folder/(ref+'-request.eml')
    if not path.is_file() or path.is_symlink() or path.stat().st_size>250000:continue
    m=email.message_from_bytes(path.read_bytes(),policy=email.policy.default)
    if ref not in str(m['Subject']) or m.get_content_type()!='text/plain':continue
    if str(m['From']).casefold()!=s['profile']['email'].casefold():continue
    r['desk_out']=[dict(imported=True,to=str(m['To']),subject=str(m['Subject']),body=m.get_content())]
    count+=1
if count:
    tmp=dest.with_suffix('.import')
    tmp.write_text(json.dumps(s))
    tmp.chmod(0o600)
    os.chown(tmp,10001,10001)
    tmp.replace(dest)
print('Matched saved draft copies:',count)
