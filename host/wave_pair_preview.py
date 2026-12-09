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
        # Preserve real boundaries from the original page, including an edge at
        # the fit's left limit whose preceding sample was clipped out of runs.
        transitions = []
        for previous, current in zip(page, page[1:]):
            tick, _, state = current
            nominal = (tick-origin)*period
            changed = previous[2] ^ state
            if previous[1] == tick and changed and lo <= nominal < hi:
                transitions.append((nominal, tick, changed, state))
        panels.append(dict(row=row.copy(), runs=tuple(runs), gaps=tuple(gaps),
                           transitions=tuple(transitions),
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


def plot_limits(width, role):
    half = (max(580, width)-24)/2
    offset = 8+role*(half+8)
    return offset+64, offset+half-7


def cursor_at(width, bounds, x, y):
    """Map a click in either plot to the same half-open nominal window."""
    if not 73 <= y <= 124:
        return None
    lo, hi = bounds
    for role in (0, 1):
        left, right = plot_limits(width, role)
        if left <= x <= right:
            return min(hi-1, lo+round((x-left)*(hi-lo)/(right-left)))
    return None


def read_cursor(model, position):
    """Read recorded held states only; separate nominal query and sample tick."""
    if type(position) is not int or not model['lo'] <= position < model['hi']:
        raise ValueError('Cursor outside verified preview')
    values = []
    for panel in model['panels']:
        row = panel['row']; period = row['period_us']
        state = next((s for a,b,s in panel['runs'] if a <= position < b), None)
        nominal = (position//period)*period if state is not None else None
        values.append(dict(page=row['page']+1, channels=(row['ca']+1,row['cb']+1),
                           tick=row['a']+nominal//period if nominal is not None else None,
                           nominal_us=nominal, period_us=period,
                           levels=tuple((state>>c)&1 if state is not None else None for c in (row['ca'],row['cb']))))
    return tuple(values)


def inspect_interval(model, first, second):
    """Separate nominal displacement from observed coverage; both endpoints required."""
    endpoints = read_cursor(model, first), read_cursor(model, second)
    lo, hi = sorted((first, second))
    span = hi-lo
    values = []
    for i, panel in enumerate(model['panels']):
        observed = sum(max(0, min(b,hi)-max(a,lo)) for a,b,_ in panel['runs'])
        missing = span-observed
        lost = max(0, hi-max(lo,panel['observed_end'])) if panel['lost'] else 0
        start, end = endpoints[0][i], endpoints[1][i]
        unknown = start['tick'] is None or end['tick'] is None
        values.append(dict(first=start, second=end, observed_us=observed,
                           missing_us=missing, lost_us=lost, gap_us=missing-lost,
                           endpoint_unknown=unknown,
                           continuous=span>0 and not unknown and missing==0))
    return dict(signed_us=second-first, span_us=span, panels=tuple(values),
                comparable=model['comparable'])


def inspect_levels(model, first, second):
    """Nominal recorded HIGH/LOW exposure, never estimate an unobserved state."""
    interval = inspect_interval(model, first, second)
    lo, hi = sorted((first, second))
    panels = []
    for panel, coverage in zip(model['panels'], interval['panels']):
        row = panel['row']
        channels = dict.fromkeys((row['ca'], row['cb']))
        high = dict.fromkeys(channels, 0)
        for a, b, state in panel['runs']:
            duration = max(0, min(b, hi)-max(a, lo))
            for channel in channels:
                if (state >> channel) & 1:
                    high[channel] += duration
        observed = coverage['observed_us']
        values = []
        for channel in channels:
            h = high[channel]
            roles = ''.join(role for role, ch in zip('AB', (row['ca'], row['cb'])) if ch == channel)
            values.append(dict(channel=channel+1, roles=roles, high_us=h, low_us=observed-h,
                               unknown_us=coverage['missing_us'], gap_us=coverage['gap_us'],
                               lost_us=coverage['lost_us'], high_ratio=(h, observed) if observed else None))
        panels.append(dict(coverage, channels=tuple(values)))
    return dict(interval, panels=tuple(panels))


def inspect_edges(model, first, second):
    """Count recorded transitions in [min, max); never bridge a gap or page."""
    interval = inspect_levels(model, first, second)
    lo, hi = sorted((first, second))
    panels = []
    for panel, coverage in zip(model['panels'], interval['panels']):
        channels = []
        for channel in coverage['channels']:
            mask = 1 << (channel['channel']-1)
            rising = falling = 0
            first_edge = last_edge = None
            for nominal, tick, changed, state in panel['transitions']:
                if lo <= nominal < hi and changed & mask:
                    polarity = int(bool(state & mask))
                    rising += polarity
                    falling += 1-polarity
                    edge = (tick, nominal, polarity)
                    if first_edge is None:
                        first_edge = edge
                    last_edge = edge
            channels.append(dict(channel, rising=rising, falling=falling,
                                 first_edge=first_edge, last_edge=last_edge))
        panels.append(dict(coverage, channels=tuple(channels)))
    return dict(interval, panels=tuple(panels))


def inspect_pulses(model, first, second):
    """Complete recorded pulses only, with both edges in the half-open selection."""
    interval = inspect_edges(model, first, second)
    lo, hi = sorted((first, second))
    panels = []
    for panel, coverage in zip(model['panels'], interval['panels']):
        blocks = []
        for a, b, _ in panel['runs']:
            if blocks and blocks[-1][1] == a:
                blocks[-1] = (blocks[-1][0], b)
            else:
                blocks.append((a, b))
        channels = []
        for channel in coverage['channels']:
            mask = 1 << (channel['channel']-1)
            pulses = {0: [], 1: []}
            previous = None
            block = 0
            for nominal, tick, changed, state in panel['transitions']:
                if not (lo <= nominal < hi and changed & mask):
                    continue
                polarity = int(bool(state & mask))
                if previous is not None:
                    start, start_tick, level = previous
                    while block < len(blocks) and blocks[block][1] <= start:
                        block += 1
                    if (level != polarity and start < nominal and block < len(blocks)
                            and blocks[block][0] <= start and nominal < blocks[block][1]):
                        pulses[level].append((start_tick, tick, nominal-start))
                previous = (nominal, tick, polarity)
            def summarize(items):
                return dict(count=len(items), shortest=min(items, key=lambda p: p[2], default=None),
                            longest=max(items, key=lambda p: p[2], default=None), pulses=tuple(items))
            channels.append(dict(channel, high_pulses=summarize(pulses[1]), low_pulses=summarize(pulses[0])))
        panels.append(dict(coverage, channels=tuple(channels)))
    return dict(interval, panels=tuple(panels))


def inspect_cycles(model, first, second):
    """Join complete HIGH and LOW pulses at the same recorded falling edge."""
    interval = inspect_pulses(model, first, second)
    panels = []
    for coverage in interval['panels']:
        channels = []
        for channel in coverage['channels']:
            lows = {start: (end, width) for start, end, width in channel['low_pulses']['pulses']}
            cycles = []
            for start, middle, high in channel['high_pulses']['pulses']:
                if middle in lows:
                    end, low = lows[middle]
                    cycles.append((start, middle, end, high, low, high+low))
            stats = dict(count=len(cycles), cycles=tuple(cycles),
                         shortest=min(cycles, key=lambda c: c[5], default=None),
                         longest=max(cycles, key=lambda c: c[5], default=None))
            channels.append(dict(channel, cycles=stats))
        panels.append(dict(coverage, channels=tuple(channels)))
    return dict(interval, panels=tuple(panels))


def draw(canvas, preview, t, cursor=None, cursor2=None):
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
        left, right = plot_limits(width, i)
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
        if cursor is not None and cursor2 is not None:
            start, end = max(lo,min(cursor,cursor2)), min(hi,max(cursor,cursor2))
            if start < end:
                canvas.create_line(x(start),70,x(end),70,fill='#a78bfa',width=3,tags=('interval',))
        if cursor is not None and lo <= cursor < hi:
            canvas.create_line(x(cursor),73,x(cursor),124,fill='#f472b6',width=2,dash=(4,2),tags=('shared_cursor',f'cursor{i}'))
        if cursor2 is not None and lo <= cursor2 < hi:
            canvas.create_line(x(cursor2),73,x(cursor2),124,fill='#c4b5fd',width=2,dash=(2,4),tags=('second_cursor',f'cursor2_{i}'))
    text(8, 154, t('Taralı: gözlenmedi/sayfa dışı · LOST: son gözlenen sınır', 'Shaded: unobserved/outside page · LOST: last observed boundary'))
