"""Only check the fixed public releases URL on request or explicit opt-in."""
import json
import re
import httpx
import mode as b

VERSION='0.16.0'
SOURCE='https://api.github.com/repos/erbmur/unlisted-app/releases/latest'


def version(value):
    if not isinstance(value,str) or not re.fullmatch(r'\d{1,6}\.\d{1,6}\.\d{1,6}',value):
        raise ValueError('Unexpected release version')
    return tuple(map(int,value.split('.')))


def status():
    try:
        info=json.loads((b.CONTROL/'release.json').read_text())
    except (OSError,ValueError):
        info={}
    latest=info.get('latest')
    return dict(current=VERSION,latest=latest,checked=info.get('checked'),failed=info.get('failed'),
                available=bool(latest and version(latest)>version(VERSION)),
                automatic=(b.CONTROL/'release-watch').exists())


def check():
    info=dict(checked=b.now().isoformat(timespec='seconds'),failed=False)
    try:
        response=httpx.get(SOURCE,timeout=6,follow_redirects=False,trust_env=False)
        response.raise_for_status()
        tag=response.json()['tag_name'].removeprefix('v')
        version(tag)
        info['latest']=tag
    except (httpx.HTTPError,ValueError,KeyError,TypeError,AttributeError):
        info.update(failed=True,latest=status()['latest'])
    b.write(b.CONTROL/'release.json',info)
    return dict(message='GitHub check failed. Try again later.' if info['failed'] else 'Release information refreshed.')


def daily():
    if b.master() and (b.CONTROL/'release-watch').exists():
        if (status()['checked'] or '')[:10]!=b.now().date().isoformat():
            check()
