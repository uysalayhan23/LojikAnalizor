"""Verified UART result slices and exclusive full CSV publication."""
import csv
import os
import tempfile
from pathlib import Path
from uart_scan import scan, MAX_ROWS
from pulse_search import ScanCancelled


def page_count(snapshot, group):
    if group not in ('rows', 'issues'):
        raise ValueError('Invalid group')
    total = snapshot['matches' if group == 'rows' else 'issue_count']
    size = snapshot['limit']
    if type(total) is not int or total < 0 or type(size) is not int or not 1 <= size <= MAX_ROWS:
        raise ValueError('Invalid snapshot bounds')
    return max(1, (total+size-1)//size)


def rescan(index, snapshot, row, issue, cancelled, progress):
    counts = [0, 0]
    def emit(n, callback, item):
        if cancelled():
            raise ScanCancelled()
        callback(counts[n], item)
        counts[n] += 1
    fresh = scan(index, snapshot['ch'], snapshot['baud'], snapshot['value'],
                 snapshot['limit'], cancelled, progress,
                 on_row=lambda item: emit(0,row,item), on_issue=lambda item: emit(1,issue,item),
                 expected_sha256=snapshot['source_sha256'])
    if cancelled():
        raise ScanCancelled()
    if fresh != snapshot or counts != [snapshot['matches'], snapshot['issue_count']]:
        raise ValueError('Result differs from UART snapshot')
    return tuple(counts)


def result_pages(index, snapshot, row_page, issue_page, cancelled=lambda: False, progress=lambda *a: None):
    size = snapshot['limit']; selected = [[], []]; ranges = []
    for group, page, key in (('rows',row_page,'matches'),('issues',issue_page,'issue_count')):
        if type(page) is not int or not 1 <= page <= page_count(snapshot,group):
            raise ValueError('Invalid result page')
        ranges.append(((page-1)*size,min(page*size,snapshot[key])))
    def collect(n, ordinal, item):
        if ranges[n][0] <= ordinal < ranges[n][1]:
            selected[n].append(item)
    rescan(index,snapshot,lambda i,x:collect(0,i,x),lambda i,x:collect(1,i,x),cancelled,progress)
    return tuple(selected)


FIELDS = ('source_sha256','source_bytes','version','terminal','observed_terminal','prefix_error',
          'discontinuous','pages','baud','value','period_us','complete','matches','issue_count','limit')


def export_all(index, snapshot, destination, cancelled=lambda: False, progress=lambda *a: None):
    """All filtered frames and all warnings, not unobserved capture data."""
    dest = Path(destination).absolute()
    if os.path.lexists(dest):
        raise FileExistsError(dest)
    if cancelled():
        raise ScanCancelled()
    fd,name = tempfile.mkstemp(prefix='.la-uart-',suffix='.partial',dir=dest.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8-sig',newline='') as file:
            writer = csv.writer(file,lineterminator='\n')
            writer.writerow(FIELDS+('channel','format','type','ordinal','page','start_tick','byte_decimal','byte_hex','stop_sample_page','stop_sample_tick','issue'))
            meta = tuple(snapshot[k] for k in FIELDS)+(snapshot['ch']+1,'8N1')
            def row(i,x):
                writer.writerow(meta+('frame',i+1,x['page']+1,x['tick'],x['byte'],f"0x{x['byte']:02X}",x['stop_page']+1,x['stop_tick'],''))
            def issue(i,x):
                page,tick,msg=x
                writer.writerow(meta+('issue',i+1,page+1,tick,'','','','',msg))
            counts=rescan(index,snapshot,row,issue,cancelled,progress)
            if not any(counts):
                writer.writerow(meta+('empty',)+('',)*8)
            file.flush();os.fsync(file.fileno())
        if cancelled():
            raise ScanCancelled()
        os.link(name,dest)
    finally:
        os.unlink(name)
    return counts
