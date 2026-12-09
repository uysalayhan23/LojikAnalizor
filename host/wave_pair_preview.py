"""Verified page-local previews: shared nominal scale, never fill missing samples."""
from event_core import LOST
from pulse_search import ScanCancelled
from wave_edges import EdgeIndex
from wave_view import Viewport
import wave_pair_compare as comparison


def build(result, cancelled=lambda: False):
    """A is time zero independently for each pair; this is not clock alignment."""
    rows = result['rows']
    margin = 3 * max(r['period_us'] for r in rows)
    lo = min(0, *(r['us'] for r in rows)) - margin
    hi = max(0, *(r['us'] for r in rows)) + margin
    panels = []
    for row, index in zip(rows, result['indices']):
        if cancelled():
            raise ScanCancelled()
        page = index.page(row['page'])
        Viewport(page)  # validate nonempty, ordered observed intervals
        EdgeIndex(page).pair(row['a'], row['b'], row['ca'], row['cb'], row['pa'], row['pb'])
        origin, period = row['a'], row['period_us']
        runs = []
        for a, b, state in page:
            left, right = max(lo, (a-origin)*period), min(hi, (b-origin)*period)
            if left < right:
                runs.append((left, right, state))
        gaps = []
        last = lo
        for a, b, _ in runs:
            if a > last:
                gaps.append((last, a))
            last = b
        if last < hi:
            gaps.append((last, hi))
        panels.append(dict(row=row.copy(), runs=tuple(runs), gaps=tuple(gaps),
                           lost=index.observed_terminal == LOST and row['page'] == len(index.offsets)-1,
                           observed_end=(page[-1][1]-origin)*period))
    comparison.check_live(result)
    if cancelled():
        raise ScanCancelled()
    return dict(lo=lo, hi=hi, comparable=result['comparable'], panels=tuple(panels))


def adjust(model, bounds, action):
    """Shared integer-microsecond viewport, bounded to the verified fit window."""
    start, end = model['lo'], model['hi']
    lo, hi = bounds
    if not (type(lo) is type(hi) is int and start <= lo < hi <= end):
        raise ValueError('Invalid preview window')
    span = hi-lo
    minimum = min(end-start, max(p['row']['period_us'] for p in model['panels']))
    if action == 'fit':
        return start, end
    if action in ('in', 'out'):
        size = max(minimum, (span+1)//2) if action == 'in' else min(end-start, span*2)
        if size == span:
            return lo, hi
        left = (lo+hi-size)//2
    elif action in ('left', 'right'):
        size = span
        left = lo + (-1 if action == 'left' else 1)*max(1, span//2)
    else:
        raise ValueError('Unknown preview action')
    left = max(start, min(end-size, left))
    return left, left+size


def window(model, bounds):
    """Clip the verified RAM snapshot; never synthesize samples or bridge gaps."""
    lo, hi = bounds
    if not (type(lo) is type(hi) is int and model['lo'] <= lo < hi <= model['hi']):
        raise ValueError('Invalid preview window')
    panels = []
    for panel in model['panels']:
        runs = tuple((max(a,lo), min(b,hi), state) for a,b,state in panel['runs'] if a<hi and b>lo)
        gaps = tuple((max(a,lo), min(b,hi)) for a,b in panel['gaps'] if a<hi and b>lo)
        panels.append(dict(panel, runs=runs, gaps=gaps))
    return dict(model, lo=lo, hi=hi, panels=tuple(panels))


def draw(canvas, preview, t):
    """Draw only observed horizontal runs and contiguous real transitions."""
    canvas.delete('all')
    if preview is None:
        return
    lo, hi = preview['lo'], preview['hi']
    width = max(580, canvas.winfo_width())
    half = (width-24)/2
    text = lambda px, py, value, **kw: canvas.create_text(px, py, text=value, fill='#e2e8f0', anchor='w', **kw)
    text(8, 10, t('Nominal µs · Her ölçümde A = 0 · Saat eşleme değil', 'Nominal µs · A = 0 per pair · Not clock alignment'))
    text(8, 27, t('Ortak zaman ölçeği', 'Shared time scale') if preview['comparable'] else
         t('Farklı fiziksel gruplar — kıyas yok', 'Different physical groups — no comparison'))
    for i, panel in enumerate(preview['panels']):
        row = panel['row']; offset = 8+i*(half+8)
        left, right = offset+64, offset+half-7
        x = lambda u: left + (u-lo)*(right-left)/(hi-lo)
        canvas.create_rectangle(offset, 39, offset+half, 143, outline='#334155', fill='#111c30')
        role = t('Referans', 'Reference') if i == 0 else t('Karşılaştırılan', 'Candidate')
        text(offset+5, 49, f"{role} · {row['us']:+d} µs")
        text(offset+5, 64, f"P{row['page']+1} · A{row['a']}/B{row['b']}")
        for a, b in panel['gaps']:
            canvas.create_rectangle(x(a), 73, x(b), 124, fill='#475569', outline='', stipple='gray50', tags=('gap',f'gap{i}'))
        for u in (lo, hi, 0):
            if not lo <= u <= hi:
                continue
            canvas.create_line(x(u), 73, x(u), 124, fill='#64748b', dash=(2,3), tags=(f'axis{i}',))
        for j, (channel, polarity, marker) in enumerate(((row['ca'],row['pa'],0),(row['cb'],row['pb'],row['us']))):
            y = 91+j*27; color = ('#5eead4','#fbbf24')[j]
            outside = ' ‹' if marker < lo else ' ›' if marker > hi else ''
            text(offset+5, y-5, f"{'AB'[j]} CH{channel+1}{'↑' if polarity else '↓'}{outside}")
            previous = None
            for a,b,state in panel['runs']:
                level = (state >> channel)&1
                py = y-12*level
                tags = ('trace', f'trace{i}{j}')
                canvas.create_line(x(a),py,x(b),py,fill=color,width=2,tags=tags)
                if previous is not None and previous[0] == a and previous[1] != level:
                    canvas.create_line(x(a),y-12*previous[1],x(a),py,fill=color,width=2,tags=tags)
                previous = (b,level)
            if lo <= marker <= hi:
                canvas.create_line(x(marker),y-17,x(marker),y+5,fill='#f8fafc',dash=(3,2),tags=(f'marker{i}{j}',))
                canvas.create_oval(x(marker)-3,y-12*polarity-3,x(marker)+3,y-12*polarity+3,fill=color,outline='#0f172a',tags=('edge',))
        text(left, 134, str(lo))
        canvas.create_text(right,134,text=str(hi),fill='#e2e8f0',anchor='e')
        if panel['lost'] and lo <= panel['observed_end'] <= hi:
            end=x(panel['observed_end'])
            canvas.create_line(end,73,end,124,fill='#f87171',width=2,tags=('lost',))
            canvas.create_text(end,73,text='LOST',fill='#fca5a5',anchor='se' if end>right-48 else 'sw')
    text(8, 154, t('Taralı: gözlenmedi/sayfa dışı · LOST: son gözlenen sınır', 'Shaded: unobserved/outside page · LOST: last observed boundary'))
