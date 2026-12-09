"""Page-local observed-signal triage; no acquisition or physical fault verdict."""
from event_core import PERIOD_US


def inspect(segments, left, right, short=2, mask=1, value=1, dwell=1):
    """Half-open tick range. Only edges with observed samples on both sides count.

    Complete pulses/cycles never span gaps or clipped boundaries. Pattern hits
    require a real transition from nonmatching to matching inside a block.
    """
    if any(type(n) is not int for n in (left,right,short,mask,value,dwell)) or not 0<=left<right or not 1<=short or not 1<=dwell or not 1<=mask<=255 or value<0 or value&~mask:
        raise ValueError('Invalid range, short-pulse threshold or mask/value')
    blocks=[];last=None
    for a,b,s in segments:
        if not (type(a) is type(b) is type(s) is int and 0<=a<b and 0<=s<=255) or (last is not None and a<last):
            raise ValueError('Invalid observed intervals')
        last=b;a,b=max(a,left),min(b,right)
        if a>=b:continue
        if not blocks or blocks[-1][-1][1]!=a:blocks.append([])
        blocks[-1].append((a,b,s))
    observed=sum(b-a for block in blocks for a,b,s in block)
    rows=[];findings=[];patterns=[]
    for bit in range(8):
        edges=high=0;pulses=[[],[]];cycles=[];flag=1<<bit
        for block in blocks:
            high+=sum(b-a for a,b,s in block if s&flag)
            es=[(b[0],int(bool(b[2]&flag))) for a,b in zip(block,block[1:]) if (a[2]^b[2])&flag]
            edges+=len(es)
            for (a,level),(b,_) in zip(es,es[1:]):
                pulses[level].append(b-a)
                if b-a<=short:findings.append((a,b,bit+1,'short_high' if level else 'short_low'))
            for (a,p),(b,q),(c,r) in zip(es,es[1:],es[2:]):
                if (p,q,r)==(1,0,1):cycles.append((c-a,b-a))
        def limits(seq):return (min(seq),max(seq)) if seq else None
        total=sum(t for t,h in cycles)
        rows.append(dict(channel=bit+1,edges=edges,high=high,low=observed-high,
                         state='unknown' if not observed else 'low' if not high else 'high' if high==observed else 'mixed',
                         high_limits=limits(pulses[1]),low_limits=limits(pulses[0]),cycles=len(cycles),
                         period_limits=limits([t for t,h in cycles]),
                         frequency=1e6*len(cycles)/(total*PERIOD_US) if total else None,
                         duty=100*sum(h for t,h in cycles)/total if total else None))
    for block in blocks:
        entry=None
        for a,b in zip(block,block[1:]):
            if a[2]&mask!=value and b[2]&mask==value:entry=b[0]
            elif a[2]&mask==value and b[2]&mask!=value and entry is not None:
                patterns.append((entry,b[0],0,'pattern'));entry=None
        if entry is not None:patterns.append((entry,block[-1][1],0,'pattern'))
    return dict(observed=observed,unobserved=right-left-observed,rows=rows,
                findings=sorted(findings),patterns=[hit for hit in patterns if hit[1]-hit[0]>=dwell])
