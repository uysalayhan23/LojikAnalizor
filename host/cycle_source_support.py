"""Read-only duration-envelope inspector for saved R42 models.
This is not verification of original recordings or of machine health.
"""
import hashlib
import json

MAX_BYTES = 4 * 1024 * 1024
MAX_TICK = (1 << 64) - 1
SCHEMA = 'LA-multi-cycle-reference/1'


def integer(v, lo, hi=MAX_TICK):
    return type(v) is int and lo <= v <= hi


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_pairs(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, 'Duplicate JSON key')
        out[key] = value
    return out


def invalid_constant(value):
    raise ValueError('Nonfinite JSON number')


def inspect_bytes(raw):
    """Validate the fields used by this inspector; no source authentication."""
    require(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES, 'Invalid model size')
    try:
        model = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_pairs,
                           parse_constant=invalid_constant)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError('Invalid model JSON') from exc
    require(type(model) is dict and model.get('schema') == SCHEMA, 'Choose an R42 multi-record model')
    name = model.get('name')
    mask, anchor = model.get('mask'), model.get('anchor')
    minimum, source_minimum = model.get('min_samples'), model.get('min_sources')
    records = model.get('records')
    require(type(name) is str and name.isprintable() and 1 <= len(name.strip()) <= 80, 'Invalid name')
    require(integer(mask, 1, 255) and integer(anchor, 0, 255) and anchor & mask == anchor, 'Invalid mask or anchor')
    require(integer(minimum, 1, 1000) and type(records) is list and 2 <= len(records) <= 16 and integer(source_minimum, 1, len(records)), 'Invalid thresholds or source count')
    variants, seen = {}, set()
    for record in records:
        require(type(record) is dict and record.get('schema') == 'LA-cycle-reference/1', 'Invalid source model')
        require(record.get('name') == name.strip() and type(record.get('mask')) is int and record['mask'] == mask and type(record.get('anchor')) is int and record['anchor'] == anchor and type(record.get('min_samples')) is int and record['min_samples'] == minimum and type(record.get('period_us')) is int and record['period_us'] == 100, 'Inconsistent source settings')
        sha = record.get('source_sha256')
        require(type(sha) is str and len(sha) == 64 and all(c in '0123456789abcdef' for c in sha) and sha not in seen, 'Invalid or duplicate source SHA256')
        seen.add(sha)
        entries = record.get('variants')
        require(type(entries) is list and 1 <= len(entries) <= 256, 'Invalid source variant count')
        local = set()
        for e in entries:
            require(type(e) is dict, 'Invalid variant')
            seq = e.get('sequence')
            require(type(seq) is list and 2 <= len(seq) <= 64 and all(integer(s, 0, 255) and s & mask == s for s in seq) and seq[0] == anchor and anchor not in seq[1:] and all(a != b for a, b in zip(seq, seq[1:])), 'Invalid sequence')
            key = tuple(seq)
            require(key not in local, 'Duplicate variant in source')
            local.add(key)
            n, lo, hi, total = (e.get(k) for k in ('n', 'min', 'max', 'sum'))
            require(integer(n, 1) and integer(lo, len(seq)) and integer(hi, lo) and integer(total, lo*n, min(MAX_TICK, hi*n)) and (lo == hi if n == 1 else lo*(n-1)+hi <= total <= hi*(n-1)+lo), 'Invalid source distribution')
            variants.setdefault(key, []).append(dict(sha=sha, n=n, lo=lo, hi=hi, total=total))
            require(len(variants) <= 256, 'Combined variant limit exceeded')
    return dict(name=name.strip(), sha256=hashlib.sha256(raw).hexdigest(), mask=mask, anchor=anchor,
                min_samples=minimum, min_sources=source_minimum, record_count=len(records),
                variants=[dict(sequence=seq, **profile(rows, minimum, source_minimum)) for seq, rows in sorted(variants.items())])


def profile(rows, min_samples, min_sources):
    """Partition integer-tick envelopes without expanding the tick axis."""
    rows = sorted(rows, key=lambda r: r['sha'])
    lo, hi = min(r['lo'] for r in rows), max(r['hi'] for r in rows)
    n, total = sum(r['n'] for r in rows), sum(r['total'] for r in rows)
    cuts = sorted({p for r in rows for p in (r['lo'], r['hi']+1)})
    bands = []
    for a, stop in zip(cuts, cuts[1:]):
        sources = tuple(r['sha'] for r in rows if r['lo'] <= a <= r['hi'])
        status = 'gap' if not sources else 'weak' if len(sources) < min_sources else 'supported'
        bands.append(dict(lo=a, hi=stop-1, sources=sources, status=status))
    return dict(n=n, total=total, lo=lo, hi=hi, sources=rows, sufficient=n >= min_samples and len(rows) >= min_sources,
                bands=bands, supported_ticks=sum(b['hi']-b['lo']+1 for b in bands if b['status']=='supported'))


def classify(variant, tick):
    require(integer(tick, 1), 'Invalid duration ticks')
    if tick < variant['lo']:
        status, sources = 'below', ()
    elif tick > variant['hi']:
        status, sources = 'above', ()
    else:
        b = next(b for b in variant['bands'] if b['lo'] <= tick <= b['hi'])
        status, sources = b['status'], b['sources']
    return dict(status=status, sources=sources, sufficient=variant['sufficient'])


def load(path):
    with open(path, 'rb') as f:
        return inspect_bytes(f.read(MAX_BYTES + 1))
