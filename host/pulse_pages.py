"""Bounded, verified pages of the last completed pulse search."""
from pulse_search import MAX_RESULTS, ScanCancelled, search


def page_count(snapshot):
    count, size = snapshot['matches'], snapshot['limit']
    if type(count) is not int or count < 0 or type(size) is not int or not 1 <= size <= MAX_RESULTS:
        raise ValueError('Invalid search snapshot bounds')
    return max(1, (count + size - 1) // size)


def result_page(index, snapshot, page, cancelled=lambda: False,
                progress=lambda done, total, count: None):
    """One-based page, in the exact original match order; no partial result.

    Reuses the complete scan, including both hashes and full snapshot equality.
    Keeps only the original retained prefix plus one requested page. Page latency
    scales with recording length; no persistent result index or cache is created.
    """
    pages = page_count(snapshot)
    if type(page) is not int or not 1 <= page <= pages:
        raise ValueError('Invalid result page')
    start = (page - 1) * snapshot['limit']
    stop = min(start + snapshot['limit'], snapshot['matches'])
    rows, seen = [], 0

    def hit(row):
        nonlocal seen
        if cancelled():
            raise ScanCancelled()
        if start <= seen < stop:
            rows.append(row)
        seen += 1

    fresh = search(index, snapshot['channels'], snapshot['filter_level'],
                   snapshot['minimum_us'], snapshot['maximum_us'],
                   limit=snapshot['limit'], cancelled=cancelled, on_hit=hit,
                   on_page=progress, expected_sha256=snapshot['source_sha256'])
    if cancelled():
        raise ScanCancelled()
    if fresh != snapshot or seen != snapshot['matches'] or len(rows) != stop - start:
        raise ValueError('Result page differs from search snapshot')
    return rows
