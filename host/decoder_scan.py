"""Whole-record SPI/I2C search over bounded observed transactions."""
from bisect import bisect_right
import csv
import json
from protocol_core import channels, spi, i2c
from pulse_search import fingerprint, ScanCancelled
from event_core import PERIOD_US

MAX_SEGMENTS = 4096
MAX_ROWS = 1000


def scan(index, kind, chs, mode=0, lsb=False, query='all', value=None,
         limit=MAX_ROWS, cancelled=lambda: False, progress=lambda *args: None,
         on_row=None, on_issue=None, expected_sha256=None):
    chs = tuple(chs)
    channels(*chs)
    if kind not in ('SPI', 'I2C') or len(chs) not in ((3, 4) if kind == 'SPI' else (2,)):
        raise ValueError('Invalid protocol/channel configuration')
    if type(mode) is not int or not 0 <= mode <= 3 or type(lsb) is not bool:
        raise ValueError('Invalid SPI settings')
    if query not in ('all', 'byte', 'address', 'nack') or (kind != 'I2C' and query in ('address', 'nack')):
        raise ValueError('Invalid search type')
    if query in ('byte', 'address'):
        if type(value) is not int or not 0 <= value <= (127 if query == 'address' else 255):
            raise ValueError('Invalid search value')
    elif value is not None:
        raise ValueError('Unexpected search value')
    if type(limit) is not int or not 1 <= limit <= MAX_ROWS:
        raise ValueError('Invalid result limit')
    source = fingerprint(index, cancelled)
    if expected_sha256 is not None and source != expected_sha256:
        raise ValueError('Recording differs from decoder snapshot')
    mask = sum(1 << c for c in chs)
    rows, issues = [], []
    complete = matches = issue_count = 0
    prev = None
    active = False
    buf = []
    overflow = False
    overflow_tick = None
    start = start_page = None

    def warn(tick, message, page):
        nonlocal issue_count
        issue_count += 1
        item = (page, tick, message)
        if on_issue is not None:
            on_issue(item)
        if len(issues) < limit:
            issues.append(item)

    def add(seg):
        nonlocal overflow, overflow_tick
        if overflow:
            return
        if buf and buf[-1][2] == seg[2]:
            buf[-1] = (buf[-1][0], seg[1], seg[2])
        elif len(buf) == MAX_SEGMENTS:
            overflow = True
            overflow_tick = seg[0]
            buf.clear()
        else:
            buf.append(seg)

    def issue_page(tick):
        # LA02 ticks are local to the independent block, never globally sorted.
        if index.version == 'LA02':
            return start_page
        return bisect_right(index.offsets, tick, key=lambda entry: entry[1].tick) - 1

    def finish(restart_tick=None, end_tick=None, end_page=None):
        nonlocal complete, matches, active
        if not active:
            return
        active = False
        if overflow:
            warn(overflow_tick, 'Transaction exceeds observed segment limit', issue_page(overflow_tick))
            return
        if kind == 'SPI':
            decoded, problems = spi(buf, *chs[:3], mode, lsb, chs[3] if len(chs) == 4 else None, diagnostic_ticks=True)
        else:
            decoded, problems = i2c(buf, *chs, diagnostic_ticks=True)
        for tick, message in problems:
            # Closing a bounded window on repeated START intentionally opens the next
            # transaction. It will be decoded separately from that observed edge.
            if restart_tick is not None and (tick, message) == (restart_tick, 'truncated I2C transaction'):
                continue
            warn(tick, message, issue_page(tick))
        for row in decoded:
            if end_tick is None or end_page is None:
                raise ValueError('Decoded transaction lacks observed end')
            complete += 1
            payload = row['mosi'] + (row['miso'] or []) if kind == 'SPI' else [v for v, ack in row['data']]
            selected = (query == 'all' or (query == 'byte' and value in payload)
                        or (query == 'address' and row['address'] == value)
                        or (query == 'nack' and (not row['address_ack'] or any(not ack for v, ack in row['data']))))
            if selected:
                matches += 1
                item = dict(row, page=start_page, end_tick=end_tick, end_page=end_page,
                            duration_us=(end_tick-row['tick'])*PERIOD_US)
                if on_row is not None:
                    on_row(item)
                if len(rows) < limit:
                    rows.append(item)

    for page in range(len(index.offsets)):
        if cancelled():
            raise ScanCancelled()
        if index.version == 'LA02':
            finish()
            prev = None
        for a, b, state in index.page(page):
            if cancelled():
                raise ScanCancelled()
            seg = (a, b, state & mask)
            if prev is None:
                if kind == 'SPI' and not state & (1 << chs[2]):
                    warn(a, 'unobserved SPI select start', page)
                elif kind == 'I2C' and state & mask != mask:
                    warn(a, 'unobserved I2C start or non-idle bus', page)
            else:
                if prev[1] != a:
                    raise ValueError('Gap or overlap in recording')
                old, new = prev[2], seg[2]
                if kind == 'SPI':
                    bit = 1 << chs[2]
                    begin, end = bool(old & bit and not new & bit), bool(not old & bit and new & bit)
                else:
                    clock, data = (1 << c for c in chs)
                    edge = bool(old & clock and new & clock and (old ^ new) & data)
                    begin, end = edge and not new & data, edge and bool(new & data)
                if active:
                    add(seg)
                    if end or begin:
                        finish(a if kind == 'I2C' and begin else None, a, page)
                if begin:
                    active, overflow = True, False
                    start, start_page = a, page
                    buf = [prev, seg]
            prev = seg
        progress(page + 1, len(index.offsets), matches)
    finish()
    if fingerprint(index, cancelled) != source or cancelled():
        if cancelled():
            raise ScanCancelled()
        raise ValueError('Recording changed during decoder scan')
    return dict(kind=kind, channels=chs, mode=mode, lsb=lsb, query=query, value=value,
                source_sha256=source, source_bytes=index.signature[2], version=index.version,
                terminal=index.terminal, observed_terminal=index.observed_terminal,
                prefix_error=bool(index.error), discontinuous=index.version == 'LA02',
                pages=len(index.offsets), complete=complete, matches=matches,
                issue_count=issue_count, rows=rows, issues=issues, limit=limit)


REPORT_FIELDS = ('source_sha256', 'source_bytes', 'version', 'terminal', 'observed_terminal',
                 'prefix_error', 'discontinuous', 'pages', 'kind', 'mode', 'lsb', 'query',
                 'value', 'complete', 'matches', 'issue_count', 'limit')
REPORT_HEADER = REPORT_FIELDS + ('channels_1based', 'period_us', 'retained_matches', 'retained_issues',
                                 'type', 'page', 'tick', 'nominal_us', 'decoded_json', 'issue',
                                 'end_page', 'end_tick', 'duration_us', 'export_mode',
                                 'segment_limit', 'exported_matches', 'exported_issues')


class ReportWriter:
    def __init__(self, file, result, full=False):
        self.writer = csv.writer(file, lineterminator='\n')
        self.writer.writerow(REPORT_HEADER)
        self.meta = tuple(result[k] for k in REPORT_FIELDS) + (';'.join(str(c+1) for c in result['channels']),
                    PERIOD_US, len(result['rows']), len(result['issues']))
        self.tail = ('all_matches' if full else 'retained', MAX_SEGMENTS,
                     result['matches'] if full else len(result['rows']),
                     result['issue_count'] if full else len(result['issues']))

    def row(self, row):
        self.writer.writerow(self.meta + ('transaction', row['page']+1, row['tick'], row['tick']*PERIOD_US,
                              json.dumps(row, sort_keys=True), '', row['end_page']+1, row['end_tick'],
                              row['duration_us']) + self.tail)

    def issue(self, item):
        page, tick, message = item
        self.writer.writerow(self.meta + ('issue', page+1, tick, tick*PERIOD_US, '', message, '', '', '') + self.tail)

    def empty(self):
        self.writer.writerow(self.meta + ('empty', '', '', '', '', '', '', '', '') + self.tail)


def export_csv(file, result):
    """Retained matching transactions and diagnostic rows."""
    report = ReportWriter(file, result)
    for row in result['rows']:
        report.row(row)
    for item in result['issues']:
        report.issue(item)
    if not result['rows'] and not result['issues']:
        report.empty()
