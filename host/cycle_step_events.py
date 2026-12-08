"""R43-R5: bounded, ranked observed step deviations in one selected recording."""
import heapq
from event_core import PERIOD_US, MAX_TICK
from pulse_search import fingerprint, ScanCancelled
from dwell_reference import coverage
from cycle_step_timing import classify, _scan, locate as step_locate
from cycle_step_burden import accumulate

KINDS = ('both', 'long', 'short')
MAX_RESULTS = 1000


def scan(index, evidence, snapshot, record, ordinal, threshold=1, limit=100, kind='both', cancelled=lambda:False, on_event=None):
    """One complete-cycle scan, exact parent summary check; retain at most limit rows.

    The heap orders by absolute outside-range ticks, then earlier occurrence.
    Threshold is inclusive and nominal ticks, not a physical tolerance.
    Optional observer receives copies in chronological order; results are
    provisional until this scan returns successfully.
    """
    if type(record) is not int or not 0 <= record < len(snapshot['reports']):
        raise ValueError('Invalid record')
    seq = snapshot['sequence']
    if type(ordinal) is not int or not 1 <= ordinal <= len(seq):
        raise ValueError('Invalid step ordinal')
    if type(threshold) is not int or not 1 <= threshold <= MAX_TICK or type(limit) is not int or not 1 <= limit <= MAX_RESULTS or kind not in KINDS:
        raise ValueError('Invalid threshold, retained limit or direction')
    if snapshot['model_sha256'] != evidence['model_sha256'] or snapshot['period_us'] != PERIOD_US:
        raise ValueError('Evidence differs from matrix snapshot')
    expected = snapshot['reports'][record]
    m = evidence['model']; ref = evidence['variants'][seq][ordinal-1]
    wanted = expected['source_sha256']
    if wanted in {r['source_sha256'] for r in m['records']} or fingerprint(index,cancelled) != wanted:
        raise ValueError('Target differs from matrix snapshot')
    heap = []; matched = complete = 0
    counts = {'long':0,'short':0}; totals = {'long':0,'short':0}

    def observe(cycles):
        nonlocal matched, complete
        for runs in cycles:
            if cancelled():raise ScanCancelled()
            complete += 1
            if tuple(r['state'] for r in runs) == seq:
                matched += 1; run = runs[ordinal-1]
                status,support = classify(run['ticks'],ref,m['min_samples'],m['min_sources'])
                if status in counts and (kind == 'both' or status == kind):
                    delta = run['ticks'] - (ref['max'] if status == 'long' else ref['min'])
                    magnitude = abs(delta)
                    if magnitude >= threshold:
                        counts[status] += 1;totals[status] += magnitude
                        row = dict(run,cycle=complete,occurrence=matched,ordinal=ordinal,status=status,
                                   support=support,delta_ticks=delta,magnitude_ticks=magnitude)
                        if on_event is not None:
                            on_event(dict(row), tuple(dict(r) for r in runs))
                        entry = (magnitude,-matched,row)
                        if len(heap) < limit:heapq.heappush(heap,entry)
                        elif entry[:2] > heap[0][:2]:heapq.heapreplace(heap,entry)
            yield runs

    digest,fresh = _scan(index,m['mask'],m['anchor'],lambda cycles:accumulate(observe(cycles),evidence,seq,cancelled),cancelled)
    if digest != wanted or dict(fresh,source_sha256=digest,mask=m['mask'],coverage=coverage(index)) != expected:
        raise ValueError('Selected recording summary differs from matrix snapshot')
    if cancelled():raise ScanCancelled()
    rows = [item[2] for item in sorted(heap,key=lambda v:(-v[0],-v[1]))]
    return dict(source_sha256=digest,model_sha256=evidence['model_sha256'],mask=m['mask'],sequence=seq,
                record=record,ordinal=ordinal,threshold=threshold,limit=limit,kind=kind,period_us=PERIOD_US,
                matched=matched,complete=complete,coverage=expected['coverage'],reference_min=ref['min'],reference_max=ref['max'],
                counts=counts,totals=totals,total=sum(counts.values()),rows=rows,omitted=sum(counts.values())-len(rows),
                uncertain=sum(fresh['steps'][ordinal-1]['counts'].get(k,0) for k in ('weak','gap','insufficient')))


def locate(index, result, rank, endpoint='first', cancelled=lambda:False):
    if type(rank) is not int or not 0 <= rank < len(result['rows']):raise ValueError('Invalid retained rank')
    row = result['rows'][rank];status = row['status']
    return step_locate(index,dict(result,rows={status:[row]}),status,0,endpoint,cancelled)
