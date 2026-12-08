"""R43: complete-cycle step timing, separate from persisted R41/R42 schemas."""
from collections import Counter
from hashlib import sha256
from math import sqrt

MAX_STEPS = 64
MAX_VARIANTS = 256
LIMIT = 1000
STATUSES = ('short', 'long', 'within', 'gap', 'weak', 'insufficient', 'novel')


def complete_cycles(runs, anchor):
    """Consume actual maximal projected runs; exclude censored/oversize cycles."""
    steps = None
    for run in runs:
        if run['left']:
            steps = None
        entry = run['state'] == anchor and not run['left']
        if entry:
            if steps is not None and 2 <= len(steps) <= MAX_STEPS:
                yield tuple(steps)
            steps = []
        if steps is not None and len(steps) <= MAX_STEPS:
            steps.append(dict(run))
        if run['right']:
            steps = None


def add(stat, ticks):
    stat['n'] += 1
    stat['min'] = min(stat['min'], ticks)
    stat['max'] = max(stat['max'], ticks)
    stat['sum'] += ticks
    stat['sum_sq'] += ticks * ticks


def empty(ticks):
    return dict(n=0, min=ticks, max=ticks, sum=0, sum_sq=0)


def summarize(cycles):
    """Bounded sufficient statistics; no individual duration retention."""
    out = {}
    for steps in cycles:
        seq = tuple(r['state'] for r in steps)
        total = sum(r['ticks'] for r in steps)
        if seq not in out:
            if len(out) >= MAX_VARIANTS:
                raise ValueError('Step variant limit exceeded')
            out[seq] = dict(total=empty(total), steps=[empty(r['ticks']) for r in steps])
        row = out[seq]
        add(row['total'], total)
        for stat, run in zip(row['steps'], steps):
            add(stat, run['ticks'])
    return out


def distribution(stat):
    n, total = stat['n'], stat['sum']
    # Exact integer numerator avoids subtracting nearly equal floats.
    return dict(stat, mean=total/n, stddev=sqrt(n*stat['sum_sq']-total*total)/n)


def pool(by_source):
    """One independent step ordinal per variant, with per-source distributions."""
    out = {}
    for source, variants in sorted(by_source.items()):
        for seq, row in variants.items():
            if seq not in out and len(out) >= MAX_VARIANTS:
                raise ValueError('Combined step variant limit exceeded')
            dest = out.setdefault(seq, [dict(sources={}) for _ in seq])
            for step, stat in zip(dest, row['steps']):
                step['sources'][source] = distribution(stat)
    for steps in out.values():
        for step in steps:
            values = list(step['sources'].values())
            merged = dict(n=sum(s['n'] for s in values), min=min(s['min'] for s in values),
                          max=max(s['max'] for s in values), sum=sum(s['sum'] for s in values),
                          sum_sq=sum(s['sum_sq'] for s in values))
            step.update(distribution(merged))
    return out


def classify(ticks, stat, min_samples, min_sources):
    support = tuple(s for s, v in stat['sources'].items() if v['min'] <= ticks <= v['max'])
    adequate = stat['n'] >= min_samples and len(stat['sources']) >= min_sources
    status = ('insufficient' if not adequate else 'short' if ticks < stat['min'] else
              'long' if ticks > stat['max'] else 'gap' if not support else
              'weak' if len(support) < min_sources else 'within')
    return status, support


def compare(cycles, variants, min_samples, min_sources, limit=LIMIT):
    if type(limit) is not int or not 1 <= limit <= LIMIT:
        raise ValueError('Invalid retained row limit')
    counts = Counter(dict.fromkeys(STATUSES, 0))
    rows = {s: [] for s in STATUSES}
    complete = 0
    for steps in cycles:
        complete += 1
        seq = tuple(r['state'] for r in steps)
        ref = variants.get(seq)
        for ordinal, run in enumerate(steps):
            stat = ref[ordinal] if ref is not None else None
            status, support = classify(run['ticks'], stat, min_samples, min_sources) if stat else ('novel', ())
            counts[status] += 1
            if len(rows[status]) < limit:
                rows[status].append(dict(run, sequence=seq, ordinal=ordinal+1, cycle=complete,
                    status=status, support=support, reference=stat,
                    delta_mean=run['ticks']-stat['mean'] if stat else None))
    return dict(counts=dict(counts), rows=rows, complete=complete, limit=limit)


def _scan(index, mask, anchor, visitor, cancelled):
    from dwell_reference import runs
    from pulse_search import fingerprint, ScanCancelled
    before = fingerprint(index, cancelled)
    result = visitor(complete_cycles(runs((index.page(p) for p in range(len(index.offsets))),
                                         mask, index.version == 'LA02', cancelled), anchor))
    if cancelled():
        raise ScanCancelled()
    if fingerprint(index, cancelled) != before:
        raise ValueError('Recording changed during step scan')
    return before, result


def learn(indexes, model, cancelled=lambda: False):
    """Recompute an existing R42 model before learning R43 in-memory evidence."""
    import multi_cycle_reference as multi
    from pulse_search import fingerprint
    indexes = tuple(indexes)
    verified = multi.verify_sources(indexes, model, cancelled)
    expected = {r['source_sha256']: r for r in verified['records']}
    by_source = {}
    for index in indexes:
        digest, stats = _scan(index, verified['mask'], verified['anchor'], summarize, cancelled)
        if digest not in expected or digest in by_source:
            raise ValueError('Reference identity changed')
        totals = {seq: dict(sequence=list(seq), **{k: row['total'][k] for k in ('n','min','max','sum')})
                  for seq, row in stats.items()}
        if totals != {tuple(v['sequence']): v for v in expected[digest]['variants']}:
            raise ValueError('Step scan differs from verified cycle totals')
        by_source[digest] = stats
    if {fingerprint(i, cancelled) for i in indexes} != set(expected):
        raise ValueError('Reference changed during step learning')
    return dict(model=verified, model_sha256=sha256(multi.encode(verified)).hexdigest(),
                variants=pool(by_source))


def diagnose(index, evidence, limit=LIMIT, cancelled=lambda: False):
    model = evidence['model']
    digest, report = _scan(index, model['mask'], model['anchor'],
        lambda cycles: compare(cycles, evidence['variants'], model['min_samples'], model['min_sources'], limit), cancelled)
    if digest in {r['source_sha256'] for r in model['records']}:
        raise ValueError('Target is a reference recording')
    return dict(report, source_sha256=digest, model_sha256=evidence['model_sha256'], mask=model['mask'])


def locate(index, report, status, row, which='first', cancelled=lambda: False):
    from pulse_search import fingerprint
    if status not in STATUSES or type(row) is not int or not 0 <= row < len(report['rows'][status]) or which not in ('first','last'):
        raise ValueError('Invalid step location')
    step = report['rows'][status][row]
    if fingerprint(index, cancelled) != report['source_sha256']:
        raise ValueError('Target differs from step snapshot')
    page, tick = step[which]
    segments = index.page(page)
    if not any(a <= tick < b and raw & report['mask'] == step['state'] for a,b,raw in segments):
        raise ValueError('Observed step state unavailable')
    if fingerprint(index, cancelled) != report['source_sha256']:
        raise ValueError('Target changed during step navigation')
    return page, tick, segments
