"""Independent bounded pages of the last verified protocol search."""
from decoder_scan import MAX_ROWS, scan
from pulse_search import ScanCancelled


def page_count(snapshot, group):
    if group not in ('rows', 'issues'):
        raise ValueError('Invalid result group')
    total = snapshot['matches' if group == 'rows' else 'issue_count']
    size = snapshot['limit']
    if type(total) is not int or total < 0 or type(size) is not int or not 1 <= size <= MAX_ROWS:
        raise ValueError('Invalid snapshot bounds')
    return max(1, (total + size - 1) // size)


def result_pages(index, snapshot, row_page, issue_page, cancelled=lambda: False,
                 progress=lambda *args: None):
    """Collect only two requested ordinal slices; verify entire saved snapshot."""
    size = snapshot['limit']
    ranges = {}
    selected = {'rows': [], 'issues': []}
    seen = {'rows': 0, 'issues': 0}
    for group, page, key in (('rows', row_page, 'matches'), ('issues', issue_page, 'issue_count')):
        if type(page) is not int or not 1 <= page <= page_count(snapshot, group):
            raise ValueError('Invalid result page')
        start = (page - 1) * size
        ranges[group] = (start, min(start + size, snapshot[key]))

    def collect(group, item):
        if cancelled():
            raise ScanCancelled()
        lo, hi = ranges[group]
        if lo <= seen[group] < hi:
            selected[group].append(item)
        seen[group] += 1

    fresh = scan(index, snapshot['kind'], snapshot['channels'], snapshot['mode'],
                 snapshot['lsb'], snapshot['query'], snapshot['value'], limit=size,
                 cancelled=cancelled, progress=progress,
                 on_row=lambda item: collect('rows', item),
                 on_issue=lambda item: collect('issues', item),
                 expected_sha256=snapshot['source_sha256'])
    if cancelled():
        raise ScanCancelled()
    if fresh != snapshot or seen != {'rows': snapshot['matches'], 'issues': snapshot['issue_count']} or any(
            len(selected[g]) != hi - lo for g, (lo, hi) in ranges.items()):
        raise ValueError('Result pages differ from decoder snapshot')
    return selected['rows'], selected['issues']
