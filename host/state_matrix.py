"""Observed occupancy and directed transitions; no inference across missing data."""
from pulse_search import fingerprint, ScanCancelled
from event_core import PERIOD_US


def validate(mask):
    if type(mask) is not int or not 1 <= mask <= 255:
        raise ValueError('Select at least one of eight channels')
    return mask


def verify(pages, mask=255, independent=False, cancelled=lambda:False, progress=lambda *a:None):
    mask=validate(mask)
    if type(independent) is not bool:raise ValueError('Invalid block policy')
    states={};edges={};observed=blocks=transitions=0
    previous=None;run=None

    def finish(right):
        nonlocal run
        if run is None:return
        state,start,last,ticks,left=run
        e=states[state];e['runs']+=1;e['longest_ticks']=max(e['longest_ticks'],ticks)
        e['censored_runs']+=int(left or right)
        run=None

    for page,segments in enumerate(pages):
        if cancelled():raise ScanCancelled()
        if independent:finish(True);previous=None
        for a,b,raw in segments:
            if cancelled():raise ScanCancelled()
            if not(type(a) is type(b) is type(raw) is int and 0<=a<b and 0<=raw<=255):raise ValueError('Invalid observed interval')
            if previous is not None and previous[2]+1!=a:raise ValueError('Gap or overlap in observed intervals')
            state=raw&mask;start=(page,a);last=(page,b-1);length=b-a
            if previous is None:blocks+=1
            e=states.setdefault(state,dict(state=state,ticks=0,runs=0,longest_ticks=0,censored_runs=0,first=start,last=last))
            e['ticks']+=length;e['last']=last;observed+=length
            if previous is None or previous[0]!=state:
                finish(False)
                if previous is not None:
                    old,old_page,old_tick=previous;pair=(old,state);locations=((old_page,old_tick),start)
                    edge=edges.setdefault(pair,dict(source=old,target=state,count=0,first=locations,last=locations))
                    edge['count']+=1;edge['last']=locations;transitions+=1
                run=[state,start,last,length,previous is None]
            else:
                run[2]=last;run[3]+=length
            previous=(state,page,b-1)
        progress(page+1,transitions)
    finish(True)
    if cancelled():raise ScanCancelled()
    return dict(mask=mask,observed_ticks=observed,blocks=blocks,transitions=transitions,
                states=[dict(e,fraction=e['ticks']/observed) for _,e in sorted(states.items())],
                edges=[e for _,e in sorted(edges.items())])


def scan(index,mask=255,cancelled=lambda:False,progress=lambda *a:None):
    mask=validate(mask);source=fingerprint(index,cancelled)
    r=verify((index.page(p) for p in range(len(index.offsets))),mask,index.version=='LA02',cancelled,
             lambda done,n:progress(done,len(index.offsets),n))
    if fingerprint(index,cancelled)!=source:raise ValueError('Recording changed during state scan')
    if cancelled():raise ScanCancelled()
    return dict(r,source_sha256=source,period_us=PERIOD_US,version=index.version,
                terminal=index.terminal,observed_terminal=index.observed_terminal,prefix_error=bool(index.error),discontinuous=index.version=='LA02')


def locate(index,result,kind,row,which='first',cancelled=lambda:False):
    if kind not in ('states','edges') or which not in ('first','last') or type(row) is not int or not 0<=row<len(result[kind]):raise ValueError('Invalid state location')
    if fingerprint(index,cancelled)!=result['source_sha256']:raise ValueError('Recording differs from snapshot')
    e=result[kind][row];mask=validate(result['mask']);location=e[which]
    points=((location,e['state']),) if kind=='states' else tuple(zip(location,(e['source'],e['target'])))
    for (page,tick),state in points:
        actual=next((s&mask for a,b,s in index.page(page) if a<=tick<b),None)
        if actual!=state:raise ValueError('Observed state unavailable')
    if kind=='edges':
        (p1,t1),(p2,t2)=location
        if t2!=t1+1 or p2 not in (p1,p1+1) or (index.version=='LA02' and p1!=p2):raise ValueError('Unobserved transition')
        channel_mask=e['source']^e['target'];page,tick=location[1]
    else:channel_mask=mask;page,tick=location
    if fingerprint(index,cancelled)!=result['source_sha256']:raise ValueError('Recording changed during navigation')
    return page,tick,next(i+1 for i in range(8) if channel_mask&(1<<i))
