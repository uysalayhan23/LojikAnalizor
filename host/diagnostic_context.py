"""Observed multi-channel context around a verified decoder anchor."""
from bisect import bisect_right
from event_core import PERIOD_US
from pulse_search import fingerprint, ScanCancelled


def inspect(index, page, tick, radius, expected_sha256, cancelled=lambda: False):
    if type(page) is not int or not 0 <= page < len(index.offsets):
        raise ValueError('Invalid anchor page')
    if type(tick) is not int or type(radius) is not int or not 1 <= radius <= 10000:
        raise ValueError('Invalid anchor or context radius (1..10000 ticks)')
    if fingerprint(index,cancelled) != expected_sha256:
        raise ValueError('Recording differs from context snapshot')
    anchor = index.page(page)
    if not any(a <= tick < b for a,b,v in anchor):
        raise ValueError('Anchor outside observed page')
    lo, hi = tick-radius, tick+radius+1
    local = index.version == 'LA02'
    first = page if local else max(0,bisect_right(index.offsets,lo,key=lambda x:x[1].tick)-1)
    last = page+1 if local else len(index.offsets)
    rows = [dict(channel=c+1,level=None,rising=0,falling=0,before=None,after=None) for c in range(8)]
    previous = observed_lo = observed_hi = None
    for p in range(first,last):
        if cancelled():raise ScanCancelled()
        chunk=index.page(p)
        if chunk[0][0] >= hi:break
        for a,b,state in chunk:
            if cancelled():raise ScanCancelled()
            if b<=lo:continue
            if a>=hi:break
            left,right=max(a,lo),min(b,hi)
            if observed_lo is None:observed_lo=left
            if observed_hi is not None and left!=observed_hi:raise ValueError('Gap in context')
            if previous is not None:
                for c,row in enumerate(rows):
                    if (previous^state)&(1<<c):
                        edge='rising' if state&(1<<c) else 'falling'
                        row[edge]+=1
                        # Nearest edge on each side, coincident edge belongs to after.
                        if a<tick:row['before']=(a-tick,edge)
                        elif row['after'] is None:row['after']=(a-tick,edge)
            if a<=tick<b:
                for c,row in enumerate(rows):row['level']=(state>>c)&1
            previous,observed_hi=state,right
        if observed_hi==hi:break
    if any(r['level'] is None for r in rows):raise ValueError('Anchor not observed')
    if fingerprint(index,cancelled)!=expected_sha256:raise ValueError('Recording changed during context')
    if cancelled():raise ScanCancelled()
    return dict(page=page,tick=tick,radius=radius,period_us=PERIOD_US,lo=observed_lo,hi=observed_hi,
                clipped_before=observed_lo>lo,clipped_after=observed_hi<hi,local=local,rows=rows)
