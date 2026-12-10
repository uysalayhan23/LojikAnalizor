"""Recording-wide pattern qualification and response timing; not causal inference."""
from bisect import bisect_right
from math import sqrt
from pathlib import Path
from dwell_reference import runs, coverage, integer
from pulse_search import fingerprint, ScanCancelled
from diagnostic_jump import Jump
from wave_bookmarks import live
from event_core import PERIOD_US

LIMIT = 1000
STATUSES = ('within', 'early', 'missing', 'unknown', 'overlap')
EVENTS = ('entry', 'trigger', 'response', 'unmatched')


def scan(index, mask=3, value=3, dwell=1, response=3, rising=True, minimum=0,
         maximum=100, limit=LIMIT, cancelled=lambda: False, progress=lambda *a: None):
    """Trigger is the Nth observed sample after a real pattern entry, not an inferred edge.

    Only one pending response is allowed; competing triggers are ambiguous. Deadlines
    are inclusive. LA02 block boundaries and incomplete tails never imply a response.
    """
    if not (integer(mask,1,255) and integer(value,0,255) and value&mask==value
            and integer(dwell,1,10_000_000) and integer(response,1,8)
            and not mask & (1<<(response-1)) and type(rising) is bool
            and integer(maximum,1,10_000_000) and integer(minimum,0,maximum)
            and integer(limit,1,LIMIT)):
        raise ValueError('Invalid pattern, distinct response channel or timing bounds')
    sha=fingerprint(index,cancelled);bit=1<<(response-1);projection=mask|bit
    counts=dict.fromkeys(STATUSES,0);events=dict.fromkeys(EVENTS,0)
    rows=[];timeline=[];stats=dict(n=0,min=None,max=None,sum=0,sum_sq=0)
    histogram=[0]*10;boundary_matches=short=unqualified=0
    pending=blocked=entry=previous=None;qualified=False;last_page=-1

    def point(run,tick):
        page=run['first'][0]
        if run['first'][0]!=run['last'][0]:
            page=bisect_right(index.offsets,tick,key=lambda item:item[1].tick)-1
        return page,tick,run['state']

    def event(kind,p):
        events[kind]+=1
        if len(timeline)<limit:timeline.append(dict(kind=kind,point=p,ordinal=sum(events.values())))

    def emit(anchor,status,target=None):
        counts[status]+=1;delay=None
        if target is not None:
            delay=target[1]-anchor[1][1]
            stats['n']+=1;stats['sum']+=delay;stats['sum_sq']+=delay*delay
            stats['min']=delay if stats['min'] is None else min(stats['min'],delay)
            stats['max']=delay if stats['max'] is None else max(stats['max'],delay)
            histogram[min(9,delay*10//(maximum+1))]+=1
        if len(rows)<limit:
            rows.append(dict(entry=anchor[0],trigger=anchor[1],response=target,status=status,
                             delay=delay,ordinal=sum(counts.values())))

    def expire(tick):
        nonlocal pending,blocked
        if pending is not None and tick>pending[1][1]+maximum:
            emit(pending,'missing');pending=None
        if blocked is not None and tick>blocked:blocked=None

    def trigger(p):
        nonlocal pending,blocked
        expire(p[1]);event('trigger',p);anchor=(entry,p)
        if pending is not None or blocked is not None:
            if pending is not None:emit(pending,'overlap');pending=None
            emit(anchor,'overlap');blocked=p[1]+maximum
        else:pending=anchor

    def respond(p):
        nonlocal pending
        expire(p[1]);event('response',p)
        if pending is None:event('unmatched',p)
        else:
            emit(pending,'early' if p[1]-pending[1][1]<minimum else 'within',p);pending=None

    def finish(last):
        nonlocal pending,blocked,entry,qualified,previous,unqualified
        if pending is not None:
            emit(pending,'missing' if last>=pending[1][1]+maximum else 'unknown')
        if entry is not None and not qualified:unqualified+=1
        pending=blocked=entry=previous=None;qualified=False

    for run in runs((index.page(p) for p in range(len(index.offsets))),projection,index.version=='LA02',cancelled):
        start,end=run['first'][1],run['last'][1];state=run['state'];p=point(run,start)
        if run['left']:
            if state&mask==value:boundary_matches+=1
        else:
            old=previous&mask;new=state&mask
            if old!=value and new==value:
                entry=p;qualified=False;event('entry',p)
            elif old==value and new!=value:
                if entry is not None and not qualified:short+=1
                entry=None;qualified=False
        proof=entry[1]+dwell-1 if entry is not None and not qualified else None
        edge=previous is not None and bool((previous^state)&bit) and bool(state&bit)==rising
        if proof is not None and proof==start:
            trigger(p);qualified=True
        if edge:respond(p)
        if proof is not None and start<proof<=end:
            trigger(point(run,proof));qualified=True
        expire(end+1);previous=state
        if run['right']:finish(end)
        if run['last'][0]!=last_page:
            last_page=run['last'][0];progress(last_page+1,len(index.offsets),events['trigger'])
    if fingerprint(index,cancelled)!=sha:raise ValueError('Recording changed during industrial timing scan')
    if cancelled():raise ScanCancelled()
    n=stats['n'];total=stats['sum'];stats.update(mean=total/n if n else None,
        stddev=sqrt(n*stats['sum_sq']-total*total)/n if n else None)
    return dict(path=str(Path(index.path).resolve()),sha256=sha,mask=mask,value=value,projection=projection,
                dwell=dwell,response=response,rising=rising,minimum=minimum,maximum=maximum,
                period_us=PERIOD_US,coverage=coverage(index),version=index.version,counts=counts,events=events,
                stats=stats,histogram=histogram,rows=rows,timeline=timeline,limit=limit,
                boundary_matches=boundary_matches,short=short,unqualified=unqualified)


def location(index,snapshot,item,endpoint):
    """Stage only retained, observed evidence; existing Jump.prepare verifies full SHA."""
    live(index)
    if str(Path(index.path).resolve())!=snapshot['path']:raise ValueError('Source changed')
    if endpoint=='point' and item in snapshot['timeline']:p=item['point']
    elif endpoint in ('entry','trigger','response') and item in snapshot['rows']:p=item[endpoint]
    else:raise ValueError('Result not in snapshot')
    if p is None:raise ValueError('No observed response')
    page,tick,state=p;mask=snapshot['projection']
    if not any(a<=tick<b and raw&mask==state for a,b,raw in index.page(page)):
        raise ValueError('Observed sample unavailable')
    return Jump(snapshot['path'],snapshot['sha256'],page,tick,mask,state,item['ordinal'],item['ordinal'],
                'last' if endpoint=='response' else 'first')
