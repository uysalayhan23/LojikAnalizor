"""One-pass independent observed level-rule diagnosis, never safety qualification."""
from level_rule import validate, MAX_ROWS
from pulse_search import fingerprint, ScanCancelled
from event_core import PERIOD_US

MAX_RULES = 16


def ruleset(rules, limit=MAX_ROWS):
    rules = tuple(rules)
    if not 1 <= len(rules) <= MAX_RULES:
        raise ValueError('Choose 1..16 rules')
    result, names = [], set()
    for name, levels, minimum in rules:
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 40 or not name.isprintable():
            raise ValueError('Rule name must be 1..40 printable characters')
        name = name.strip()
        if name.casefold() in names:
            raise ValueError('Duplicate rule name')
        names.add(name.casefold())
        result.append((name, validate(levels, minimum, limit), minimum))
    return tuple(result)


def verify(pages, rules, independent=False, limit=MAX_ROWS,
           cancelled=lambda: False, progress=lambda *a: None):
    """Counts per rule, union and overlap of raw matching levels (not dwell-qualified)."""
    rules = ruleset(rules, limit)
    if type(independent) is not bool:
        raise ValueError('Invalid block policy')
    entries = [dict(name=name, levels=levels, minimum_ticks=minimum,
                    counts=dict(qualified=0, short=0, censored=0), rows=[],
                    matching_ticks=0, longest_ticks=0) for name, levels, minimum in rules]
    masks = [(sum(1 << i for i,v in enumerate(levels) if v is not None),
              sum(1 << i for i,v in enumerate(levels) if v == 1)) for _,levels,_ in rules]
    # Precompute membership for all eight-bit observed states.
    matches = [tuple(i for i,(mask,target) in enumerate(masks) if state & mask == target)
               for state in range(256)]
    active = {}
    observed = union = overlap = blocks = intervals_seen = 0
    prev = first = last = None

    def finish(i, exit_location=None):
        row = active.pop(i)
        e = entries[i]
        row['exit'] = exit_location
        row['right_censored'] = exit_location is None
        duration = row['ticks']
        e['longest_ticks'] = max(e['longest_ticks'], duration)
        status = ('qualified' if duration >= e['minimum_ticks'] else 'censored'
                  if row['left_censored'] or row['right_censored'] else 'short')
        e['counts'][status] += 1
        if len(e['rows']) < limit:
            e['rows'].append(dict(row, status=status))

    for page, intervals in enumerate(pages):
        if cancelled():raise ScanCancelled()
        if independent:
            for i in tuple(active):finish(i)
            prev = None
        for a,b,state in intervals:
            if cancelled():raise ScanCancelled()
            if not (type(a) is type(b) is type(state) is int and 0 <= a < b and 0 <= state <= 255):
                raise ValueError('Invalid observed interval')
            if prev is not None and prev != a:raise ValueError('Gap or overlap in observed intervals')
            if prev is None:blocks += 1
            if first is None:first = (page,a)
            last = (page,b-1)
            length = b-a; observed += length; intervals_seen += 1
            current = matches[state]
            if current:union += length
            if len(current)>1:overlap += length
            for i in tuple(active):
                if i not in current:finish(i,(page,a))
            for i in current:
                e = entries[i]; e['matching_ticks'] += length
                if i not in active:
                    active[i] = dict(first=(page,a), last=None, proof=None, ticks=0, left_censored=prev is None)
                row = active[i]
                if row['proof'] is None and row['ticks']+length >= e['minimum_ticks']:
                    row['proof'] = (page,a+e['minimum_ticks']-row['ticks']-1)
                row['ticks'] += length; row['last'] = (page,b-1)
            prev = b
        progress(page+1,sum(sum(e['counts'].values()) for e in entries))
    for i in tuple(active):finish(i)
    if cancelled():raise ScanCancelled()
    for e in entries:
        c = e['counts']
        e['observed_ticks'] = observed
        e['matching_fraction'] = e['matching_ticks']/observed if observed else None
        e['truncated'] = sum(c.values())>len(e['rows'])
        e['outcome'] = ('observed_threshold' if c['qualified'] else 'no_observation' if not observed
                        else 'uncertain' if c['censored'] else 'below_threshold' if c['short'] else 'not_observed')
    return dict(rules=entries,limit=limit,observed_ticks=observed,union_ticks=union,
                overlap_ticks=overlap,unmatched_ticks=observed-union,blocks=blocks,
                intervals=intervals_seen,first=first,last=last)


def scan(index, rules, limit=MAX_ROWS, cancelled=lambda: False, progress=lambda *a: None):
    rules = ruleset(rules, limit)
    source = fingerprint(index,cancelled)
    r = verify((index.page(p) for p in range(len(index.offsets))),rules,index.version=='LA02',limit,
               cancelled,lambda p,n:progress(p,len(index.offsets),n))
    if fingerprint(index,cancelled)!=source:raise ValueError('Recording changed during rule scan')
    if cancelled():raise ScanCancelled()
    return dict(r,source_sha256=source,source_bytes=index.signature[2],version=index.version,
                period_us=PERIOD_US,terminal=index.terminal,observed_terminal=index.observed_terminal,
                prefix_error=bool(index.error),discontinuous=index.version=='LA02',pages=len(index.offsets))


def locate(index, result, rule, row, key, cancelled=lambda: False):
    """Return a verified observed location for a retained snapshot row, not a guessed edge."""
    if type(rule) is not int or not 0 <= rule < len(result['rules']):raise ValueError('Invalid rule')
    e = result['rules'][rule]
    if type(row) is not int or not 0 <= row < len(e['rows']) or key not in ('first','proof','last','exit'):
        raise ValueError('Invalid location')
    location = e['rows'][row][key]
    if location is None:raise ValueError('Location not observed')
    if fingerprint(index,cancelled)!=result['source_sha256']:raise ValueError('Recording differs from snapshot')
    page,tick = location
    state = next((s for a,b,s in index.page(page) if a<=tick<b),None)
    if state is None or all(v is None or (state>>i)&1==v for i,v in enumerate(e['levels']))==(key=='exit'):
        raise ValueError('Observed location unavailable')
    if cancelled():raise ScanCancelled()
    return page,tick,next(i+1 for i,v in enumerate(e['levels']) if v is not None)
