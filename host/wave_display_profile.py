"""Display-only CH1..CH8 profile. No capture, measurement or tolerance fields."""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import tempfile
import unicodedata

KIND = 'LA05.wave-display'
VERSION = 1
MAX_BYTES = 16384
MAX_NAME = 24
PUNCTUATION = ' _-.()/+'


def normalize_name(value):
    """NFC, Latin letters (including Turkish), ASCII digits and limited punctuation."""
    if type(value) is not str or len(value) > MAX_NAME * 4:
        raise ValueError('invalid channel name')
    value = unicodedata.normalize('NFC', value).strip(' ')
    if len(value) > MAX_NAME:
        raise ValueError('channel name too long')
    for ch in value:
        if ch in PUNCTUATION or '0' <= ch <= '9':
            continue
        if unicodedata.category(ch).startswith('L') and unicodedata.name(ch, '').startswith('LATIN '):
            continue
        raise ValueError('unsupported channel name character')
    if value and not any(c.isalnum() for c in value):
        raise ValueError('channel name needs a letter or digit')
    return value


@dataclass(frozen=True)
class DisplayProfile:
    names: tuple = ('',) * 8
    visible: tuple = (True,) * 8

    def __post_init__(self):
        if type(self.names) is not tuple or len(self.names) != 8:
            raise ValueError('expected eight channel names')
        if any(normalize_name(n) != n for n in self.names):
            raise ValueError('noncanonical channel name')
        if type(self.visible) is not tuple or len(self.visible) != 8 or any(type(v) is not bool for v in self.visible) or not any(self.visible):
            raise ValueError('expected eight booleans and at least one visible channel')

    def identity(self, bit):
        if type(bit) is not int or not 0 <= bit < 8:
            raise ValueError('physical channel index out of range')
        return f'CH{bit + 1}' + (f' ({self.names[bit]})' if self.names[bit] else '')

    def renamed(self, bit, name):
        self.identity(bit)
        names = list(self.names)
        names[bit] = normalize_name(name)
        return DisplayProfile(tuple(names), self.visible)

    def to_bytes(self):
        obj = {'kind': KIND, 'version': VERSION, 'channels': [
            {'ch': i + 1, 'name': self.names[i], 'visible': self.visible[i]}
            for i in range(8)]}
        return (json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError('duplicate JSON key')
        obj[key] = value
    return obj


def _invalid_constant(value):
    raise ValueError('invalid JSON constant: ' + value)


def parse_profile(data):
    if type(data) is not bytes or not 0 < len(data) <= MAX_BYTES:
        raise ValueError('profile size out of bounds')
    try:
        obj = json.loads(data.decode('utf-8'), object_pairs_hook=_unique_object,
                         parse_constant=_invalid_constant)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError('invalid profile encoding or structure') from exc
    if type(obj) is not dict or set(obj) != {'kind', 'version', 'channels'} or obj['kind'] != KIND or type(obj['version']) is not int or obj['version'] != VERSION:
        raise ValueError('unsupported display profile schema')
    rows = obj['channels']
    if type(rows) is not list or len(rows) != 8:
        raise ValueError('expected exactly eight channels')
    names, visible = [], []
    for i, row in enumerate(rows, 1):
        if type(row) is not dict or set(row) != {'ch', 'name', 'visible'} or type(row['ch']) is not int or row['ch'] != i:
            raise ValueError('invalid physical channel order or fields')
        names.append(row['name'])
        visible.append(row['visible'])
    return DisplayProfile(tuple(names), tuple(visible))


def load_profile(path):
    with open(path, 'rb') as source:
        return parse_profile(source.read(MAX_BYTES + 1))


def save_profile(path, profile):
    """Publish complete bytes exclusively; never replace an existing path.

    Requires a filesystem supporting same-directory hard links. Unsupported
    filesystems fail closed; no overwrite or non-atomic fallback is used.
    """
    if type(profile) is not DisplayProfile:
        raise ValueError('expected DisplayProfile')
    target = Path(path)
    data = profile.to_bytes()
    fd, temp = tempfile.mkstemp(prefix='.wave-display-', suffix='.tmp', dir=target.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temp, target)  # atomic exclusive publication, even with concurrent writers
    finally:
        os.unlink(temp)
