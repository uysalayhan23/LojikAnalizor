"""P5 adapter: observed recording scope and report-to-existing-Jump navigation.

No new decoder, diagnosis engine, saved report importer or acquisition path.
"""
from pathlib import Path
from diagnostic_jump import Jump
from dwell_reference import coverage
from event_core import PERIOD_US, STOP, LOST, TIMEOUT, LIMIT
from pulse_search import fingerprint, ScanCancelled

TERMINAL = {None: '—', STOP: 'STOP', LOST: 'LOST', TIMEOUT: 'TIMEOUT', LIMIT: 'LIMIT'}


def _cancel(cancelled):
    if cancelled():
        raise ScanCancelled()


def summarize(index, digest, cancelled=lambda: False):
    """Scan existing validated pages; no observation invented outside them.

    Caller must have established the digest using the existing fingerprint API.
    Final fingerprint binds the entire result, including malformed suffix bytes.
    """
    observed = 0
    segments = 0
    first = last = None
    internal_gap = 0
    independent = index.version == 'LA02'
    for page in range(len(index.offsets)):
        _cancel(cancelled)
        previous = None if independent else last
        for a, b, _ in index.page(page):
            _cancel(cancelled)
            if b <= a or (previous is not None and a < previous):
                raise ValueError('Invalid observed interval ordering')
            if not independent and previous is not None:
                internal_gap += a - previous
            if first is None:
                first = a
            observed += b - a
            segments += 1
            previous = last = b
    if fingerprint(index, cancelled) != digest:
        raise ValueError('Recording changed during review')
    _cancel(cancelled)
    return dict(path=str(Path(index.path).resolve()), sha256=digest,
                bytes=index.signature[2], version=index.version,
                coverage=coverage(index), prefix_error=bool(index.error),
                terminal=TERMINAL[index.terminal],
                observed_terminal=TERMINAL[index.observed_terminal],
                pages=len(index.offsets), intervals=segments,
                observed_ticks=observed, nominal_observed_us=observed * PERIOD_US,
                first_tick=None if independent else first,
                end_exclusive_tick=None if independent else last,
                internal_gap_ticks=None if independent or first is None else internal_gap,
                independent_blocks=independent,
                outside_observed_extent='UNKNOWN')


def current(index, cancelled=lambda: False):
    """Inspect the active source, without replacing the workbench index."""
    _cancel(cancelled)
    return summarize(index, fingerprint(index, cancelled), cancelled)


def _point(item, point_no):
    points = item['points']
    if type(point_no) is not int or not 0 <= point_no < len(points):
        raise ValueError('Select an actual observed report location')
    p = points[point_no]
    if (type(p['page_1based']) is not int or p['page_1based'] < 1 or
            type(p['tick']) is not int or p['tick'] < 0 or
            type(p['mask']) is not int or not 1 <= p['mask'] <= 255 or
            type(p['state']) is not int or not 0 <= p['state'] <= 255 or
            p['state'] & p['mask'] != p['state'] or
            not isinstance(p['role'], str) or not p['role']):
        raise ValueError('Invalid observed report location')
    return p


def selected(item, cancelled=lambda: False):
    """Reuse P4 source/metadata/all-point verification before summarizing."""
    from service_report import verify
    _cancel(cancelled)
    for i in range(len(item['points'])):
        _point(item, i)
    s = item['source']
    index = verify([item], cancelled)[(s['path'], s['sha256'])]
    return summarize(index, s['sha256'], cancelled)


def ticket(item, point_no, ordinal, cancelled=lambda: False):
    """Create only a verified existing R43 Jump; actual apply revalidates again."""
    from service_report import verify
    if type(ordinal) is not int or ordinal < 1:
        raise ValueError('Invalid finding ordinal')
    p = _point(item, point_no)
    for i in range(len(item['points'])):
        _point(item, i)
    s = item['source']
    _cancel(cancelled)
    index = verify([item], cancelled)[(s['path'], s['sha256'])]
    if fingerprint(index, cancelled) != s['sha256']:
        raise ValueError('Recording changed during location review')
    _cancel(cancelled)
    return Jump(str(Path(index.path).resolve()), s['sha256'], p['page_1based'] - 1,
                p['tick'], p['mask'], p['state'], 1, ordinal, p['role'])


def point_label(point, tr=False):
    labels = {
        'start': ('Başlangıç', 'Start'), 'last_observed': ('Son gözlenen', 'Last observed'),
        'start_or_warning': ('Başlangıç / uyarı', 'Start / warning'),
        'observed_end_or_stop_sample': ('Gözlenen bitiş / stop', 'Observed end / stop'),
        'entry': ('Desen girişi', 'Pattern entry'), 'trigger': ('Tetik', 'Trigger'),
        'response': ('Tepki', 'Response'), 'point': ('Olay', 'Event'),
    }
    role = labels.get(point['role'], (point['role'], point['role']))[0 if tr else 1]
    return f'{role} | P{point["page_1based"]}:{point["tick"]} | {point["mask"]:02X}/{point["state"]:02X}'


def describe(summary, tr=False):
    def t(a, b):
        return a if tr else b
    labels = {
        'independent_blocks': ('Bağımsız bloklar', 'Independent blocks'),
        'prefix': ('Doğrulanmış önek; bozuk son bölüm', 'Verified prefix; invalid suffix'),
        'lost': ('LOST; gözlem kaybı', 'LOST; observation loss'),
        'stopped': ('STOP ile kapanmış kayıt', 'STOP-terminated recording'),
        'incomplete': ('Diğer / tamamlanmamış sonlanma', 'Other / incomplete termination'),
    }
    s = summary
    result = [t('Kayıt kimliği ve gözlem sınırı', 'Recording identity and observation limits'),
              f'{s["version"]} | {t(*labels[s["coverage"]])}',
              f'{t("Doğrulanmış sonlanma", "Validated terminal")}: {s["terminal"]} | '
              f'{t("Görülen sonlanma", "Observed terminal")}: {s["observed_terminal"]}',
              f'{t("Geçersiz son bölüm", "Invalid suffix")}: '+(t('Var','Yes') if s['prefix_error'] else t('Yok','No')),
              f'{t("Sayfa", "Pages")}: {s["pages"]} | {t("Aralık", "Intervals")}: {s["intervals"]}',
              f'{t("Gözlenen", "Observed")}: {s["observed_ticks"]} tick / {s["nominal_observed_us"]} µs '
              + t('(nominal)', '(nominal)')]
    if s['independent_blocks']:
        result.append(t('LA02: toplam yalnız blok içi örneklerdir; bloklar arasında süre veya birleşik zaman ekseni bilinmiyor.',
                        'LA02: total is within-block samples only; inter-block time and a shared timeline are unknown.'))
    elif s['first_tick'] is None:
        result.append(t('Gözlenmiş aralık yok; süre ve dalga konumu bilinmiyor.',
                        'No observed interval; duration and waveform location are unknown.'))
    else:
        result.append(f'{t("Gözlenen sınır", "Observed extent")}: [{s["first_tick"]}, {s["end_exclusive_tick"]}) tick | '
                      f'{t("İç boşluk", "Internal gap")}: {s["internal_gap_ticks"]} tick')
    result += [t('Gözlem dışı bölüm UNKNOWN; toplam fiziksel süre, arıza veya emniyet sonucu çıkarılmaz.',
                 'Outside observation is UNKNOWN; no total physical duration, fault or safety verdict is inferred.'),
               f'{s["bytes"]} byte | {s["path"]}', f'SHA256 {s["sha256"]}']
    return '\n'.join(result)
