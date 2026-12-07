"""Publish every matching observed pulse without retaining the full result list."""
import csv
import os
import tempfile
from pathlib import Path
from pulse_search import search, provenance, PROVENANCE_COLUMNS, ScanCancelled


def export_all(index, snapshot, destination, cancelled=lambda: False,
               progress=lambda done, total, count: None):
    """Rescan the saved filter, verify the snapshot, then publish without overwrite.

    A same-directory temporary file is never a completed CSV. Hard-link publication
    is atomic and exclusive on supporting filesystems; unsupported filesystems fail
    closed. This is not a power-loss durability or hostile-writer guarantee.
    """
    dest = Path(destination).absolute()
    if os.path.lexists(dest):
        raise FileExistsError(dest)
    if cancelled():
        raise ScanCancelled()
    total = snapshot['matches']
    meta = (snapshot['version'], snapshot['terminal'], snapshot['observed_terminal'],
            int(bool(snapshot['error'])), total, total, snapshot['pages'])
    # Full output is not truncated; the original on-screen retention limit is separate.
    prov = provenance(dict(snapshot, truncated=False))
    header = ('version', 'terminal', 'observed_terminal', 'prefix_error', 'matches_total',
              'retained', 'pages_scanned', 'channel', 'level', 'start_page', 'end_page',
              'start_tick', 'end_tick', 'nominal_duration_us') + PROVENANCE_COLUMNS + ('export_mode',)
    fd, name = tempfile.mkstemp(prefix='.la-pulse-', suffix='.partial', dir=dest.parent)
    count = 0
    try:
        with os.fdopen(fd, 'w', encoding='utf-8-sig', newline='') as file:
            writer = csv.writer(file, lineterminator='\n')
            writer.writerow(header)
            def hit(row):
                nonlocal count
                if cancelled():
                    raise ScanCancelled()
                ch, state, first, last, a, b, duration = row
                writer.writerow(meta + (ch, state, first+1, last+1, a, b, duration) + prov + ('all_matches',))
                count += 1
            fresh = search(index, snapshot['channels'], snapshot['filter_level'],
                           snapshot['minimum_us'], snapshot['maximum_us'],
                           limit=snapshot['limit'], cancelled=cancelled, on_hit=hit,
                           on_page=progress, expected_sha256=snapshot['source_sha256'])
            if fresh != snapshot or count != total:
                raise ValueError('Export differs from search snapshot')
            if not count:
                writer.writerow(meta + ('',)*7 + prov + ('all_matches',))
            file.flush()
            os.fsync(file.fileno())
        if cancelled():
            raise ScanCancelled()
        # Unlike replace/rename on POSIX, link cannot overwrite a racing destination.
        os.link(name, dest)
    finally:
        os.unlink(name)
    return count
