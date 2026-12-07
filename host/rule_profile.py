"""Reusable strict JSON profiles and observed recording comparisons."""
import hashlib
import json
import os
import tempfile
from pathlib import Path
from multi_rule import ruleset, scan
from pulse_search import fingerprint, ScanCancelled
from session_index import strict_json, SessionIndex

SCHEMA = 'LA-rule-profile/1'
MAX_BYTES = 16384


def profile(name, rules):
    if not isinstance(name, str) or not name.isprintable() or not 1 <= len(name.strip()) <= 80:
        raise ValueError('Profile name must be 1..80 printable characters')
    return name.strip(), ruleset(rules)


def encode(value):
    name, rules = profile(*value)
    data = dict(schema=SCHEMA, name=name, rules=[dict(name=n, levels=list(lv), minimum_ticks=m) for n,lv,m in rules])
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':'))+'\n').encode('utf-8')


def decode(raw):
    if not isinstance(raw, bytes) or not 1 <= len(raw) <= MAX_BYTES:
        raise ValueError('Invalid profile size')
    try:
        obj = strict_json(raw.decode('utf-8'))
        if type(obj) is not dict or set(obj) != {'schema','name','rules'} or obj['schema'] != SCHEMA or type(obj['rules']) is not list:
            raise ValueError('Invalid profile schema')
        rules = []
        for r in obj['rules']:
            if type(r) is not dict or set(r) != {'name','levels','minimum_ticks'} or type(r['levels']) is not list:
                raise ValueError('Invalid rule schema')
            rules.append((r['name'],r['levels'],r['minimum_ticks']))
        return profile(obj['name'], rules)
    except (UnicodeError, RecursionError, TypeError, KeyError) as exc:
        raise ValueError('Invalid profile') from exc


def load(path):
    with open(path,'rb') as f:
        return decode(f.read(MAX_BYTES+1))


def save(path, value):
    """Exclusive atomic publication; unsupported hard links fail closed."""
    data = encode(value)
    if len(data)>MAX_BYTES:raise ValueError('Profile too large')
    dest = Path(path).absolute()
    if os.path.lexists(dest):raise FileExistsError(dest)
    fd, tmp = tempfile.mkstemp(prefix='.la-profile-',suffix='.partial',dir=dest.parent)
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(data);f.flush();os.fsync(f.fileno())
        os.link(tmp,dest)
    finally:
        os.unlink(tmp)
    return hashlib.sha256(data).hexdigest()


def compare(left, right, value, cancelled=lambda:False, progress=lambda *a:None):
    """Two independent observed snapshots, never infer an unobserved healthy state."""
    value = profile(*value)
    if cancelled():raise ScanCancelled()
    a = scan(left,value[1],cancelled=cancelled,progress=lambda *p:progress('A',*p))
    b = scan(right,value[1],cancelled=cancelled,progress=lambda *p:progress('B',*p))
    # Recheck both after both scans, not merely at the end of each scan.
    if fingerprint(left,cancelled)!=a['source_sha256'] or fingerprint(right,cancelled)!=b['source_sha256']:
        raise ValueError('Recording changed during comparison')
    if a['source_sha256']==b['source_sha256']:
        raise ValueError('Choose two different recording contents')
    rows = []
    for x,y in zip(a['rules'],b['rules']):
        fx,fy=x['matching_fraction'],y['matching_fraction']
        rows.append(dict(name=x['name'],a_outcome=x['outcome'],b_outcome=y['outcome'],
                         a_counts=dict(x['counts']),b_counts=dict(y['counts']),
                         a_matching_ticks=x['matching_ticks'],b_matching_ticks=y['matching_ticks'],
                         a_fraction=fx,b_fraction=fy,delta_fraction=None if fx is None or fy is None else fy-fx))
    if cancelled():raise ScanCancelled()
    return dict(profile=value,profile_sha256=hashlib.sha256(encode(value)).hexdigest(),a=a,b=b,rules=rows)


def compare_files(left,right,value,cancelled=lambda:False,progress=lambda *a:None):
    # Indexing is synchronous in this worker; cancellation checked between indexes.
    if cancelled():raise ScanCancelled()
    a=SessionIndex(left)
    if cancelled():raise ScanCancelled()
    b=SessionIndex(right)
    return compare(a,b,value,cancelled,progress)
