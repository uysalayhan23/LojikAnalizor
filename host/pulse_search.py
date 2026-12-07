"""Bounded-result search for complete observed pulses across recording pages."""
import csv
import hashlib
from bisect import bisect_left
from event_core import PERIOD_US

MAX_RESULTS = 1000
BIN_UPPER_US = (100, 200, 500, 1000, 2000, 5000, 10000, 100000, 1000000)
BIN_LABELS = ("1-100", "101-200", "201-500", "501-1000", "1001-2000", "2001-5000", "5001-10000", "10001-100000", "100001-1000000", ">1000000")

class ScanCancelled(Exception):
    pass


def fingerprint(index, cancelled):
    """Hash full original bytes (including any invalid suffix), bounded memory."""
    digest = hashlib.sha256()
    with open(index.path, 'rb') as f:
        if index._signature(f) != index.signature:
            raise ValueError('Recording changed during pulse search')
        while True:
            if cancelled():
                raise ScanCancelled()
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
        if index._signature(f) != index.signature:
            raise ValueError('Recording changed during pulse search')
    return digest.hexdigest()


def search(index, channels, level, minimum_us, maximum_us, limit=MAX_RESULTS,
           cancelled=lambda: False, on_hit=None, on_page=None, expected_sha256=None):
    channels = tuple(channels)
    if not channels or len(set(channels)) != len(channels) or any(type(c) is not int or not 1 <= c <= 8 for c in channels):
        raise ValueError('Invalid channels')
    if level not in ('high', 'low', 'both') or any(type(x) is not int for x in (minimum_us, maximum_us, limit)) or not 1 <= minimum_us <= maximum_us <= 600000000 or not 1 <= limit <= MAX_RESULTS:
        raise ValueError('Invalid pulse search bounds')
    source_hash = fingerprint(index, cancelled)
    if expected_sha256 is not None and source_hash != expected_sha256:
        raise ValueError('Recording differs from search snapshot')
    stats = {(ch, state): {'channel': ch, 'level': state, 'count': 0,
                          'min_us': None, 'max_us': None, 'sum_us': 0,
                          'bins': [0] * len(BIN_LABELS)}
             for ch in channels for state in (0, 1)
             if level == 'both' or (level == 'high') == bool(state)}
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
                            group = stats[ch, int(previous_level)]
                            group['count'] += 1
                            group['sum_us'] += duration
                            group['min_us'] = duration if group['min_us'] is None else min(group['min_us'], duration)
                            group['max_us'] = duration if group['max_us'] is None else max(group['max_us'], duration)
                            group['bins'][bisect_left(BIN_UPPER_US, duration)] += 1
                            hit = (ch, int(previous_level), start_page, page, start, a, duration)
                            if on_hit is not None:
                                on_hit(hit)
                            if len(hits) < limit:
                                hits.append(hit)
                    starts[ch] = (a, page)
            last = (a, b, state)
        pages += 1
        if on_page is not None:
            on_page(pages, len(index.offsets), count)
    if cancelled():
        raise ScanCancelled()
    if fingerprint(index, cancelled) != source_hash:
        raise ValueError('Recording content changed during pulse search')
    for group in stats.values():
        group['mean_us'] = group['sum_us'] / group['count'] if group['count'] else None
    return {'hits': hits, 'matches': count, 'pages': pages,
            'truncated': count > len(hits), 'version': index.version,
            'terminal': index.terminal, 'observed_terminal': index.observed_terminal,
            'error': index.error, 'statistics': list(stats.values()),
            'source_sha256': source_hash, 'source_bytes': index.signature[2],
            'channels': channels, 'filter_level': level, 'minimum_us': minimum_us,
            'maximum_us': maximum_us, 'period_us': PERIOD_US, 'limit': limit}


PROVENANCE_COLUMNS = ('source_sha256', 'source_bytes', 'filter_channels', 'filter_level',
                      'filter_min_us', 'filter_max_us', 'nominal_period_us', 'result_limit',
                      'observed_edges_only', 'discontinuous_blocks', 'truncated')


def provenance(result):
    return (result['source_sha256'], result['source_bytes'], ';'.join(map(str, result['channels'])),
            result['filter_level'], result['minimum_us'], result['maximum_us'], result['period_us'],
            result['limit'], 1, int(result['version'] == 'LA02'), int(result['truncated']))


def export_csv(file, result):
    """Export the retained matches, with explicit provenance and truncation."""
    writer = csv.writer(file, lineterminator='\n')
    writer.writerow(('version', 'terminal', 'observed_terminal', 'prefix_error', 'matches_total', 'retained', 'pages_scanned', 'channel', 'level', 'start_page', 'end_page', 'start_tick', 'end_tick', 'nominal_duration_us') + PROVENANCE_COLUMNS)
    # Do not export arbitrary malformed-record strings into spreadsheet cells.
    meta = (result['version'], result['terminal'], result['observed_terminal'], int(bool(result['error'])), result['matches'], len(result['hits']), result['pages'])
    for ch, state, first, last, a, b, duration in result['hits']:
        writer.writerow(meta + (ch, state, first + 1, last + 1, a, b, duration) + provenance(result))
    if not result['hits']:
        writer.writerow(meta + ('',) * 7 + provenance(result))


def export_summary_csv(file, result):
    """All matching pulses summarized, not just the retained detail rows."""
    writer = csv.writer(file, lineterminator='\n')
    writer.writerow(('version', 'terminal', 'observed_terminal', 'prefix_error', 'matches_total',
                     'pages_scanned', 'channel', 'level', 'count', 'min_us', 'max_us',
                     'mean_us', 'sum_us') + BIN_LABELS + PROVENANCE_COLUMNS)
    meta = (result['version'], result['terminal'], result['observed_terminal'],
            int(bool(result['error'])), result['matches'], result['pages'])
    for g in result['statistics']:
        writer.writerow(meta + tuple(g[k] for k in ('channel', 'level', 'count', 'min_us',
                        'max_us', 'mean_us', 'sum_us')) + tuple(g['bins']) + provenance(result))
