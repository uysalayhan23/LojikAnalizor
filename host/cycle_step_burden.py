"""R43-R3 observed excess duration, not physical loss or causal diagnosis."""
from collections import Counter
from cycle_step_timing import classify, _scan, locate as step_locate
from dwell_reference import coverage
from pulse_search import fingerprint, ScanCancelled
from event_core import PERIOD_US
from cycle_step_trend import MAX_TARGETS


def accumulate(cycles, evidence, sequence, cancelled=lambda: False):
    refs = evidence['variants'][sequence]
    m = evidence['model']
    steps = [dict(ordinal=i+1, state=state, n=0, observed_ticks=0,
                  excess_ticks=0, deficit_ticks=0, counts={}, first=None,
                  last=None, peak=None) for i,state in enumerate(sequence)]
    matched = complete = 0
    for cycle, runs in enumerate(cycles, 1):
        if cancelled():
            raise ScanCancelled()
        complete += 1
        if tuple(r['state'] for r in runs) != sequence:
            continue
        matched += 1
        for stat, ref, run in zip(steps, refs, runs):
            ticks = run['ticks']
            status, support = classify(ticks, ref, m['min_samples'], m['min_sources'])
            stat['n'] += 1
            stat['observed_ticks'] += ticks
            stat['counts'][status] = stat['counts'].get(status,0)+1
            if status == 'short':
                stat['deficit_ticks'] += ref['min'] - ticks
            if status != 'long':
                continue
            excess = ticks - ref['max']
            row = dict(run, cycle=cycle, occurrence=matched, ordinal=stat['ordinal'],
                       status=status, support=support, excess_ticks=excess)
            stat['excess_ticks'] += excess
            if stat['first'] is None:
                stat['first'] = row
            stat['last'] = row
            if stat['peak'] is None or excess > stat['peak']['excess_ticks']:
                stat['peak'] = row
    total = sum(s['excess_ticks'] for s in steps)
    for s in steps:
        s['share'] = s['excess_ticks']/total if total else None
        s['per_cycle_ticks'] = s['excess_ticks']/matched if matched else None
    return dict(complete=complete, matched=matched, steps=steps, excess_ticks=total,
                deficit_ticks=sum(s['deficit_ticks'] for s in steps),
                observed_ticks=sum(s['observed_ticks'] for s in steps),
                per_cycle_ticks=total/matched if matched else None,
                counts=dict(sum((Counter(s['counts']) for s in steps), Counter())))


def compare(indexes, evidence, sequence, expected_hashes, cancelled=lambda: False):
    """Same target identity/order as the already compared R43-R2 snapshot."""
    indexes, expected = tuple(indexes), tuple(expected_hashes)
    if not 2 <= len(indexes) <= MAX_TARGETS or len(expected) != len(indexes):
        raise ValueError('Choose 2–8 compared targets')
    if sequence not in evidence['variants']:
        raise ValueError('Unknown reference variant')
    m = evidence['model']; seen = {r['source_sha256'] for r in m['records']}
    reports = []
    for index, wanted in zip(indexes, expected):
        if wanted in seen:
            raise ValueError('Duplicate target or reference recording')
        if fingerprint(index, cancelled) != wanted:
            raise ValueError('Target differs from trend snapshot')
        digest, result = _scan(index,m['mask'],m['anchor'],
            lambda cycles:accumulate(cycles,evidence,sequence,cancelled),cancelled)
        if digest != wanted:
            raise ValueError('Target changed before delay scan')
        seen.add(digest)
        reports.append(dict(result,source_sha256=digest,mask=m['mask'],coverage=coverage(index)))
    for index, r in zip(indexes,reports):
        if fingerprint(index,cancelled)!=r['source_sha256']:
            raise ValueError('Target changed during delay comparison')
    return dict(reports=reports,sequence=sequence,model_sha256=evidence['model_sha256'],period_us=PERIOD_US)


def ranked(report):
    """Unobserved variant and zero excess are distinct; stable ordinal ties."""
    return sorted(report['steps'],key=lambda s:(-s['excess_ticks'],s['ordinal']))


def locate(index, snapshot, record, ordinal, marker='peak', endpoint='first', cancelled=lambda:False):
    if type(record) is not int or not 0 <= record < len(snapshot['reports']):
        raise ValueError('Invalid record')
    r=snapshot['reports'][record]
    if type(ordinal) is not int or not 1<=ordinal<=len(r['steps']) or marker not in ('first','peak','last'):
        raise ValueError('Invalid step or marker')
    row=r['steps'][ordinal-1][marker]
    if row is None:
        raise ValueError('No confirmed long observation')
    return step_locate(index,dict(r,rows={'long':[row]}),'long',0,endpoint,cancelled)
