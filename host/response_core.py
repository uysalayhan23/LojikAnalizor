"""Observed two-channel response timing, not causal attribution."""
from event_core import PERIOD_US
from protocol_core import channels
from pulse_search import fingerprint, ScanCancelled

MAX_ROWS = 1000
MAX_TICKS = 10000000


def scan(index, trigger=0, response=1, trigger_rise=True, response_rise=True,
         window=100, limit=MAX_ROWS, cancelled=lambda: False, progress=lambda *a: None):
    channels(trigger, response)
    if type(trigger_rise) is not bool or type(response_rise) is not bool:
        raise ValueError('Invalid edge polarity')
    if type(window) is not int or not 1 <= window <= MAX_TICKS:
        raise ValueError('Invalid response window')
    if type(limit) is not int or not 1 <= limit <= MAX_ROWS:
        raise ValueError('Invalid result limit')
    sha = fingerprint(index, cancelled)
    counts = dict(paired=0, missing=0, censored=0, overlap=0)
    rows, histogram = [], [0]*10
    minimum = maximum = None
    total = simultaneous = unmatched = 0
    pending = blocked_until = prev = None

    def emit(anchor, status, target=None):
        nonlocal minimum, maximum, total, simultaneous
        counts[status] += 1
        delay = None
        if target is not None:
            delay = target[1]-anchor[1]
            minimum = delay if minimum is None else min(minimum, delay)
            maximum = delay if maximum is None else max(maximum, delay)
            total += delay
            simultaneous += delay == 0
            histogram[min(9, delay*10//(window+1))] += 1
        if len(rows)<limit:
            rows.append(dict(page=anchor[0],tick=anchor[1],status=status,
                             response_page=target[0] if target else None,
                             response_tick=target[1] if target else None,delay_ticks=delay))

    def finish_block():
        nonlocal pending, blocked_until, prev
        if pending is not None:
            # Last observed integer sample is end-1, never the terminal tick.
            emit(pending,'missing' if prev[0]-1 >= pending[1]+window else 'censored')
        pending = blocked_until = prev = None

    for page in range(len(index.offsets)):
        if cancelled():raise ScanCancelled()
        if index.version=='LA02':finish_block()
        for a,b,state in index.page(page):
            if cancelled():raise ScanCancelled()
            if prev is not None:
                if prev[0]!=a:raise ValueError('Gap or overlap in response recording')
                if pending is not None and a>pending[1]+window:
                    emit(pending,'missing');pending=None
                if blocked_until is not None and a>blocked_until:blocked_until=None
                changed=prev[1]^state
                trig=bool(changed&(1<<trigger)) and bool(state&(1<<trigger))==trigger_rise
                resp=bool(changed&(1<<response)) and bool(state&(1<<response))==response_rise
                anchor=(page,a)
                # Overlap takes precedence even when response occurs at the same tick.
                if trig:
                    if pending is not None or blocked_until is not None:
                        if pending is not None:emit(pending,'overlap');pending=None
                        emit(anchor,'overlap');blocked_until=a+window
                    else:pending=anchor
                if resp:
                    if pending is not None:
                        emit(pending,'paired',anchor);pending=None
                    else:unmatched+=1
            prev=(b,state)
        progress(page+1,len(index.offsets),sum(counts.values()))
    finish_block()
    if fingerprint(index,cancelled)!=sha:raise ValueError('Recording changed during response scan')
    if cancelled():raise ScanCancelled()
    return dict(trigger=trigger,response=response,trigger_rise=trigger_rise,response_rise=response_rise,
                window=window,period_us=PERIOD_US,source_sha256=sha,version=index.version,
                terminal=index.terminal,observed_terminal=index.observed_terminal,prefix_error=bool(index.error),
                counts=counts,simultaneous=simultaneous,unmatched=unmatched,rows=rows,
                min_ticks=minimum,max_ticks=maximum,sum_ticks=total,
                mean_ticks=total/counts['paired'] if counts['paired'] else None,histogram=histogram,
                bin_ranges=[((i*(window+1)+9)//10,((i+1)*(window+1)+9)//10-1) for i in range(10)])
