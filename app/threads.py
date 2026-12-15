"""Local correspondence metadata. No Gmail writes or MCP access."""
import mode as b


def summary(request):
    messages = request.get('desk_in', [])
    current = messages[-1] if messages else {}
    return dict(
        count=len(messages),
        unread=sum(not item.get('read_local') for item in messages),
        last=current.get('recorded_at') or current.get('date', ''),
        sender=current.get('sender', ''),
        subject=current.get('subject', ''),
        kind=current.get('kind', ''),
        notes=len(request.get('desk_notes', [])),
    )


def revision(request, queue):
    return b.digest([request, queue])


def update(request, queue, action):
    if action.get('revision') != revision(request, queue):
        raise ValueError('This conversation changed. Refresh and review it again.')
    op = action['op']
    if op == 'note':
        text = action.get('text')
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= 1000:
            raise ValueError('Enter a note of 1–1000 characters.')
        request.setdefault('desk_notes', []).append(dict(
            date=b.now().isoformat(timespec='seconds'), text=text.strip()))
        return 'Local note saved'
    if op in ('read', 'unread'):
        messages = request.get('desk_in', [])
        if not messages:
            raise ValueError('No stored messages.')
        for item in messages:
            item['read_local'] = op == 'read'
        return 'Marked '+op+' in Unlisted'
    raise ValueError('Unknown conversation action')
