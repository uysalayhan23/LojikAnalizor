"""Full matched SPI/I2C report with exclusive atomic publication."""
import os
import tempfile
from pathlib import Path
from decoder_scan import scan, ReportWriter
from pulse_search import ScanCancelled


def export_all(index, snapshot, destination, cancelled=lambda: False,
               progress=lambda *args: None):
    """Stream matched transactions and issues; verify before publishing.

    Same-directory hard link requires filesystem support. No unsafe fallback.
    Cancellation is cooperative before publication; crash may leave .partial.
    Not a physical authenticity or power-loss durability guarantee.
    """
    dest = Path(destination).absolute()
    if os.path.lexists(dest):
        raise FileExistsError(dest)
    if cancelled():
        raise ScanCancelled()
    fd, name = tempfile.mkstemp(prefix='.la-decoder-', suffix='.partial', dir=dest.parent)
    matches = issues = 0
    try:
        with os.fdopen(fd, 'w', encoding='utf-8-sig', newline='') as file:
            report = ReportWriter(file, snapshot, full=True)
            def row(item):
                nonlocal matches
                if cancelled():
                    raise ScanCancelled()
                report.row(item)
                matches += 1
            def issue(item):
                nonlocal issues
                if cancelled():
                    raise ScanCancelled()
                report.issue(item)
                issues += 1
            fresh = scan(index, snapshot['kind'], snapshot['channels'], snapshot['mode'],
                         snapshot['lsb'], snapshot['query'], snapshot['value'],
                         limit=snapshot['limit'], cancelled=cancelled, progress=progress,
                         on_row=row, on_issue=issue, expected_sha256=snapshot['source_sha256'])
            if fresh != snapshot or (matches, issues) != (snapshot['matches'], snapshot['issue_count']):
                raise ValueError('Export differs from decoder snapshot')
            if not matches and not issues:
                report.empty()
            file.flush()
            os.fsync(file.fileno())
        if cancelled():
            raise ScanCancelled()
        os.link(name, dest)
    finally:
        os.unlink(name)
    return matches, issues
