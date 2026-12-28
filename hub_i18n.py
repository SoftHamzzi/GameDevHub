"""Interface messages. The page puts them into the reader's language; the command line does it here."""
from functools import lru_cache
import json
import locale
import os
from pathlib import Path
import re

LOCALES = ('ko', 'en', 'ja', 'zh')
TABLES = Path(__file__).resolve().parent / 'static/locales'


def msg(message_id, **params):
    return {'id': message_id, 'params': params}


@lru_cache
def table(language):
    return json.loads((TABLES / f'{language}.json').read_text(encoding='utf-8'))


def supported(names):
    codes = (re.split('[-_.]', name or '')[0].lower() for name in names)
    return next((code for code in codes if code in LOCALES), 'en')


@lru_cache
def system_language():
    names = [os.environ.get(key) for key in ('LANGUAGE', 'LC_ALL', 'LC_MESSAGES', 'LANG')]
    if os.name == 'nt':
        import ctypes
        names.append(locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage()))
    return supported(names)


def say(value, language=None):
    """A message in this computer's language. Text from outside is shown as it came."""
    if isinstance(value, str):
        return value
    language = language or system_language()
    if 'id' not in value:  # A plugin brings its own words, in every language.
        return value[language]
    return re.sub(r'\{(\w+)\}', lambda found: say(param, language) if isinstance(param := value['params'][found[1]], dict) else str(param), table(language)[value['id']])


class Told(Exception):
    """A problem with a message for the person: `message` for the page, str() for the command line."""

    def __init__(self, message):
        super().__init__(message)
        self.message = message

    def __str__(self):
        return say(self.message)
