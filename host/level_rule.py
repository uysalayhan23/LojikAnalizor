"""Observed digital level combinations and minimum dwell, not a safety controller."""
from event_core import PERIOD_US
from pulse_search import fingerprint, ScanCancelled

MAX_TICKS = 10_000_000
MAX_ROWS = 1000


def validate(levels, minimum, limit=MAX_ROWS):
    levels = tuple(levels)
    if len(levels) != 8 or all(v is None for v in levels) or any(
            v is not None and (type(v) is not int or v not in (0, 1)) for v in levels):
        raise ValueError('Choose at least one CH1..8 level (0/1 or ignore)')
    if type(minimum) is not int or not 1 <= minimum <= MAX_TICKS:
        raise ValueError('Minimum dwell must be 1..10000000 ticks')
    if type(limit) is not int or not 1 <= limit <= MAX_ROWS:
        raise ValueError('Invalid result limit')
    return levels


def verify(pages, levels, minimum=1, independent=False, limit=MAX_ROWS,
           cancelled=lambda: False, progress=lambda *args: None):
    """Find maximal observed runs satisfying every specified channel level.

    Half-open integer intervals represent observed nominal samples. A run that
    reaches minimum is qualified even when its actual start or end is unknown.
    A shorter run is short only with both boundary transitions observed.
    Independent blocks are never joined, including identical boundary levels.
    """
    levels = validate(levels, minimum, limit)
    if type(independent) is not bool:
        raise ValueError('Invalid block policy')
    mask = sum(1 << i for i, v in enumerate(levels) if v is not None)
    target = sum(1 << i for i, v in enumerate(levels) if v == 1)
    rows = []
    counts = dict(qualified=0, short=0, censored=0)
    observed = matching = longest = 0
    previous_end = run = None

    def finish(exit_location=None):
        nonlocal run, longest
        if run is None:
            return
        run['exit'] = exit_location
        run['right_censored'] = exit_location is None
        duration = run['ticks']
        longest = max(longest, duration)
        status = ('qualified' if duration >= minimum else 'censored'
                  if run['left_censored'] or run['right_censored'] else 'short')
        counts[status] += 1
        if len(rows) < limit:
            rows.append(dict(run, status=status))
        run = None

    for page, intervals in enumerate(pages):
        if cancelled():
            raise ScanCancelled()
        if independent:
            finish()
            previous_end = None
        for a, b, state in intervals:
            if cancelled():
                raise ScanCancelled()
            if not (type(a) is type(b) is type(state) is int and 0 <= a < b and 0 <= state <= 255):
                raise ValueError('Invalid observed interval')
            if previous_end is not None and a != previous_end:
                raise ValueError('Gap or overlap in observed intervals')
            observed += b-a
            if state & mask == target:
                matching += b-a
                if run is None:
                    run = dict(first=(page,a), last=None, proof=None, ticks=0,
                               left_censored=previous_end is None)
                if run['proof'] is None and run['ticks']+b-a >= minimum:
                    # The Nth actually observed matching sample, not a guessed edge.
                    run['proof'] = (page, a+minimum-run['ticks']-1)
                run['ticks'] += b-a
                run['last'] = (page,b-1)
            else:
                finish((page,a))
            previous_end = b
        progress(page+1,sum(counts.values()))
    finish()
    if cancelled():
        raise ScanCancelled()
    return dict(levels=levels,minimum_ticks=minimum,limit=limit,counts=counts,rows=rows,
                observed_ticks=observed,matching_ticks=matching,longest_ticks=longest,
                matching_fraction=matching/observed if observed else None,
                truncated=sum(counts.values())>len(rows))


def scan(index, levels, minimum=1, limit=MAX_ROWS, cancelled=lambda: False,
         progress=lambda *args: None):
    levels = validate(levels, minimum, limit)
    source = fingerprint(index,cancelled)
    result = verify((index.page(p) for p in range(len(index.offsets))), levels,
                    minimum,index.version=='LA02',limit,cancelled,
                    lambda done,count:progress(done,len(index.offsets),count))
    if fingerprint(index,cancelled) != source:
        raise ValueError('Recording changed during level rule scan')
    if cancelled():
        raise ScanCancelled()
    return dict(result,source_sha256=source,version=index.version,period_us=PERIOD_US,
                terminal=index.terminal,observed_terminal=index.observed_terminal,
                prefix_error=bool(index.error),discontinuous=index.version=='LA02')
