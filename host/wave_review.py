"""Explicit nominal signed-delay tolerances for verified service measurements."""
import csv
import io
from event_core import MAX_TICK, PERIOD_US
from pulse_search import fingerprint, ScanCancelled
import wave_service as service

HEADER = service.HEADER + ('min_nominal_us','max_nominal_us','review_status')
BOUND = MAX_TICK * PERIOD_US


def group(row):
    r=service.check(row)
    return (r.get('label',''),r['ca'],r['pa'],r['cb'],r['pb'])


def limits(lo,hi):
    if type(lo) is not int or type(hi) is not int or not -BOUND<=lo<=hi<=BOUND:
        raise ValueError('Invalid signed nominal microsecond range')
    return lo,hi


def classify(row,policies):
    key=group(row);bounds=policies.get(key) if key[0].strip() else None
    if bounds is None:return dict(min_us=None,max_us=None,status='NOT_CONFIGURED')
    lo,hi=limits(*bounds)
    return dict(min_us=lo,max_us=hi,status='PASS' if lo<=row['us']<=hi else 'OUTSIDE')


def review(rows,policies,cancelled=lambda:False):
    rows=service.merge([],rows);policies=dict(policies)
    if not rows:raise ValueError('No bookmarks')
    verified=[service.restore(r,cancelled)[0] for r in rows]
    results=[dict(row=r,**classify(r,policies)) for r in rows]
    for r,index in zip(rows,verified):
        if fingerprint(index,cancelled)!=r['sha256']:raise ValueError('Recording changed during review')
    if cancelled():raise ScanCancelled()
    return results


def report(rows,policies,destination,cancelled=lambda:False):
    policies=dict(policies)
    def encode(rs,indices):
        stream=io.StringIO(newline='');writer=csv.writer(stream);writer.writerow(HEADER)
        for r,index in zip(rs,indices):
            result=classify(r,policies)
            writer.writerow((service.SCHEMA,service.csv_text(r.get('label','')),service.csv_text(r.get('note','')),service.csv_text(r['path']),r['sha256'],index.version,r['page']+1,
                             r['a'],r['ca']+1,'rising' if r['pa'] else 'falling',r['b'],r['cb']+1,'rising' if r['pb'] else 'falling',
                             r['ticks'],r['us'],r['period_us'],r['kind'],'recorded nominal tolerance only; not physical safety or causality',result['min_us'],result['max_us'],result['status']))
        return stream.getvalue().encode('utf-8-sig')
    return service._publish(rows,destination,encode,cancelled)
