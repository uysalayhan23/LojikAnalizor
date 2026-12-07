"""Strict observed multi-step signal order; no sub-tick or causal inference."""
MAX_TICKS = 10_000_000
MAX_ROWS = 1000
MAX_STEPS = 16


def verify(pages, steps, independent=False, limit=MAX_ROWS,
           cancelled=lambda: False, progress=lambda *args: None):
    """Steps are (channel 1..8, rising bool, min ticks, max ticks).

    First step uses 0,0 and its edge must be unique among steps.
    Later repeated edges are allowed. Simultaneous relevant edges are ambiguous.
    pages yields lists of half-open verified (start,end,state) intervals.
    """
    steps = tuple(tuple(s) for s in steps)
    if not 2 <= len(steps) <= MAX_STEPS or type(limit) is not int or not 1 <= limit <= MAX_ROWS:
        raise ValueError('Invalid step count or result limit')
    for i, (ch, rise, lo, hi) in enumerate(steps):
        if type(ch) is not int or not 1 <= ch <= 8 or type(rise) is not bool or type(lo) is not int or type(hi) is not int:
            raise ValueError('Invalid step fields')
        if (i == 0 and (lo, hi) != (0, 0)) or (i and not 1 <= lo <= hi <= MAX_TICKS):
            raise ValueError('Invalid timing bounds (strictly positive after first step)')
    keys = tuple(s[:2] for s in steps)
    if keys[0] in keys[1:]:
        raise ValueError('Start edge must be unique')
    relevant = set(keys)
    horizon = sum(s[3] for s in steps)
    counts = dict(passed=0, missing=0, censored=0, wrong_order=0, too_early=0, ambiguous=0, overlap=0)
    rows = []
    active = []
    prev = blocked = None

    def emit(status, evidence=None):
        counts[status] += 1
        if len(rows) < limit:
            rows.append(dict(status=status, observed=tuple(active), evidence=evidence,
                             next_step=len(active) if len(active) < len(steps) else None))
        active.clear()

    def finish():
        nonlocal prev, blocked
        if active:
            deadline = active[-1][1] + steps[len(active)][3]
            emit('missing' if prev[0]-1 >= deadline else 'censored')
        prev = blocked = None

    for page, intervals in enumerate(pages):
        if cancelled():
            raise InterruptedError('Sequence scan cancelled')
        if independent:
            finish()
        for a, b, state in intervals:
            if cancelled():
                raise InterruptedError('Sequence scan cancelled')
            if a >= b or (prev is not None and a != prev[0]):
                raise ValueError('Gap or invalid interval')
            if prev is not None:
                if active and a > active[-1][1]+steps[len(active)][3]:
                    emit('missing')
                if blocked is not None and a > blocked:
                    blocked = None
                changed = prev[1] ^ state
                edges = tuple((ch, bool(state & (1 << (ch-1)))) for ch in range(1,9)
                              if changed & (1 << (ch-1)))
                hits = tuple(edge for edge in edges if edge in relevant)
                evidence = (page, a, hits)
                if keys[0] in hits:
                    if active or blocked is not None:
                        if active:
                            emit('overlap', evidence)
                        active.append((page,a,*keys[0]))
                        emit('overlap', evidence)
                        blocked = a+horizon
                    else:
                        active.append((page,a,*keys[0]))
                        if len(hits)>1:
                            emit('ambiguous', evidence)
                elif active and hits:
                    n = len(active)
                    key = keys[n]
                    candidates = set(hits) & set(keys[n:])
                    if len(hits)>1 and candidates:
                        emit('ambiguous', evidence)
                    elif key in hits:
                        if a-active[-1][1] < steps[n][2]:
                            emit('too_early', evidence)
                        else:
                            active.append((page,a,*key))
                            if len(active)==len(steps):
                                emit('passed')
                    elif candidates:
                        emit('wrong_order', evidence)
            prev = (b,state)
        progress(page+1,sum(counts.values()))
    finish()
    if cancelled():
        raise InterruptedError('Sequence scan cancelled')
    return dict(steps=steps,counts=counts,rows=rows,truncated=sum(counts.values())>len(rows))


def scan(index, steps, limit=MAX_ROWS, cancelled=lambda: False, progress=lambda *args: None):
    """Production adapter over SessionIndex; no LA02 joins or LOST extension."""
    from pulse_search import fingerprint, ScanCancelled
    from event_core import PERIOD_US
    sha = fingerprint(index,cancelled)
    try:
        result = verify((index.page(p) for p in range(len(index.offsets))), steps,
                        index.version=='LA02',limit,cancelled,
                        lambda p,n:progress(p,len(index.offsets),n))
    except InterruptedError as exc:
        raise ScanCancelled() from exc
    if fingerprint(index,cancelled)!=sha:
        raise ValueError('Recording changed during sequence scan')
    if cancelled():
        raise ScanCancelled()
    return dict(result,source_sha256=sha,version=index.version,terminal=index.terminal,
                observed_terminal=index.observed_terminal,prefix_error=bool(index.error),period_us=PERIOD_US)
