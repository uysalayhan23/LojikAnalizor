"""R35: explicit single-source/channel focus on an R34 observed cycle.
No search, clock alignment, tolerance or cross-source cycle inference.
"""


def choices(interval):
    return tuple((role, ch['channel'], ch['roles'])
                 for role, panel in enumerate(interval['panels'])
                 for ch in panel['channels'])


def focus(model, interval, selection, ordinal):
    """Validate the chosen R34 cycle against original transitions and runs."""
    if selection is None or type(ordinal) is not int or ordinal < 0:
        return None
    role, channel = selection
    if type(role) is not int or role not in (0, 1) or type(channel) is not int:
        return None
    panel = model['panels'][role]
    row = panel['row']
    entry = next((ch for ch in interval['panels'][role]['channels']
                  if ch['channel'] == channel), None)
    if entry is None or ordinal >= entry['cycles']['count']:
        return None
    start, middle, end, high, low, total = entry['cycles']['cycles'][ordinal]
    period = row['period_us']
    times = tuple((tick-row['a'])*period for tick in (start, middle, end))
    a, b, c = times
    if not (model['lo'] <= a < b < c < model['hi']
            and (b-a, c-b, c-a) == (high, low, total)):
        return None
    mask = 1 << (channel-1)
    expected = ((a, start, 1), (b, middle, 0), (c, end, 1))
    actual = {(u, tick, int(bool(state & mask)))
              for u, tick, changed, state in panel['transitions'] if changed & mask}
    if not all(edge in actual for edge in expected):
        return None
    # A painted segment is always a clipped original run; gaps or wrong levels
    # invalidate the whole focus rather than synthesizing missing coverage.
    segments = []
    for left, right, level in ((a, b, 1), (b, c, 0)):
        position = left
        for x, y, state in panel['runs']:
            p, q = max(left, x), min(right, y)
            if p >= q:
                continue
            if p != position or int(bool(state & mask)) != level:
                return None
            segments.append((p, q, level))
            position = q
        if position != right:
            return None
    # R34 deduplicates a physical channel with two roles. Paint its first lane.
    lane = (row['ca']+1, row['cb']+1).index(channel)
    return dict(role=role, channel=channel, roles=entry['roles'], lane=lane,
                ordinal=ordinal, ticks=(start, middle, end), times=times,
                high_us=high, low_us=low, total_us=total, segments=tuple(segments))


def fit_bounds(model, selected):
    """Shared nominal window, with enough span for either sample period."""
    if selected is None:
        return None
    a, _, c = selected['times']
    lo, hi = model['lo'], model['hi']
    minimum = max(p['row']['period_us'] for p in model['panels'])
    # Padding makes boundary marks visible, even when the cycle is short.
    span = min(hi-lo, max(c-a+2*max(1,(c-a)//20), minimum))
    left = max(lo, min(hi-span, (a+c-span)//2))
    return left, left+span


def paint(canvas, bounds, selected, plot_limits):
    """Overlay only selected source/lane; both panels retain the shared scale."""
    canvas.delete('cycle_focus')
    if selected is None:
        return
    lo, hi = bounds
    role, lane = selected['role'], selected['lane']
    left, right = plot_limits(canvas.winfo_width(), role)
    def x(u):
        return left+(u-lo)*(right-left)/(hi-lo)
    y = 91+lane*27
    colors = {1: '#4ade80', 0: '#fb923c'}
    for a, b, level in selected['segments']:
        a, b = max(a, lo), min(b, hi)
        if a < b:
            canvas.create_line(x(a),y-12*level,x(b),y-12*level,
                               fill=colors[level],width=4,
                               tags=('cycle_focus','cycle_level',f'cycle_level_{level}'))
    for u, polarity, name in zip(selected['times'], (1,0,1), ('start','fall','end')):
        if lo <= u <= hi:
            px = x(u)
            canvas.create_line(px,y-16,px,y+5,fill='#f8fafc',width=2,
                               tags=('cycle_focus','cycle_boundary',f'cycle_{name}'))
            py = y-12*polarity
            canvas.create_oval(px-3,py-3,px+3,py+3,fill=colors[polarity],
                               outline='#0f172a',tags=('cycle_focus','cycle_boundary_dot'))
    # Preserve original measurement marker/cursor visibility over overlay.
    for tag in (f'marker{role}{lane}', 'edge', 'shared_cursor', 'second_cursor'):
        canvas.tag_raise(tag)
