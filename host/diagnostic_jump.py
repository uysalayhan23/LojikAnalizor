"""Verified, explicitly staged navigation from diagnosis to LA05 Workbench."""
from dataclasses import dataclass
from pathlib import Path
from session_index import SessionIndex
from pulse_search import fingerprint, ScanCancelled


@dataclass(frozen=True)
class Jump:
    path: str
    sha256: str
    page: int
    tick: int
    mask: int
    state: int
    occurrence: int
    ordinal: int
    endpoint: str


def ticket(path, result, row, endpoint, occurrence):
    if endpoint not in ('first','last'):raise ValueError('Invalid endpoint')
    page,tick=row[endpoint]
    return Jump(str(Path(path).resolve()),result['source_sha256'],page,tick,result['mask'],
                row['state'],occurrence,row['ordinal'],endpoint)


def prepare(jump,cancelled=lambda:False):
    if cancelled():raise ScanCancelled()
    index=SessionIndex(jump.path)
    if fingerprint(index,cancelled)!=jump.sha256:raise ValueError('Recording differs from diagnostic snapshot')
    if not 0<=jump.page<len(index.offsets):raise ValueError('Observed page unavailable')
    segments=index.page(jump.page)
    if not any(a<=jump.tick<b and raw&jump.mask==jump.state for a,b,raw in segments):
        raise ValueError('Observed sample unavailable')
    if fingerprint(index,cancelled)!=jump.sha256:raise ValueError('Recording changed during navigation')
    if cancelled():raise ScanCancelled()
    return index,segments


def receiver(window):
    """Find only the owning Workbench, never a global or unrelated window."""
    while window is not None:
        callback=getattr(window,'stage_diagnostic_jump',None)
        if callable(callback):return callback
        window=getattr(window,'master',None)
    return None
