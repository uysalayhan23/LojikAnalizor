"""Read-only R23 report inspection; trust actual recorded edges, not JSON claims."""
import hashlib
import os
import stat
from pathlib import Path
from pulse_search import ScanCancelled
from session_index import strict_json
import wave_service as service
import wave_pair_compare as comparison
from wave_pair_report import SCHEMA
import wave_pair_preview as preview

MAX_BYTES = 256 * 1024
FIELDS = {'schema', 'scope', 'reference', 'candidate', 'comparable', 'delta_us', 'delta_definition'}
PAIR_FIELDS = {'source_path', 'source_sha256', 'record_version', 'page_1based',
               'a_tick', 'a_channel_1based', 'a_edge', 'b_tick', 'b_channel_1based',
               'b_edge', 'signed_ticks', 'nominal_us', 'period_us', 'relation', 'label', 'note'}
SCOPE = 'observed nominal snapshot; not physical equivalence, safety, causality or tolerance acceptance'
DEFINITION = 'candidate nominal_us minus reference nominal_us'


def signature(info):
    if not stat.S_ISREG(info.st_mode):
        raise ValueError('Regular file required')
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def read_bytes(path):
    before = signature(os.stat(path))
    if not 0 < before[2] <= MAX_BYTES:
        raise ValueError('Invalid report size')
    with open(path, 'rb') as stream:
        if signature(os.fstat(stream.fileno())) != before:
            raise ValueError('Report changed during read')
        raw = stream.read(MAX_BYTES + 1)
        if len(raw) != before[2] or signature(os.fstat(stream.fileno())) != before:
            raise ValueError('Report changed during read')
    if signature(os.stat(path)) != before:
        raise ValueError('Report changed during read')
    return raw, before


def row_from_evidence(e):
    if type(e) is not dict or set(e) != PAIR_FIELDS:
        raise ValueError('Invalid report measurement fields')
    for key in ('page_1based', 'a_tick', 'b_tick', 'a_channel_1based', 'b_channel_1based',
                'signed_ticks', 'nominal_us', 'period_us'):
        if type(e[key]) is not int:
            raise ValueError('Invalid report integer: ' + key)
    if e['record_version'] not in ('LA02', 'LA03', 'LA04') or any(e[k] not in ('rising', 'falling') for k in ('a_edge', 'b_edge')):
        raise ValueError('Invalid recording version or edge direction')
    if not isinstance(e['source_path'], str) or '\0' in e['source_path']:
        raise ValueError('Invalid source path')
    row = dict(path=e['source_path'], sha256=e['source_sha256'], page=e['page_1based']-1,
               a=e['a_tick'], b=e['b_tick'], ca=e['a_channel_1based']-1, cb=e['b_channel_1based']-1,
               pa=int(e['a_edge']=='rising'), pb=int(e['b_edge']=='rising'), ticks=e['signed_ticks'],
               us=e['nominal_us'], period_us=e['period_us'], kind=e['relation'])
    return service.annotate(row, e['label'], e['note'])


def decode(raw):
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_BYTES:
        raise ValueError('Invalid report size')
    try:
        data = strict_json(raw.decode('utf-8'))
    except (UnicodeError, RecursionError) as exc:
        raise ValueError('Invalid report JSON') from exc
    if type(data) is not dict or set(data) != FIELDS or data['schema'] != SCHEMA or data['scope'] != SCOPE or data['delta_definition'] != DEFINITION:
        raise ValueError('Invalid report schema or scope')
    rows = tuple(row_from_evidence(data[key]) for key in ('reference', 'candidate'))
    if service.measurement(rows[0]) == service.measurement(rows[1]):
        raise ValueError('Report must contain distinct measurements')
    comparable = comparison.physical_key(rows[0]) == comparison.physical_key(rows[1])
    delta = rows[1]['us'] - rows[0]['us'] if comparable else None
    if type(data['comparable']) is not bool or data['comparable'] != comparable or (type(data['delta_us']) is not int if comparable else data['delta_us'] is not None) or data['delta_us'] != delta:
        raise ValueError('Inconsistent report comparison')
    return data, rows


def check_live(result):
    if signature(os.stat(result['path'])) != result['signature']:
        raise ValueError('Report changed during verification')
    comparison.check_live(result['comparison'])


def inspect_report(path, cancelled=lambda: False, *, replacements=(None, None), expected_sha256=None):
    """Apply only explicit per-role temporary paths, preserving original evidence."""
    if type(replacements) not in (tuple, list) or len(replacements) != 2:
        raise ValueError('Two explicit source roles required')
    if cancelled():
        raise ScanCancelled()
    path = str(Path(path).absolute())
    raw, sig = read_bytes(path)
    digest = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise ValueError('Report changed since selection; reopen report')
    data, original_rows = decode(raw)
    mapped = []
    for row, replacement in zip(original_rows, replacements):
        if cancelled():
            raise ScanCancelled()
        if replacement is None:
            mapped.append(row)
        else:
            if not isinstance(replacement, str) or not Path(replacement).is_absolute() or '\0' in replacement:
                raise ValueError('Absolute replacement path required')
            mapped.append(service.check(dict(row, path=str(Path(replacement).resolve()))))
    rows = tuple(mapped)
    if (any(p is not None for p in replacements) and original_rows[0]['path'] != original_rows[1]['path']
            and os.path.normcase(os.path.realpath(rows[0]['path'])) == os.path.normcase(os.path.realpath(rows[1]['path']))):
        raise ValueError('Distinct original paths require distinct replacement paths')
    for role, row in zip(('Reference', 'Candidate'), rows):
        if cancelled():
            raise ScanCancelled()
        try:
            signature(os.stat(row['path']))
        except (OSError, ValueError) as exc:
            raise ValueError(role + ' source unavailable: ' + str(exc)) from exc
    fresh = comparison.compare(*rows, cancelled)
    if any(index.version != data[key]['record_version'] for index, key in zip(fresh['indices'], ('reference', 'candidate'))):
        raise ValueError('Recording version differs from report')
    if fresh['comparable'] != data['comparable'] or fresh['delta_us'] != data['delta_us']:
        raise ValueError('Recomputed comparison differs from report')
    mini_wave = preview.build(fresh, cancelled)
    if read_bytes(path) != (raw, sig):
        raise ValueError('Report changed during verification')
    result = dict(path=path, sha256=digest, signature=sig, data=data, comparison=fresh,
                  original_rows=original_rows, effective_paths=tuple(row['path'] for row in rows),
                  preview=mini_wave)
    check_live(result)
    if cancelled():
        raise ScanCancelled()
    return result


def prepare_navigation(snapshot, role, cancelled=lambda: False):
    """Reverify both sources and the pinned report before restoring one real pair."""
    if type(role) is not int or role not in (0, 1):
        raise ValueError('Select reference or candidate')
    replacements = tuple(path if path != row['path'] else None
                         for row, path in zip(snapshot['original_rows'], snapshot['effective_paths']))
    fresh = inspect_report(snapshot['path'], cancelled, replacements=replacements,
                           expected_sha256=snapshot['sha256'])
    for key in ('original_rows', 'effective_paths', 'data'):
        if fresh[key] != snapshot[key]:
            raise ValueError('Report navigation selection changed')
    row = fresh['comparison']['rows'][role]
    index, segments = service.restore(row, cancelled)
    check_live(fresh)
    if cancelled():
        raise ScanCancelled()
    return fresh, role, index, segments


def prepare_cycle_navigation(snapshot, selection, ordinal, cursors, selected, cancelled=lambda: False):
    """R36: reverify report, both sources, exact R35 selection and actual page edges."""
    import wave_pair_cycle_focus as focus
    from wave_edges import EdgeIndex
    if selection is None or selected is None or len(cursors) != 2 or any(type(t) is not int for t in cursors):
        raise ValueError('Select one complete observed cycle')
    role, channel = selection
    fresh, _, index, segments = prepare_navigation(snapshot, role, cancelled)
    interval = preview.inspect_cycles(fresh['preview'], *cursors)
    verified = focus.focus(fresh['preview'], interval, selection, ordinal)
    if verified is None or verified != selected:
        raise ValueError('Selected cycle changed during verification')
    a, b, c = verified['ticks']
    bit = channel - 1
    edges = EdgeIndex(segments)
    edges.measurement_block(a, c)
    actual = tuple(e for e in edges.choices(a, bit) if a <= e[0] <= c)
    if actual != ((a, 1), (b, 0), (c, 1)):
        raise ValueError('Selected cycle is not three consecutive observed edges')
    row = fresh['comparison']['rows'][role]
    pair = dict(row, a=a, b=c, ca=bit, cb=bit, pa=1, pb=1,
                ticks=c-a, us=verified['total_us'], kind='after')
    pair = service.check(pair)
    check_live(fresh)
    if cancelled():
        raise ScanCancelled()
    return fresh, selection, ordinal, cursors, verified, pair, index, segments


def neighbor_ordinal(interval, selected, step):
    """Only the immediate same-channel cycle sharing the actual rising boundary."""
    if type(step) is not int or step not in (-1, 1) or selected is None:
        return None
    entry = next((ch for ch in interval['panels'][selected['role']]['channels']
                  if ch['channel'] == selected['channel']), None)
    if entry is None:return None
    cycles = entry['cycles']['cycles'];ordinal = selected['ordinal'];target = ordinal+step
    if not 0 <= ordinal < len(cycles) or not 0 <= target < len(cycles):return None
    if cycles[ordinal][:3] != selected['ticks']:return None
    a,b,c = cycles[target][:3]
    if (c != selected['ticks'][0] if step == -1 else a != selected['ticks'][2]):return None
    return target


def neighbor_details(interval, selected):
    """Ordinal/count and directional availability in the existing selected list.

    Do not infer a missing cycle, scan a recording or relax R43's gate.
    """
    if interval is None or selected is None:return None
    entry = next((ch for ch in interval['panels'][selected['role']]['channels']
                  if ch['channel'] == selected['channel']), None)
    if entry is None:return None
    cycles = entry['cycles']['cycles'];ordinal = selected['ordinal']
    if not 0 <= ordinal < len(cycles) or cycles[ordinal][:3] != selected['ticks']:return None
    reasons = tuple('available' if neighbor_ordinal(interval, selected, step) is not None
                    else 'first' if ordinal+step < 0
                    else 'last' if ordinal+step >= len(cycles)
                    else 'gap' for step in (-1,1))
    return ordinal+1, len(cycles), reasons


def prepare_neighbor_navigation(snapshot, selection, cursors, current, step, target, cancelled=lambda: False):
    """R43 explicitly reuses R36's full report/two-source SHA and real edge gate."""
    import wave_pair_cycle_focus as focus
    value = prepare_cycle_navigation(snapshot, selection, target['ordinal'], cursors, target, cancelled)
    fresh = value[0]
    interval = preview.inspect_cycles(fresh['preview'], *cursors)
    if (focus.focus(fresh['preview'], interval, selection, current['ordinal']) != current
            or neighbor_ordinal(interval, current, step) != target['ordinal']):
        raise ValueError('Adjacent cycle context changed')
    check_live(fresh)
    if cancelled():raise ScanCancelled()
    return value
