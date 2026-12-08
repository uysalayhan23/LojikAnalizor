"""Observed anchor-entry cycles and independent order/timing diagnosis."""
from dwell_reference import runs, integer, coverage
from pulse_search import fingerprint, ScanCancelled
from event_core import PERIOD_US, MAX_TICK

GROUPS=('match','different','prefix','open')
TIMING=('short','within','long','unknown','open_above')
LIMIT=1000
PREVIEW=64


def config(mask,sequence,minimum,maximum):
    if not integer(mask,1,255) or not isinstance(sequence,(tuple,list)) or not 2<=len(sequence)<=PREVIEW:
        raise ValueError('Select channels and 2..64 projected states')
    seq=tuple(sequence)
    if any(not integer(s,0,255) or s&mask!=s for s in seq) or seq[0] in seq[1:] or any(a==b for a,b in zip(seq,seq[1:])):
        raise ValueError('Invalid sequence: anchor occurs only first; adjacent states must differ')
    if not integer(minimum,1,MAX_TICK) or not integer(maximum,minimum,MAX_TICK):
        raise ValueError('Invalid cycle duration bounds')
    return mask,seq,minimum,maximum


def verify(pages,settings,independent=False,limit=LIMIT,cancelled=lambda:False):
    """Entry-to-entry cycles. Partial block prefix and suffix remain unknown."""
    mask,seq,minimum,maximum=config(*settings)
    if not integer(limit,1,LIMIT):raise ValueError('Invalid retained row limit')
    anchor=seq[0];counts=dict.fromkeys(GROUPS,0);timing=dict.fromkeys(TIMING,0)
    rows={g:[] for g in GROUPS};complete=dict(n=0,min=None,max=None,sum=0)
    observed=blocks=0;part=None

    def start(r,known):
        return dict(start_known=known,first=r['first'],first_state=r['state'],last=r['last'],last_state=r['state'],ticks=0,steps=0,preview=[],mismatch=None)

    def add(p,r):
        i=p['steps'];state=r['state'];p['steps']+=1;p['ticks']+=r['ticks'];p['last']=r['last'];p['last_state']=state
        if len(p['preview'])<PREVIEW:p['preview'].append((state,r['ticks']))
        if p['start_known'] and p['mismatch'] is None and (i>=len(seq) or seq[i]!=state):
            p['mismatch']=dict(step=i+1,expected=seq[i] if i<len(seq) else anchor,actual=state,location=r['first'])

    def finish(p,closing=None):
        d=p['ticks'];end_known=closing is not None
        if p['start_known'] and end_known:
            if p['mismatch'] is None and p['steps']!=len(seq):
                p['mismatch']=dict(step=p['steps']+1,expected=seq[p['steps']],actual=anchor,location=closing)
            group='different' if p['mismatch'] is not None else 'match'
            band='short' if d<minimum else 'long' if d>maximum else 'within'
            complete['n']+=1;complete['sum']+=d;complete['min']=d if complete['min'] is None else min(complete['min'],d);complete['max']=d if complete['max'] is None else max(complete['max'],d)
        else:
            group='open' if p['start_known'] else 'prefix'
            band='open_above' if p['start_known'] and d>maximum else 'unknown'
        counts[group]+=1;timing[band]+=1
        if len(rows[group])<limit:
            rows[group].append(dict(p,group=group,timing=band,closing=closing,end_known=end_known,truncated=p['steps']>len(p['preview'])))

    for r in runs(pages,mask,independent,cancelled):
        if r['left']:blocks+=1
        entry=r['state']==anchor and not r['left']
        if entry:
            if part is not None:finish(part,r['first'])
            part=start(r,True)
        elif part is None:part=start(r,False)
        add(part,r);observed+=r['ticks']
        if r['right']:finish(part);part=None
    if cancelled():raise ScanCancelled()
    return dict(settings=(mask,seq,minimum,maximum),observed_ticks=observed,blocks=blocks,counts=counts,timing=timing,complete=complete,rows=rows,limit=limit)


def scan(index,settings,limit=LIMIT,cancelled=lambda:False):
    sha=fingerprint(index,cancelled)
    result=verify((index.page(p) for p in range(len(index.offsets))),settings,index.version=='LA02',limit,cancelled)
    if fingerprint(index,cancelled)!=sha:raise ValueError('Recording changed during cycle scan')
    return dict(result,source_sha256=sha,version=index.version,coverage=coverage(index),period_us=PERIOD_US)


def locate(index,result,group,row,which='first',cancelled=lambda:False):
    if group not in GROUPS or not integer(row,0,len(result['rows'][group])-1) or which not in ('first','last','closing','mismatch'):
        raise ValueError('Invalid cycle location')
    r=result['rows'][group][row];mask,seq,_,_=result['settings']
    if which=='mismatch':
        m=r['mismatch'];position=m['location'] if m else None;expected=m['actual'] if m else None
    else:
        position=r[which];expected=seq[0] if which=='closing' else r[which+'_state']
    if position is None:raise ValueError('Location not observed')
    if fingerprint(index,cancelled)!=result['source_sha256']:raise ValueError('Recording differs from cycle snapshot')
    page,tick=position;segments=index.page(page)
    if not any(a<=tick<b and state&mask==expected for a,b,state in segments):raise ValueError('Observed state unavailable')
    if fingerprint(index,cancelled)!=result['source_sha256']:raise ValueError('Recording changed during navigation')
    return page,tick,segments
