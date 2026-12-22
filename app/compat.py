"""OpenAI-compatible Chat Completions. No automatic endpoint or model fallback."""
import ipaddress
import json
import re
import socket
from urllib.parse import urlsplit
import httpx
from routing import Unavailable


def endpoint(raw,networks):
    try:
        p=urlsplit(raw)
        if (not p.hostname or p.scheme not in ('http','https') or p.username is not None
                or not re.fullmatch(r'[A-Za-z0-9.\[\]:_-]{1,280}',p.netloc)
                or p.port==0 or '?' in raw or '#' in raw or any(ord(x)<33 for x in raw)
                or not re.fullmatch(r'(?:/[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*){1,10}',p.path)):
            raise ValueError()
    except ValueError:
        raise ValueError('Enter an API base URL including /api, /api/v1 or /v1, without credentials or query parameters.') from None
    if p.path.endswith(('/models','/chat/completions','/responses')):
        raise ValueError('Use the API base URL without /models or /chat/completions.')
    try:
        results=socket.getaddrinfo(p.hostname,p.port or (443 if p.scheme=='https' else 80),type=socket.SOCK_STREAM)
        ips=[ipaddress.ip_address(r[4][0]) for r in results]
    except (ValueError,OSError,UnicodeError):
        raise Unavailable('Cannot resolve the API host from this container.') from None
    def allowed(ip):
        if ip.version==6 and ip.ipv4_mapped:
            ip=ip.ipv4_mapped
        return (any(ip in net for net in networks) or
                (p.scheme=='https' and ip.is_global and not ip.is_multicast and not ip.is_reserved))
    if not ips or not all(map(allowed,ips)):
        raise ValueError('Use HTTPS for public endpoints. HTTP is limited to private LAN or loopback addresses.')
    # Pin one validated address. Keep the original authority for Host, TLS and certificate checks.
    return httpx.URL(raw).copy_with(host=min(ips,key=lambda ip:ip.version).compressed),p


def credential(value):
    if not isinstance(value,str) or not re.fullmatch(r'[!-~]{0,4096}',value):
        raise ValueError('Enter the API key alone without Bearer or whitespace.')
    return value


def request(target,path,token,payload=None):
    base,p=target
    headers={'Host':p.netloc,'Accept-Encoding':'identity','Accept':'application/json'}
    if token:
        headers['Authorization']='Bearer '+credential(token)
    try:
        with httpx.Client(trust_env=False,follow_redirects=False) as client, client.stream(
                'POST' if payload else 'GET',base.copy_with(path=p.path+'/'+path),
                headers=headers,extensions={'sni_hostname':p.hostname},json=payload,
                timeout=httpx.Timeout(180 if payload else 15,connect=6)) as res:
            if res.status_code in (401,403):
                raise RuntimeError('API access denied. Check the API key, model permissions and allowed endpoints.')
            if res.status_code==404:
                raise RuntimeError('API path or model not found. For Open WebUI try the /api base.')
            if res.status_code in (408,429) or res.status_code>=500:
                raise Unavailable('Provider unavailable or rate limited (HTTP '+str(res.status_code)+').')
            if res.is_redirect:
                raise RuntimeError('Redirect blocked. Enter the final API base URL.')
            res.raise_for_status()
            buf=bytearray()
            for chunk in res.iter_bytes():
                buf.extend(chunk)
                if len(buf)>4_000_000:
                    raise ValueError()
            obj=json.loads(buf)
            if not isinstance(obj,dict) or 'error' in obj:
                raise ValueError()
            return obj
    except Unavailable:
        raise
    except (httpx.TimeoutException,httpx.NetworkError) as exc:
        if 'certificate' in str(exc).lower():
            raise ValueError('API certificate validation failed.') from None
        raise Unavailable('Cannot reach the model provider.') from None
    except RuntimeError as exc:
        raise ValueError(str(exc)) from None
    except httpx.HTTPStatusError as exc:
        raise ValueError('Provider returned HTTP '+str(exc.response.status_code)+'. Check the model and Chat Completions support.') from None
    except (ValueError,httpx.HTTPError,OSError,UnicodeError):
        raise ValueError('API request failed. Check connectivity, TLS and the API base path.') from None


def model_id(name):
    if not isinstance(name,str) or not 1<=len(name)<=256 or not name.isprintable() or name.strip()!=name:
        raise ValueError('Enter an exact model ID.')
    return name


def models(target,token):
    data=request(target,'models',token).get('data')
    if not isinstance(data,list):
        raise ValueError('Expected an OpenAI model list. Check the API base URL.')
    names=set()
    for row in data:
        if isinstance(row,dict):
            try:
                names.add(model_id(row.get('id')))
            except ValueError:
                continue
    return sorted(names)


def chat(target,token,model,messages,schema):
    prompt=messages[0]['content']+'\nReturn ONLY a JSON object matching this schema. All values must be strings. '+json.dumps(schema)
    # Gateways may reject provider-specific sampling or structured-output parameters.
    response=request(target,'chat/completions',token,dict(model=model_id(model),stream=False,
        messages=[dict(role='system',content=prompt),messages[1]]))
    try:
        choice=response['choices'][0]
        msg=choice['message']
        if choice.get('finish_reason') not in (None,'stop') or msg.get('tool_calls') or msg.get('refusal'):
            raise ValueError()
        text=msg['content'].strip()
        fence=re.fullmatch(r'```(?:json)?\s*(.*?)\s*```',text,re.I|re.S)
        text=fence[1] if fence else text
        item=json.loads(text)
        if not isinstance(item,dict) or set(item)!=set(schema['required']) or not all(isinstance(v,str) for v in item.values()):
            raise ValueError()
        return dict(message=dict(content=text))
    except (AttributeError,IndexError,KeyError,TypeError,ValueError):
        raise ValueError('The model did not return the required JSON. Use a chat model without tools or extra output filters.') from None
