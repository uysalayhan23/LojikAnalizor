"""R43-R6: verified full filtered export and same-cycle event context."""
import csv
import os
import tempfile
from pathlib import Path
from pulse_search import fingerprint, ScanCancelled
from cycle_step_timing import classify, locate as step_locate
import cycle_step_events as events

HEADER = ('schema','kind','record','target_sha256','model_sha256','mask','variant_hex',
          'ordinal','state_hex','coverage','period_us_nominal','threshold_ticks','direction',
          'retained_limit','matched_cycles','complete_cycles','qualifying','omitted','uncertain',
          'reference_min_ticks','reference_max_ticks','long_count','short_count',
          'long_excess_ticks','short_deficit_ticks','occurrence','cycle','status','duration_ticks',
          'delta_ticks','delta_us_nominal','retained_rank','first_page','first_tick','last_page','last_tick')


def _verified(index, evidence, matrix, result, observer, cancelled):
    fresh = events.scan(index,evidence,matrix,result['record'],result['ordinal'],
                        result['threshold'],result['limit'],result['kind'],cancelled,on_event=observer)
    if fresh != {k:v for k,v in result.items() if k != 'model'}:
        raise ValueError('Event scan differs from displayed snapshot')
    return fresh


def export(index, evidence, matrix, result, destination, cancelled=lambda:False):
    """Chronological all-match rows, summary even for zero matches; exclusive publication."""
    dest = Path(destination).absolute()
    if os.path.lexists(dest):raise FileExistsError(dest)
    if cancelled():raise ScanCancelled()
    prefix = ('LA43-R6/1',)
    common = (result['record']+1,result['source_sha256'],result['model_sha256'],result['mask'],
              '>'.join(f'{s:02X}' for s in result['sequence']),result['ordinal'],
              f"{result['sequence'][result['ordinal']-1]:02X}",result['coverage'],result['period_us'],
              result['threshold'],result['kind'],result['limit'],result['matched'],result['complete'],
              result['total'],result['omitted'],result['uncertain'],result['reference_min'],result['reference_max'],
              result['counts']['long'],result['counts']['short'],result['totals']['long'],result['totals']['short'])
    ranks = {r['occurrence']:i+1 for i,r in enumerate(result['rows'])}
    fd, name = tempfile.mkstemp(prefix='.la-events-',suffix='.partial',dir=dest.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8-sig',newline='') as stream:
            writer=csv.writer(stream,lineterminator='\n');writer.writerow(HEADER)
            writer.writerow(prefix+('summary',)+common+('',)*11)
            count=0
            def observe(row, _runs):
                nonlocal count
                if cancelled():raise ScanCancelled()
                writer.writerow(prefix+('event',)+common+(row['occurrence'],row['cycle'],row['status'],
                    row['ticks'],row['delta_ticks'],row['delta_ticks']*result['period_us'],
                    ranks.get(row['occurrence'],''),row['first'][0]+1,row['first'][1],row['last'][0]+1,row['last'][1]))
                count+=1
            fresh=_verified(index,evidence,matrix,result,observe,cancelled)
            if count!=fresh['total']:raise ValueError('Event row count differs from scan')
            stream.flush();os.fsync(stream.fileno())
        if fingerprint(index,cancelled)!=fresh['source_sha256']:raise ValueError('Target changed during export')
        if cancelled():raise ScanCancelled()
        os.link(name,dest)
        return count
    finally:
        os.unlink(name)


def context(index, evidence, matrix, result, rank, cancelled=lambda:False):
    """All steps of exactly the retained event's complete cycle; no inferred neighbors."""
    if type(rank) is not int or not 0<=rank<len(result['rows']):raise ValueError('Invalid retained rank')
    selected=result['rows'][rank];found=None
    def observe(row,runs):
        nonlocal found
        if row['occurrence']==selected['occurrence']:
            if row!=selected:raise ValueError('Selected event differs from scan')
            found=runs
    fresh=_verified(index,evidence,matrix,result,observe,cancelled)
    if found is None:raise ValueError('Selected event unavailable')
    refs=evidence['variants'][fresh['sequence']];m=evidence['model'];rows=[];offset=0
    for ordinal,(run,ref) in enumerate(zip(found,refs,strict=True),1):
        status,support=classify(run['ticks'],ref,m['min_samples'],m['min_sources'])
        delta=run['ticks']-(ref['max'] if status=='long' else ref['min']) if status in ('long','short') else None
        rows.append(dict(run,ordinal=ordinal,status=status,support=support,delta_ticks=delta,
                         reference_min=ref['min'],reference_max=ref['max'],offset_ticks=offset))
        offset+=run['ticks']
    return dict(source_sha256=fresh['source_sha256'],model_sha256=fresh['model_sha256'],mask=fresh['mask'],
                record=fresh['record'],sequence=fresh['sequence'],ordinal=fresh['ordinal'],
                occurrence=selected['occurrence'],cycle=selected['cycle'],period_us=fresh['period_us'],
                coverage=fresh['coverage'],total_ticks=offset,rows=rows)


def locate(index, context, ordinal, endpoint='first', cancelled=lambda:False):
    if type(ordinal) is not int or not 1<=ordinal<=len(context['rows']):raise ValueError('Invalid context step')
    row=context['rows'][ordinal-1];status=row['status']
    return step_locate(index,dict(context,rows={status:[row]}),status,0,endpoint,cancelled)
