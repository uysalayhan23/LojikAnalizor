"""R43-R2: observed delay onset, comparative report and exclusive CSV."""
import csv
import os
import tempfile
from pathlib import Path


class DelayOnset:
    """First run of k consecutive, adjacent confirmed-long selected steps."""
    def __init__(self, threshold=3):
        if type(threshold) is not int or not 2 <= threshold <= 100:
            raise ValueError('Threshold must be 2..100')
        self.threshold = threshold
        self.previous = self.start = self.before = self.result = None
        self.count = 0

    def feed(self, row, adjacent):
        if self.result is not None:
            return
        if row['status'] != 'long':
            self.count = 0
        else:
            if not adjacent or not self.count:
                self.start = dict(row)
                self.before = dict(self.previous) if adjacent and self.previous is not None else None
                self.count = 0
            self.count += 1
            if self.count == self.threshold:
                self.result = dict(start=self.start, confirmed=dict(row), before=self.before,
                                   threshold=self.threshold)
        self.previous = row

    def break_run(self):
        self.count = 0
        self.previous = None


def track(cycles, sequence, ordinal, classify, detector, independent=False, on_point=None):
    """Pass all complete cycles through; observe every matching selected step."""
    rank = 0
    previous = None
    for cycle, steps in enumerate(cycles, 1):
        if tuple(r['state'] for r in steps) != sequence:
            detector.break_run()
            previous = None
        else:
            rank += 1
            run = steps[ordinal-1]
            status, support = classify(run['ticks'])
            row = dict(run, cycle=cycle, occurrence=rank, ordinal=ordinal,
                       status=status, support=support)
            start = steps[0]['first']
            adjacent = previous is not None and previous[1]+1 == start[1] and (not independent or previous[0] == start[0])
            detector.feed(row, adjacent)
            if on_point is not None:
                on_point(row)
            previous = steps[-1]['last']
        yield steps


def compare(indexes, evidence, sequence, ordinal, threshold=3, cancelled=lambda: False, on_point=None):
    """Extend the original trend result in a single scan per target."""
    import cycle_step_trend as trend
    from cycle_step_timing import classify, _scan
    from dwell_reference import coverage
    from pulse_search import fingerprint, ScanCancelled
    indexes = tuple(indexes)
    if not 2 <= len(indexes) <= trend.MAX_TARGETS:
        raise ValueError('Choose 2–8 distinct target recordings')
    if sequence not in evidence['variants'] or type(ordinal) is not int or not 1 <= ordinal <= len(sequence):
        raise ValueError('Invalid reference variant or step')
    model = evidence['model']; ref = evidence['variants'][sequence][ordinal-1]
    seen = {r['source_sha256'] for r in model['records']}
    reports = []
    for i, index in enumerate(indexes):
        detector = DelayOnset(threshold)
        independent = index.version == 'LA02'
        def classify_step(ticks):
            return classify(ticks, ref, model['min_samples'], model['min_sources'])
        def visitor(cycles):
            def point(row):
                if cancelled():
                    raise ScanCancelled()
                if on_point is not None:
                    on_point(i, row)
            return trend.trend(track(cycles, sequence, ordinal, classify_step, detector, independent, point),
                               evidence, sequence, ordinal, independent, cancelled)
        digest, result = _scan(index, model['mask'], model['anchor'], visitor, cancelled)
        if digest in seen:
            raise ValueError('Duplicate target or reference recording')
        seen.add(digest)
        reports.append(dict(result, onset=detector.result, source_sha256=digest,
                            coverage=coverage(index), mask=model['mask']))
    for index, report in zip(indexes, reports):
        if fingerprint(index, cancelled) != report['source_sha256']:
            raise ValueError('Target changed during comparison')
    return dict(sequence=sequence, ordinal=ordinal, threshold=threshold, reference=ref,
                model_sha256=evidence['model_sha256'], reports=reports)


def locate_point(index, snapshot, record, occurrence, which='first', cancelled=lambda: False):
    """Only retained points; never interpolate an unobserved coordinate."""
    import cycle_step_trend as trend
    row = point_at(snapshot, record, occurrence)
    return trend.locate(index, snapshot['reports'][record], row, which, cancelled)


def point_at(snapshot, record, occurrence):
    if type(record) is not int or not 0 <= record < len(snapshot['reports']) or type(occurrence) is not int:
        raise ValueError('Invalid record or occurrence')
    for row in snapshot['reports'][record]['points']:
        if row['occurrence'] == occurrence:
            return row
    raise ValueError('Occurrence not retained; no interpolated location')


HEADER = ('kind','record','target_sha256','model_sha256','variant','ordinal','threshold',
          'coverage','occurrence','cycle','observed_ordinal','status','ticks','nominal_us','first_page','first_tick',
          'last_page','last_tick','n','min','max','mean','slope','window_change','longest_long',
          'short','long','within','gap','weak','insufficient','reference_min','reference_max','reference_mean')


def csv_row(snapshot, record, kind, row=None):
    report = snapshot['reports'][record]; ref = snapshot['reference']; counts = report['counts']
    prefix = (kind,record+1,report['source_sha256'],snapshot['model_sha256'],
              '>'.join(map(str,snapshot['sequence'])),snapshot['ordinal'],snapshot['threshold'],report['coverage'])
    if row is None:
        detail = ('',)*10
    else:
        detail = (row['occurrence'],row['cycle'],row.get('ordinal',snapshot['ordinal']),row['status'],row['ticks'],row['ticks']*100,
                  row['first'][0]+1,row['first'][1],row['last'][0]+1,row['last'][1])
    summary = tuple(report[k] for k in ('n','min','max','mean','slope','window_change','longest_long'))
    return prefix+detail+summary+tuple(counts.get(k,0) for k in ('short','long','within','gap','weak','insufficient'))+(ref['min'],ref['max'],ref['mean'])


def publish_csv(destination, write, verify, cancelled=lambda: False):
    """Exclusive same-directory publication, no partial final on failure."""
    dest = Path(destination).absolute()
    if os.path.lexists(dest):
        raise FileExistsError(dest)
    if cancelled():
        raise InterruptedError('Cancelled')
    fd, name = tempfile.mkstemp(prefix='.la-step-',suffix='.partial',dir=dest.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8-sig',newline='') as stream:
            writer = csv.writer(stream,lineterminator='\n')
            writer.writerow(HEADER)
            count = write(writer)
            stream.flush(); os.fsync(stream.fileno())
        verify()
        if cancelled():
            raise InterruptedError('Cancelled')
        os.link(name,dest)
        return count
    finally:
        os.unlink(name)


def export(indexes, evidence, snapshot, destination, cancelled=lambda: False):
    """Full selected-step rows, fresh comparison equality, verified target hashes."""
    from pulse_search import fingerprint, ScanCancelled
    indexes = tuple(indexes)
    if len(indexes) != len(snapshot['reports']):
        raise ValueError('Target count differs from snapshot')
    def verify():
        for index, report in zip(indexes,snapshot['reports']):
            if cancelled():
                raise ScanCancelled()
            if fingerprint(index,cancelled) != report['source_sha256']:
                raise ValueError('Target differs from snapshot')
    def write(writer):
        counts = [0]*len(indexes)
        def hit(i,row):
            writer.writerow(csv_row(snapshot,i,'observation',row)); counts[i] += 1
        fresh = compare(indexes,evidence,snapshot['sequence'],snapshot['ordinal'],snapshot['threshold'],cancelled,hit)
        if fresh != snapshot or counts != [r['n'] for r in snapshot['reports']]:
            raise ValueError('Export differs from comparison snapshot')
        for i, report in enumerate(fresh['reports']):
            writer.writerow(csv_row(snapshot,i,'summary'))
            for key in ('first_deviation','first_selected'):
                if report[key] is not None:
                    writer.writerow(csv_row(snapshot,i,key,report[key]))
            if report['onset'] is not None:
                for key in ('before','start','confirmed'):
                    row = report['onset'][key]
                    if row is not None:
                        writer.writerow(csv_row(snapshot,i,'onset_'+key,row))
        return sum(counts)
    return publish_csv(destination,write,verify,cancelled)
