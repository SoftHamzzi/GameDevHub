"""What the asset hub is waiting to hear about, as picture cards for the first page (stdlib only)."""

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


def waiting(url, fetch):
    """The hub's own list, newest first. An older hub has the same list under its first name."""
    for path in ('/api/review-queue', '/api/review-inbox'):
        try:
            with fetch(url + path, timeout=10) as response:
                items = json.loads(response.read())['items']
            return [item for item in items if item.get('inbox_state') == 'waiting' and isinstance(item.get('asset_id'), str)]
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


def cards(root, url, items):
    """One card for each waiting review, and the files the cards may ask for: a path, or an address of the hub."""
    result, files = [], {}

    def served(source, stamp):
        name = sha256(f'{source}|{stamp}'.encode('utf-8', 'surrogatepass')).hexdigest()[:24]
        files[name] = source
        return name

    for item in items:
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
            pictures=pictures, sounds=len(sounds), waves=[] if pictures else [loudness(path, path.stat().st_mtime_ns) for path in sounds[:3]]))
    return result, files
