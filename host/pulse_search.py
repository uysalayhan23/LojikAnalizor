"""Bounded-result search for complete observed pulses across recording pages."""
import csv
from event_core import PERIOD_US

MAX_RESULTS = 1000

class ScanCancelled(Exception):
    pass


def search(index, channels, level, minimum_us, maximum_us, limit=MAX_RESULTS,
           cancelled=lambda: False):
    channels = tuple(channels)
    if not channels or len(set(channels)) != len(channels) or any(type(c) is not int or not 1 <= c <= 8 for c in channels):
        raise ValueError('Invalid channels')
    if level not in ('high', 'low', 'both') or any(type(x) is not int for x in (minimum_us, maximum_us, limit)) or not 1 <= minimum_us <= maximum_us <= 600000000 or not 1 <= limit <= MAX_RESULTS:
        raise ValueError('Invalid pulse search bounds')
    hits, count, pages = [], 0, 0
    last = None
    starts = {}
    for page in range(len(index.offsets)):
        if cancelled():
            raise ScanCancelled()
        if index.version == 'LA02':
            last = None
            starts.clear()
        for a, b, state in index.page(page):
            if last is not None:
                if last[1] != a:
                    raise ValueError('Gap or overlap: pulse search refused')
                for ch in channels:
                    mask = 1 << (ch - 1)
                    if not (last[2] ^ state) & mask:
                        continue
                    previous_level = bool(last[2] & mask)
                    if ch in starts:
                        start, start_page = starts[ch]
                        duration = (a - start) * PERIOD_US
                        if minimum_us <= duration <= maximum_us and (level == 'both' or (level == 'high') == previous_level):
                            count += 1
                            if len(hits) < limit:
                                hits.append((ch, int(previous_level), start_page, page, start, a, duration))
                    starts[ch] = (a, page)
            last = (a, b, state)
        pages += 1
    if cancelled():
        raise ScanCancelled()
    # Even an empty recording must still have its original identity.
    with open(index.path, 'rb') as f:
        if index._signature(f) != index.signature:
            raise ValueError('Recording changed during pulse search')
    return {'hits': hits, 'matches': count, 'pages': pages,
            'truncated': count > len(hits), 'version': index.version,
            'terminal': index.terminal, 'observed_terminal': index.observed_terminal,
            'error': index.error}


def export_csv(file, result):
    """Export the retained matches, with explicit provenance and truncation."""
    writer = csv.writer(file, lineterminator='\n')
    writer.writerow(('version', 'terminal', 'observed_terminal', 'prefix_error', 'matches_total', 'retained', 'pages_scanned', 'channel', 'level', 'start_page', 'end_page', 'start_tick', 'end_tick', 'nominal_duration_us'))
    # Do not export arbitrary malformed-record strings into spreadsheet cells.
    meta = (result['version'], result['terminal'], result['observed_terminal'], int(bool(result['error'])), result['matches'], len(result['hits']), result['pages'])
    for ch, state, first, last, a, b, duration in result['hits']:
        writer.writerow(meta + (ch, state, first + 1, last + 1, a, b, duration))
    if not result['hits']:
        writer.writerow(meta + ('',) * 7)
