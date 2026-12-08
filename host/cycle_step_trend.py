"""R43-R1: bounded ordinal trends and cross-record step comparison."""
from collections import deque, Counter
from cycle_step_timing import classify, _scan, locate as step_locate
from dwell_reference import coverage
from pulse_search import fingerprint, ScanCancelled

MAX_TARGETS = 8
WINDOW = 5
PLOT = 100


def trend(cycles, evidence, sequence, ordinal, independent=False, cancelled=lambda: False):
    """All matched complete cycles; x is occurrence rank, never elapsed time."""
    model = evidence['model']
    refs = evidence['variants'].get(sequence)
    if refs is None or type(ordinal) is not int or not 1 <= ordinal <= len(sequence):
        raise ValueError('Invalid reference variant or step')
    n = total = xy = 0
    lo = hi = None
    first = []
    tail = deque(maxlen=PLOT)
    counts = Counter()
    first_deviation = first_selected = None
    streak = longest = 0
    previous = None
    for cycle, steps in enumerate(cycles, 1):
        if cancelled():
            raise ScanCancelled()
        if tuple(r['state'] for r in steps) != sequence:
            streak = 0
            previous = None
            continue
        n += 1
        for i, (run, ref) in enumerate(zip(steps, refs), 1):
            status, support = classify(run['ticks'], ref, model['min_samples'], model['min_sources'])
            row = dict(run, cycle=cycle, occurrence=n, ordinal=i, status=status,
                       delta=run['ticks']-ref['mean'], support=support)
            if status in ('short', 'long') and first_deviation is None:
                first_deviation = row
            if i != ordinal:
                continue
            if status in ('short', 'long') and first_selected is None:
                first_selected = row
            ticks = run['ticks']
            total += ticks
            xy += n*ticks
            lo = ticks if lo is None else min(lo, ticks)
            hi = ticks if hi is None else max(hi, ticks)
            counts[status] += 1
            if len(first) < PLOT:
                first.append(row)
            tail.append(row)
            start = steps[0]['first']
            adjacent = previous is not None and previous[1]+1 == start[1] and (not independent or previous[0] == start[0])
            streak = (streak+1 if adjacent else 1) if status == 'long' else 0
            longest = max(longest, streak)
            previous = steps[-1]['last']
    # Exact integer covariance and variance numerators for x=1..n.
    sx = n*(n+1)//2
    sxx = n*(n+1)*(2*n+1)//6
    denominator = n*sxx-sx*sx
    slope = (n*xy-sx*total)/denominator if denominator else None
    early = first[:WINDOW]
    late = list(tail)[-WINDOW:]
    # Disjoint windows only: do not claim a change from overlapping samples.
    change = (sum(r['ticks'] for r in late)-sum(r['ticks'] for r in early))/WINDOW if n >= 2*WINDOW else None
    return dict(n=n, min=lo, max=hi, mean=total/n if n else None, slope=slope,
                window_change=change, counts=dict(counts), longest_long=longest,
                first_deviation=first_deviation, first_selected=first_selected,
                points=first+[r for r in tail if r['occurrence'] > len(first)])


def compare(indexes, evidence, sequence, ordinal, cancelled=lambda: False):
    indexes = tuple(indexes)
    if not 2 <= len(indexes) <= MAX_TARGETS:
        raise ValueError('Choose 2–8 distinct target recordings')
    model = evidence['model']
    seen = {r['source_sha256'] for r in model['records']}
    reports = []
    for index in indexes:
        digest, result = _scan(index, model['mask'], model['anchor'],
            lambda cycles: trend(cycles, evidence, sequence, ordinal, index.version == 'LA02', cancelled), cancelled)
        if digest in seen:
            raise ValueError('Duplicate target or reference recording')
        seen.add(digest)
        reports.append(dict(result, source_sha256=digest, coverage=coverage(index), mask=model['mask']))
    for index, report in zip(indexes, reports):
        if fingerprint(index, cancelled) != report['source_sha256']:
            raise ValueError('Target changed during comparison')
    return dict(sequence=sequence, ordinal=ordinal, reference=evidence['variants'][sequence][ordinal-1],
                model_sha256=evidence['model_sha256'], reports=reports)


def locate(index, report, row, which='first', cancelled=lambda: False):
    """Reuse R43 observed-state and full recording identity checks."""
    status = row['status']
    if status not in ('short', 'long', 'within', 'gap', 'weak', 'insufficient'):
        raise ValueError('Invalid observed step')
    return step_locate(index, dict(report, rows={status:[row]}), status, 0, which, cancelled)
