"""Independent R23 service report, revalidated at publication; no import format."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
from pulse_search import fingerprint, ScanCancelled
import wave_pair_compare as comparison

SCHEMA = 'LA43-R23/1'


def report(snapshot, destination, cancelled=lambda: False):
    """Export precisely the selected R22 snapshot without replacing any file."""
    dest = Path(destination).absolute()
    if os.path.lexists(dest):
        raise FileExistsError(dest)
    fresh = comparison.compare(*snapshot['rows'], cancelled)
    for key in ('rows', 'comparable', 'delta_us'):
        if fresh[key] != snapshot[key]:
            raise ValueError('Comparison differs from verified snapshot')
    def evidence(row, index):
        return dict(source_path=row['path'], source_sha256=row['sha256'],
                    record_version=index.version, page_1based=row['page']+1,
                    a_tick=row['a'], a_channel_1based=row['ca']+1,
                    a_edge='rising' if row['pa'] else 'falling',
                    b_tick=row['b'], b_channel_1based=row['cb']+1,
                    b_edge='rising' if row['pb'] else 'falling',
                    signed_ticks=row['ticks'], nominal_us=row['us'],
                    period_us=row['period_us'], relation=row['kind'],
                    label=row.get('label', ''), note=row.get('note', ''))
    data = dict(schema=SCHEMA, scope='observed nominal snapshot; not physical equivalence, safety, causality or tolerance acceptance',
                reference=evidence(fresh['rows'][0], fresh['indices'][0]),
                candidate=evidence(fresh['rows'][1], fresh['indices'][1]),
                comparable=fresh['comparable'], delta_us=fresh['delta_us'],
                delta_definition='candidate nominal_us minus reference nominal_us')
    raw = (json.dumps(data, ensure_ascii=True, sort_keys=True, indent=2)+'\n').encode('utf-8')
    fd, name = tempfile.mkstemp(prefix='.la-pair-report-', suffix='.partial', dir=dest.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())
        for row, index in zip(fresh['rows'], fresh['indices']):
            if fingerprint(index, cancelled) != row['sha256']:
                raise ValueError('Recording changed before report publication')
        comparison.check_live(fresh)
        if cancelled():
            raise ScanCancelled()
        os.link(name, dest)
        return str(dest), hashlib.sha256(raw).hexdigest()
    finally:
        os.unlink(name)
