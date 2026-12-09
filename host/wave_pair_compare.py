"""Two explicitly selected saved observations; no automatic limits or causality."""
from pulse_search import fingerprint, ScanCancelled
import wave_bookmarks as memory
import wave_service as service


def physical_key(row):
    r = service.measurement(row)
    return tuple(r[k] for k in ('ca', 'pa', 'cb', 'pb', 'period_us'))


def check_live(result):
    """Cheap final signature guard before UI publication; not a live monitor."""
    for index in result['indices']:
        memory.live(index)


def compare(reference, candidate, cancelled=lambda: False):
    """Verify both actual recorded pairs, then compute candidate minus reference.

    Labels/notes do not establish physical equivalence. Different ordered
    channels, edge polarities or nominal periods have no comparison delta.
    The source identities remain separate even for byte-identical recordings.
    """
    rows = tuple(service.check(r) for r in (reference, candidate))
    if service.measurement(rows[0]) == service.measurement(rows[1]):
        raise ValueError('Select two distinct saved measurements')
    if cancelled():
        raise ScanCancelled()
    indices = tuple(service.restore(r, cancelled)[0] for r in rows)
    for row, index in zip(rows, indices):
        if fingerprint(index, cancelled) != row['sha256']:
            raise ValueError('Recording changed during comparison')
    if cancelled():
        raise ScanCancelled()
    comparable = physical_key(rows[0]) == physical_key(rows[1])
    result = dict(rows=rows, indices=indices, comparable=comparable,
                  delta_us=rows[1]['us'] - rows[0]['us'] if comparable else None)
    check_live(result)
    return result
