"""What the asset hub is waiting to hear about, as cards for the first page (stdlib only)."""

from functools import lru_cache
from hashlib import sha256
import json
from urllib.error import HTTPError
from urllib.parse import quote
import wave

import trust

PICTURES = {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp'}
SOUNDS = {'.wav', '.mp3', '.ogg', '.flac', '.m4a'}
MODELS = {'model', 'effect', 'blend'}
ON_A_CARD = 4
BARS = 40


def listed(url, fetch):
    """The hub's own list, newest first: what waits, and what was answered but never delivered.
    An older hub has the same list under its first name."""
    for path in ('/api/review-queue', '/api/review-inbox'):
        try:
            with fetch(url + path, timeout=10) as response:
                items = json.loads(response.read())['items']
            return [item for item in items if isinstance(item.get('asset_id'), str)]
        except HTTPError as error:
            if error.code != 404:
                raise
    return []


def inside(root, name):
    """A file the hub named, when it is one of this project's."""
    return trust.there_now(root, name) if isinstance(name, str) and name else None


@lru_cache(maxsize=200)
def loudness(path, stamp):
    """How loud a sound is along its length, from 0 to 100. Empty for a format Python cannot read."""
    try:
        with wave.open(str(path)) as sound:
            frames, width = sound.getnframes(), sound.getsampwidth()
            peaks = []
            for bar in range(BARS):
                sound.setpos(frames * bar // BARS)
                data = sound.readframes(max(1, min(frames // BARS, 2048)))
                # The top byte of each sample is enough for a picture. Only 8-bit sounds are written without a sign.
                peaks.append(max((abs(byte - 128) if width == 1 else abs((byte ^ 128) - 128) for byte in data[width - 1::width]), default=0))
    except (wave.Error, EOFError, OSError):
        return ()
    loudest = max(peaks, default=0)
    return tuple(round(peak * 100 / loudest) for peak in peaks) if loudest else ()


def group_of(item):
    """What ties questions asked together, or None for a review that stands alone."""
    group = (item.get('question') or {}).get('group')
    return group['id'] if group else None


def waits(item):
    # A question the AI took back stays in the hub's list only while it holds something the person wrote.
    return item.get('inbox_state') in ('waiting', 'withdrawn')


def unsent(items):
    """The answers that were given and not delivered, or None. One held while its group is still being answered is not late."""
    open_groups = {group_of(item) for item in items if item.get('inbox_state') == 'waiting'} - {None}
    late = [item['asset_id'] for item in items if item.get('inbox_state') == 'reviewed'
            and (item.get('round_state') or {}).get('deliverable') and group_of(item) not in open_groups]
    return dict(count=len(late), id=late[0]) if late else None


def question_card(members):
    """One card for a question, or for those of one group that are still in the list."""
    def place(item):
        group = item['question'].get('group')
        return group['index'] if group else 0

    members = sorted(members, key=place)
    left = [item for item in members if item['inbox_state'] == 'waiting']
    first, group = members[0], members[0]['question'].get('group')
    card = dict(id=(left or members)[0]['asset_id'], kind='question', category=str(first['question'].get('category') or ''),
                title=str(group and group.get('title') or first.get('name') or first['asset_id']),
                draft=any(item.get('has_draft') for item in members), withdrawn=not left)
    if group:
        card['group'] = dict(count=group['count'], left=len(left))
    else:
        card['options'] = len((first.get('choice') or {}).get('options') or [])
    return card


def cards(root, url, items):
    """One card for each thing that waits, and the files the cards may ask for: a path, or an address of the hub.
    Questions asked together share a card, where the first of them stands in the list."""
    result, files, groups = [], {}, {}
    items = [item for item in items if waits(item)]
    for item in items:
        if group := group_of(item):
            groups.setdefault(group, []).append(item)

    def served(source, stamp):
        name = sha256(f'{source}|{stamp}'.encode('utf-8', 'surrogatepass')).hexdigest()[:24]
        files[name] = source
        return name

    for item in items:
        if item.get('question'):
            group = group_of(item)
            if not group:
                result.append(question_card([item]))
            elif members := groups.pop(group, None):
                result.append(question_card(members))
            continue
        names = [file.get('path') for file in item.get('request_files') or [] if isinstance(file, dict)]
        named = [path for name in dict.fromkeys(filter(None, (*names, item.get('preview_file')))) if (path := inside(root, name))]
        sounds = [path for path in named if path.suffix.lower() in SOUNDS]
        shown = [path for path in named if path.suffix.lower() in PICTURES]
        if names and len(shown) > 1:
            # The hub's own preview is only for a request that names no picture itself.
            shown = [path for path in shown if path != inside(root, item.get('preview_file')) or item.get('preview_file') in names]
        if not shown and not sounds and (path := inside(root, item.get('thumbnail'))) and path.suffix.lower() in PICTURES:
            shown = [path]
        pictures = [served(path, path.stat().st_mtime_ns) for path in shown[:ON_A_CARD]]
        if not pictures and item.get('preview_kind') in MODELS and (path := inside(root, item.get('preview_file'))):
            pictures = [served(f'{url}/api/thumb?path={quote(item["preview_file"])}', path.stat().st_mtime_ns)]
        choice = item.get('choice') if isinstance(item.get('choice'), dict) else {}
        result.append(dict(
            id=item['asset_id'], name=str(item.get('name') or item['asset_id']), question=str(choice.get('question') or ''),
            summary=str(item.get('request_summary') or ''), kind='sound' if sounds and not shown else str(item.get('preview_kind') or ''),
            pictures=pictures, sounds=len(sounds), waves=[] if pictures else [loudness(path, path.stat().st_mtime_ns) for path in sounds[:3]],
            draft=bool(item.get('has_draft'))))
    return result, files
