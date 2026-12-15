"""Campaign metrics use UTC calendar dates from the tracker. No writes."""
import re
from datetime import date, timedelta
from statistics import mean, median
from math import ceil

EXCLUDE = {'bounced','delayed','unconfirmed','unreadable','unknown'}


def dates(row):
    sent = row.get('sent')
    replies = []
    if sent:
        for line in row['history']:
            match = re.fullmatch(r'(\d{4}-\d\d-\d\d)  Reply: ([a-z_]+)\.',line)
            if match and match[2] not in EXCLUDE and match[1]>=sent:
                try:
                    date.fromisoformat(match[1])
                except ValueError:
                    continue
                replies.append(match.groups())
    first = min((day for day,_ in replies),default=None)
    reported = next((d for d,k in replies if k=='done'),None) if row['state']=='done' else None
    row.update(first=first,reported=reported,
               days=(date.fromisoformat(first)-date.fromisoformat(sent)).days if first else None)


def summary(rows, remaining, cap, start, today):
    for row in rows:
        dates(row)
    active = [r for r in rows if r['sent']]
    brokers = {r['key'] for r in active}
    times = [r['days'] for r in active if r['days'] is not None]
    runs = ceil(remaining/cap)
    return dict(contacted=len(brokers),responded=len({r['key'] for r in active if r['first']}),
                deleted=len({r['key'] for r in active if r['state']=='done'}),
                missing=len({r['key'] for r in active if r['state']=='no_record'}),
                average=round(mean(times),1) if times else None,
                median=median(times) if times else None,samples=len(times),
                today=today.isoformat(), remaining=remaining, runs=runs,
                finish=(start+timedelta(days=runs-1)).isoformat() if runs else None)


def campaign(s,rows):
    import mode as b
    now=b.now()
    today=now.date()
    place=(s.get('profile') or {}).get('place')
    skip=set(s.get('skip',[]))
    covered={r['key'] for r in rows if r['sent']}
    covered.update(s['brokers'][k].get('same_as') for k in list(covered) if k in s['brokers'])
    held={r['key'] for r in rows if not r['sent'] and r['review']}
    excluded=covered|skip|held
    remaining=sum(1 for k,v in s['brokers'].items()
        if place and k not in excluded and not k.startswith('app-')
        and not (v.get('same_as') or v.get('unseen'))
        and place in v.get('only',[place]) and b.tracker.business_ok(s,v,'')
        and re.fullmatch(r'[a-zA-Z0-9_.+%-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',v.get('email') or ''))
    used=any(s.get(k)==today.isoformat() for k in ('option_b_dispatch','option_b_prepared'))
    start=today+timedelta(days=int(used or now.hour*60+now.minute>=b.start() or b.remaining(s)<b.limit()))
    return summary(rows,remaining,b.limit(),start,today)
