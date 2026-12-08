"""R43-R4: common-scale contribution matrix and verified exclusive summary CSV."""
import csv
import os
import tempfile
from pathlib import Path
from fractions import Fraction
import cycle_step_burden as burden
from pulse_search import fingerprint, ScanCancelled

METRICS = ('rate', 'total', 'share')
STATUSES = ('short', 'long', 'within', 'gap', 'weak', 'insufficient')
MARKERS = ('first', 'peak', 'last')


def cells(snapshot, metric='rate'):
    """Exact rational values: None means undefined, not zero or healthy."""
    if metric not in METRICS:
        raise ValueError('Unknown matrix metric')
    p = snapshot['period_us']
    result = []
    for i, r in enumerate(snapshot['reports']):
        for s in r['steps']:
            n = r['matched']; excess = s['excess_ticks']; uncertain = sum(s['counts'].get(k, 0) for k in STATUSES[3:])
            if not n or (metric == 'share' and not r['excess_ticks']):
                value = None
            elif metric == 'rate':
                value = Fraction(excess * p, n)
            elif metric == 'share':
                value = Fraction(excess * 100, r['excess_ticks'])
            else:
                value = Fraction(excess * p)
            result.append(dict(record=i, ordinal=s['ordinal'], value=value,
                               uncertain=uncertain, matched=n, navigable=s['peak'] is not None))
    return result


def critical(snapshot, metric='rate'):
    """Largest positive contribution under the selected metric; stable ties."""
    eligible = [c for c in cells(snapshot, metric) if c['navigable'] and c['value'] is not None and c['value'] > 0]
    return max(eligible, key=lambda c: (c['value'], -c['record'], -c['ordinal']), default=None)


HEADER = ('schema', 'record', 'target_sha256', 'model_sha256', 'mask', 'anchor',
          'variant_hex', 'ordinal', 'state_hex', 'coverage', 'matched_cycles', 'complete_cycles',
          'period_us_nominal', 'min_samples', 'min_sources', 'reference_n', 'reference_min_ticks', 'reference_max_ticks',
          'observed_ticks', 'excess_ticks', 'excess_us_nominal', 'deficit_ticks', 'deficit_us_nominal',
          'record_excess_ticks', 'excess_us_per_matched_cycle', 'share_percent',
          *STATUSES, 'uncertain_steps',
          *(f'{marker}_{field}' for marker in MARKERS for field in
            ('occurrence', 'cycle', 'excess_ticks', 'first_page', 'first_tick', 'last_page', 'last_tick')))


def decimal(value):
    return '' if value is None else format(float(value), '.12g')


def summary_rows(snapshot, evidence):
    if snapshot['model_sha256'] != evidence['model_sha256']:
        raise ValueError('Reference evidence differs from snapshot')
    sequence = snapshot['sequence']; model = evidence['model']; p = snapshot['period_us']
    refs = evidence['variants'][sequence]
    for i, r in enumerate(snapshot['reports']):
        for s, ref in zip(r['steps'], refs, strict=True):
            n = r['matched']; excess = s['excess_ticks']; deficit = s['deficit_ticks']
            fields = ('LA43-R4/1', i+1, r['source_sha256'], snapshot['model_sha256'], r['mask'], model['anchor'],
                      '>'.join(f'{x:02X}' for x in sequence), s['ordinal'], f"{s['state']:02X}", r['coverage'], n, r['complete'], p,
                      model['min_samples'], model['min_sources'], ref['n'], ref['min'], ref['max'],
                      s['observed_ticks'], excess, excess*p, deficit, deficit*p, r['excess_ticks'],
                      decimal(Fraction(excess*p,n) if n else None), decimal(Fraction(100*excess,r['excess_ticks']) if r['excess_ticks'] else None),
                      *(s['counts'].get(k,0) for k in STATUSES), sum(s['counts'].get(k,0) for k in STATUSES[3:]))
            tail = []
            for marker in MARKERS:
                row = s[marker]
                tail.extend(('',)*7 if row is None else (row['occurrence'],row['cycle'],row['excess_ticks'],row['first'][0]+1,row['first'][1],row['last'][0]+1,row['last'][1]))
            yield fields + tuple(tail)


def export(indexes, evidence, snapshot, destination, cancelled=lambda:False):
    """Rescan full compared targets; publish only exact, fresh snapshot without overwrite."""
    indexes = tuple(indexes)
    expected = [r['source_sha256'] for r in snapshot['reports']]
    dest = Path(destination).absolute()
    if os.path.lexists(dest):
        raise FileExistsError(dest)
    if cancelled():
        raise ScanCancelled()
    if evidence['model_sha256'] != snapshot['model_sha256']:
        raise ValueError('Reference evidence differs from snapshot')
    fresh = burden.compare(indexes,evidence,snapshot['sequence'],expected,cancelled)
    if fresh != {k:v for k,v in snapshot.items() if k != 'model'}:
        raise ValueError('Delay summary differs from snapshot')
    fd, name = tempfile.mkstemp(prefix='.la-matrix-',suffix='.partial',dir=dest.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8-sig',newline='') as stream:
            writer = csv.writer(stream,lineterminator='\n');writer.writerow(HEADER);count=0
            for row in summary_rows(fresh,evidence):
                if cancelled():raise ScanCancelled()
                writer.writerow(row);count+=1
            stream.flush();os.fsync(stream.fileno())
        for index, wanted in zip(indexes,expected,strict=True):
            if fingerprint(index,cancelled) != wanted:
                raise ValueError('Target changed during summary export')
        if cancelled():raise ScanCancelled()
        os.link(name,dest)
        return count
    finally:
        os.unlink(name)
