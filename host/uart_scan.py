"""Recording-wide conservative UART 8N1, with bounded interval state."""
from protocol_core import channels
from pulse_search import fingerprint, ScanCancelled
from event_core import PERIOD_US

MAX_ROWS = 1000


def scan(index, ch=0, baud=300, value=None, limit=MAX_ROWS,
         cancelled=lambda: False, progress=lambda *args: None, on_row=None, on_issue=None, expected_sha256=None):
    channels(ch)
    if type(baud) is not int or not 1 <= baud <= 600:
        raise ValueError('UART limit: 1..600 baud')
    if value is not None and (type(value) is not int or not 0 <= value <= 255):
        raise ValueError('Invalid UART byte')
    if type(limit) is not int or not 1 <= limit <= MAX_ROWS:
        raise ValueError('Invalid result limit')
    source = fingerprint(index, cancelled)
    if expected_sha256 is not None and source != expected_sha256:
        raise ValueError("Recording differs from UART snapshot")
    bit = 10000 / baud
    rows, issues = [], []
    complete = matches = issue_count = 0
    prev = high_since = next_start = pending = None

    def warn(page, tick, message):
        nonlocal issue_count
        issue_count += 1
        item = (page, tick, message)
        if on_issue is not None:
            on_issue(item)
        if len(issues) < limit:
            issues.append(item)

    def finish_block():
        nonlocal pending, prev, high_since, next_start
        if pending is not None:
            warn(pending['page'], pending['tick'], 'truncated UART frame')
        pending = prev = high_since = next_start = None

    for page in range(len(index.offsets)):
        if cancelled():
            raise ScanCancelled()
        if index.version == 'LA02':
            finish_block()
        for a, b, state in index.page(page):
            if cancelled():
                raise ScanCancelled()
            level = (state >> ch) & 1
            if prev is None:
                high_since = a if level else None
                next_start = a
            else:
                if prev[0] != a:
                    raise ValueError('Gap or overlap in recording')
                if level != prev[1]:
                    if level:
                        high_since = a
                    else:
                        idle = high_since is not None and a-high_since >= bit-1
                        high_since = None
                        if a >= next_start and idle:
                            if pending is not None:
                                raise ValueError('Overlapping UART candidate')
                            pending = dict(page=page, tick=a, values=[], stop_page=None)
                            next_start = a+10*bit-1
            if pending is not None:
                start = pending['tick']
                values = pending['values']
                while len(values) < 10:
                    sample = start+(len(values)+.5)*bit
                    if sample >= b:
                        break
                    if sample < a:
                        raise ValueError('Unobserved UART sample')
                    values.append(level)
                    if len(values) == 10:
                        pending['stop_page'] = page
                        pending['stop_tick'] = int(sample)
                # Same one-tick tolerance and center tests as protocol_core.uart.
                if start+10*bit <= b+1:
                    if len(values) != 10:
                        raise ValueError('Unobserved UART frame')
                    if values[0] or not values[9]:
                        warn(pending['page'], start, 'UART framing error')
                    else:
                        complete += 1
                        byte = sum(v << i for i,v in enumerate(values[1:9]))
                        if value is None or byte == value:
                            matches += 1
                            item = dict(tick=start, page=pending['page'], byte=byte,
                                        stop_tick=pending['stop_tick'], stop_page=pending['stop_page'])
                            if on_row is not None:
                                on_row(item)
                            if len(rows) < limit:
                                rows.append(item)
                    pending = None
            prev = (b, level)
        progress(page+1, len(index.offsets), matches)
    finish_block()
    if fingerprint(index, cancelled) != source:
        raise ValueError('Recording content changed during UART scan')
    if cancelled():
        raise ScanCancelled()
    return dict(ch=ch, baud=baud, value=value, period_us=PERIOD_US, limit=limit,
                version=index.version, terminal=index.terminal, observed_terminal=index.observed_terminal,
                prefix_error=bool(index.error), discontinuous=index.version=='LA02', pages=len(index.offsets),
                source_sha256=source, source_bytes=index.signature[2], complete=complete,
                matches=matches, issue_count=issue_count, rows=rows, issues=issues)
