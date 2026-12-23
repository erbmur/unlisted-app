"""Named model connections, per-task destinations and content-free counters."""
import json
import re
import secrets
import mode as b

TASKS = {
    'inbox':'Inbox classification',
    'receipt':'Routine acknowledgements',
    'refusal':'Complex refusals',
    'legal':'Legal interpretation',
    'draft':'Drafting responses',
    'rewrite':'Rewriting emails',
}
HINTS = {
    'receipt':'Identify a receipt or progress update. Check carefully for any action still required.',
    'refusal':'Identify the reason for refusal and propose a proportionate next step.',
    'legal':'Explain the stated legal basis in plain language. Flag uncertainties. Do not invent obligations or give definitive legal advice.',
    'draft':'Suggest a brief courteous reply in the reply field where useful. Never assume the broker holds a record.',
}
DEFAULT=dict(primary='default',fallback='',local=False)


class Unavailable(ValueError):
    """A temporary transport or capacity failure that permits one configured fallback."""


def detect(text):
    words=' '.join(text.lower().split())
    if re.search(r'\b(retention|statutory|legal (basis|obligation|requirement)|required by law|legally required|article \d+|exemption)\b',words):
        return 'legal'
    if re.search(r'\b(refus\w*|cannot|unable|declin\w*|denied|rejected|outside|jurisdiction|not eligible)\b',words):
        return 'refusal'
    if re.search(r'\b(acknowledg\w*|recei(?:ved|pt)|logged|processing|in progress|out of (?:the )?office)\b',words):
        return 'receipt'
    return 'inbox'


def profiles(cfg):
    return {'default':cfg,**cfg.get('pool',{})}


def check(routes,cfg):
    choices=profiles(cfg)
    if not isinstance(routes,dict) or set(routes)!=set(TASKS):
        raise ValueError('Choose a model for each task.')
    for task,row in routes.items():
        if (not isinstance(row,dict) or set(row)!=set(DEFAULT) or type(row['local']) is not bool
                or not all(isinstance(row[k],str) for k in ('primary','fallback'))
                or row['primary'] not in choices or (row['fallback'] and row['fallback'] not in choices)):
            raise ValueError('Unknown model selection. Refresh Settings.')
        p=choices[row['primary']]
        for k in (row['primary'],row['fallback']):
            if k and row['local'] and choices[k].get('provider','ollama')!='ollama':
                raise ValueError(TASKS[task]+' requires native Ollama for both choices.')
        if row['fallback']:
            other=choices[row['fallback']]
            if (p['endpoint'],p['model'])==(other['endpoint'],other['model']):
                raise ValueError(TASKS[task]+' needs a different fallback or None.')


def save(cfg):
    if cfg.get('routes'):
        check(cfg['routes'],cfg)
    cfg['routingId']=secrets.token_hex(16)
    if cfg.get('mode') in ('assisted','automatic'):
        cfg['generation']=secrets.token_hex(16)
    b.write(b.CONTROL/'ai-provider.json',cfg)
    (b.CONTROL/'ollama.json').unlink(missing_ok=True)


def add(cfg,opts,name):
    if not cfg:
        raise ValueError('Enable a default model first.')
    pool=cfg.setdefault('pool',{})
    if not name or len(name)>60 or not name.isprintable() or len(pool)>=20:
        raise ValueError('Use a name of 1–60 characters. Save up to 20 additional models.')
    if name.casefold() in ['default']+[p['name'].casefold() for p in pool.values()]:
        raise ValueError('Choose a unique model name.')
    pool[secrets.token_hex(8)]=dict(opts,name=name)
    save(cfg)


def modify(d):
    import local_ai as ai
    with ai.guard():
        cfg=ai.private_config()
        if not cfg or d.get('destination')!=ai.public(cfg):
            raise ValueError('Settings changed. Refresh and try again.')
        if d['op']=='routeSave':
            check(d['routes'],cfg)
            key=d.get('finalVerifier','')
            if not isinstance(key,str) or (key and key not in profiles(cfg)):
                raise ValueError('Choose a saved verifier.')
            if key:
                cfg['finalVerifier']=key
            else:
                cfg.pop('finalVerifier',None)
            cfg['routes']=d['routes']
            msg='AI routing saved. Existing mail approvals are not expanded.'
        else:
            k=d['id']
            if k not in cfg.get('pool',{}):
                raise ValueError('Unknown model.')
            if k==cfg.get('finalVerifier') or any(k in (v['primary'],v['fallback']) for v in cfg.get('routes',{}).values()):
                raise ValueError('Replace this model in routing and save before removing it.')
            del cfg['pool'][k]
            msg='Saved connection removed.'
        save(cfg)
        return dict(message=msg)


def choose(cfg,task):
    if task not in TASKS:
        raise ValueError('Unknown AI task.')
    rules=cfg.get('routes',{})
    if rules:
        check(rules,cfg)
    route=rules.get(task,DEFAULT)
    return [k for k in (route['primary'],route['fallback']) if k]


def usage():
    try:
        return json.loads((b.CONTROL/'ai-usage.json').read_text())
    except (ValueError,OSError):
        return {}


def count(task,profile,backup,ok):
    import local_ai as ai
    try:
        with ai.guard():
            data=usage()
            name=profile.get('name','Default')
            model=profile['model']
            key=b.digest([task,name,model,profile['endpoint']])
            row=data.setdefault(key,dict(task=TASKS.get(task,'Final outcome verification'),name=name,model=model,success=0,failed=0,fallback=0))
            row['success' if ok else 'failed']+=1
            row['fallback']+=int(backup)
            row['last']=b.now().isoformat(timespec='seconds')
            b.write(b.CONTROL/'ai-usage.json',dict(sorted(data.items(),key=lambda x:x[1]['last'])[-200:]))
    except (OSError,ValueError):
        pass


def dispatch(c,task,invoke):
    import local_ai as ai
    for index,k in enumerate(choose(c,task)):
        cfg=ai.private_config()
        if ai.public(cfg)!=c:
            raise ValueError('AI settings changed. Refresh before retrying.')
        profile=profiles(cfg)[k]
        ok=False
        try:
            result=invoke(profile)
            ok=True
            return result,dict(task=task,model=profile['model'],provider=profile.get('provider','ollama'),
                               profile=profile.get('name','Default'),fallback=bool(index))
        except Unavailable:
            if index or len(choose(c,task))==1:
                raise
        finally:
            count(task,profile,bool(index),ok)
