"""Measurements on a single contiguous observed window, in nominal device ticks."""
from event_core import PERIOD_US

def validate(segments):
    last=None
    for a,b,s in segments:
        if not (type(a) is type(b) is type(s) is int and 0<=a<b and 0<=s<=255):
            raise ValueError("Invalid interval")
        if last is not None and a!=last:
            raise ValueError("Gap or overlap: measurement refused")
        last=b

def edges(segments,channel):
    if not 0<=channel<8:raise ValueError("Invalid channel")
    validate(segments)
    return [(b[0],(b[2]>>channel)&1) for a,b in zip(segments,segments[1:])
            if ((a[2]^b[2])>>channel)&1]

def metrics(segments,channel,left,right):
    validate(segments)
    if not segments or not segments[0][0]<=left<right<=segments[-1][1]:
        raise ValueError("Cursor outside observed data")
    es=[(t,s) for t,s in edges(segments,channel) if left<=t<=right]
    rises=[t for t,s in es if s]
    high=[];low=[]
    for (a,s),(b,_) in zip(es,es[1:]):
        (high if s else low).append((b-a)*PERIOD_US)
    period=None;duty=None
    if len(rises)>=2:
        start,end=rises[0],rises[-1]
        period=(end-start)*PERIOD_US/(len(rises)-1)
        active=sum(max(0,min(b,end)-max(a,start)) for a,b,s in segments if s&(1<<channel))
        duty=100*active/(end-start)
    return {"edges":len(es),"period_us":period,"frequency_hz":1e6/period if period else None,
            "duty_pct":duty,"high_us":high,"low_us":low,"delta_us":(right-left)*PERIOD_US}

def first_delay(segments,source,target,left,right,rising=True):
    validate(segments)
    if not segments or not segments[0][0]<=left<right<=segments[-1][1]:
        raise ValueError("Cursor outside observed data")
    polarity=int(rising)
    a=next((t for t,s in edges(segments,source) if left<=t<=right and s==polarity),None)
    if a is None:return None
    b=next((t for t,s in edges(segments,target) if a<=t<=right and s==polarity),None)
    return None if b is None else (b-a)*PERIOD_US
