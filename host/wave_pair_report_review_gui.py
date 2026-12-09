"""Inline report inspection, separate from saved-pair selection and memory."""
from tkinter import ttk, filedialog, messagebox, Canvas, IntVar, Toplevel, Text, TclError
from pathlib import Path
import hashlib
from wave_pair_compare_gui import pair_text
import wave_pair_report_review as inspection
import wave_pair_preview as preview
import wave_pair_cycle_focus as cycle_focus


def nominal_cycle_delta(current, target):
    """Signed target-current nominal differences; round exact ratio once.

    Durations are integer microseconds. Round percentage points to hundredths,
    ties away from zero; suppress a sign on displayed zero.
    """
    high, low, period = (target[k]-current[k] for k in ('high_us','low_us','total_us'))
    ch, ct = current['high_us'], current['total_us']
    th, tt = target['high_us'], target['total_us']
    numerator = 10000*(th*ct-ch*tt)
    denominator = ct*tt
    units, remainder = divmod(abs(numerator), denominator)
    units += int(2*remainder >= denominator)
    sign = ('-' if numerator < 0 else '+') if units else ''
    def signed(value):return f'{value:+d}' if value else '0'
    return (f'HIGH {signed(high)} / LOW {signed(low)} / T {signed(period)} µs',
            f'{sign}{units//100}.{units%100:02d}')


class PairReportReviewPanel:
    def __init__(self, owner):
        self.owner = owner
        self.result = None
        self.preview_bounds = None
        self.cursor_us = None
        self.cursor2_us = None
        self.cycle_index = 0
        self.cycle_count = 0
        self.cycle_key = None
        self.cycle_focus_key = None
        self.cycle_focus_data = None
        self.cycle_interval = None
        self.cycle_focus_options = ()
        self.selection = None
        self.replacements = [None, None]
        t = owner.t
        frame = ttk.LabelFrame(owner.section_frames['memory'], padding=3,
                               text=t('Servis raporu inceleme (salt okunur)', 'Inspect service report (read-only)'))
        frame.pack(fill='x')
        self.open_button = ttk.Button(frame, text=t('Rapor aç ve doğrula', 'Open and verify report'), command=self.request)
        self.open_button.grid(row=0, column=0, columnspan=2, sticky='w')
        self.clear_button = ttk.Button(frame, text=t('İncelemeyi temizle', 'Clear inspection'), command=self.clear)
        self.clear_button.grid(row=0, column=2, sticky='e')
        self.entries = []
        for i, title in enumerate(('SHA256 / '+t('Rapor', 'Report'), t('Referans', 'Reference'), t('Karşılaştırılan', 'Candidate'), t('Referans notu', 'Reference note'), t('Karşılaştırılan notu', 'Candidate note'))):
            ttk.Label(frame, text=title).grid(row=i+1, column=0, sticky='w', padx=2)
            entry = ttk.Entry(frame, width=43, state='readonly')
            entry.grid(row=i+1, column=1, columnspan=2, sticky='ew', padx=2)
            self.entries.append(entry)
        self.detail = ttk.Label(frame, wraplength=680, justify='left')
        self.detail.grid(row=6, column=0, columnspan=3, sticky='w')
        self.selected_report = ttk.Entry(frame, width=43, state='readonly')
        ttk.Label(frame, text=t('Seçilen rapor', 'Selected report')).grid(row=7, column=0, sticky='w')
        self.selected_report.grid(row=7, column=1, columnspan=2, sticky='ew')
        self.source_buttons, self.source_entries = [], []
        for i, name in enumerate((t('Referans kaynağı seç', 'Choose reference source'), t('Karşılaştırılan kaynağı seç', 'Choose candidate source'))):
            button = ttk.Button(frame, text=name, command=lambda i=i: self.choose_source(i))
            button.grid(row=8+i, column=0, sticky='w')
            entry = ttk.Entry(frame, width=43, state='readonly')
            entry.grid(row=8+i, column=1, columnspan=2, sticky='ew')
            self.source_buttons.append(button); self.source_entries.append(entry)
        self.reset_button = ttk.Button(frame, text=t('Özgün yollar', 'Original paths'), command=self.reset_paths)
        self.reset_button.grid(row=10, column=0, sticky='w')
        self.verify_button = ttk.Button(frame, text=t('Yeniden doğrula', 'Reverify'), command=self.verify)
        self.verify_button.grid(row=10, column=1, columnspan=2, sticky='e')
        self.navigation_buttons = []
        for i, name in enumerate((t('Referans ölçümü aç', 'Open reference pair'), t('Karşılaştırılan ölçümü aç', 'Open candidate pair'))):
            button = ttk.Button(frame, text=name, command=lambda i=i: self.open_pair(i))
            button.grid(row=11, column=0 if i == 0 else 1, columnspan=1 if i == 0 else 2, sticky='w', pady=2)
            self.navigation_buttons.append(button)
        self.preview_tools = ttk.Frame(frame)
        self.preview_tools.grid(row=12, column=0, columnspan=3, sticky='ew')
        self.preview_buttons = {}
        for action, label in (('in', t('Yakınlaştır +', 'Zoom +')), ('out', t('Uzaklaştır −', 'Zoom −')),
                              ('left', '◀'), ('right', '▶'), ('fit', t('Sığdır', 'Fit'))):
            button = ttk.Button(self.preview_tools, text=label, width=14 if action in ('in','out') else 6,
                                command=lambda a=action: self.change_preview(a))
            button.pack(side='left', padx=2)
            self.preview_buttons[action] = button
        self.preview_canvas = Canvas(frame, height=166, width=580, background='#0f172a', highlightthickness=0)
        self.preview_canvas.grid(row=13, column=0, columnspan=3, sticky='ew', pady=3)
        self.preview_canvas.bind('<Configure>', lambda event: self.draw_preview())
        self.preview_range = ttk.Label(frame, wraplength=680, justify='left')
        self.preview_range.grid(row=14, column=0, columnspan=3, sticky='w')
        self.cursor_tools = ttk.Frame(frame)
        self.cursor_tools.grid(row=15, column=0, columnspan=3, sticky='ew')
        self.cursor_role = IntVar(master=frame, value=0)
        self.cursor_roles = []
        for role, label in ((0, 'I · '+t('Pembe', 'Pink')), (1, 'II · '+t('Mor', 'Violet'))):
            button = ttk.Radiobutton(self.cursor_tools, text=label, value=role, variable=self.cursor_role, command=self.refresh)
            button.pack(side='left', padx=2)
            self.cursor_roles.append(button)
        self.cursor_buttons = {}
        for action, label in ((-1, t('İmleç −', 'Cursor −')), (1, t('İmleç +', 'Cursor +')), (0, t('İmleci sil', 'Clear cursor'))):
            button = ttk.Button(self.cursor_tools, text=label, command=lambda a=action: self.step_cursor(a))
            button.pack(side='left', padx=2)
            self.cursor_buttons[action] = button
        self.cursor_detail = ttk.Label(frame, wraplength=680, justify='left')
        self.cursor_detail.grid(row=16, column=0, columnspan=3, sticky='w')
        self.interval_detail = ttk.Label(frame, wraplength=680, justify='left')
        self.interval_detail.grid(row=17, column=0, columnspan=3, sticky='w')
        self.level_detail = ttk.Label(frame, wraplength=680, justify='left')
        self.level_detail.grid(row=18, column=0, columnspan=3, sticky='w')
        self.edge_detail = ttk.Label(frame, wraplength=680, justify='left')
        self.edge_detail.grid(row=19, column=0, columnspan=3, sticky='w')
        self.pulse_detail = ttk.Label(frame, wraplength=680, justify='left')
        self.pulse_detail.grid(row=20, column=0, columnspan=3, sticky='w')
        self.cycle_tools = ttk.Frame(frame)
        self.cycle_tools.grid(row=21, column=0, columnspan=3, sticky='ew')
        self.cycle_buttons = {}
        for step, name in ((-1, t('Önceki çevrim', 'Previous cycle')), (1, t('Sonraki çevrim', 'Next cycle'))):
            button = ttk.Button(self.cycle_tools, text=name, command=lambda d=step: self.step_cycle(d))
            button.pack(side='left', padx=2)
            self.cycle_buttons[step] = button
        self.cycle_position = ttk.Label(self.cycle_tools)
        self.cycle_position.pack(side='left', padx=4)
        self.cycle_detail = ttk.Label(frame, wraplength=680, justify='left')
        self.cycle_detail.grid(row=22, column=0, columnspan=3, sticky='w')
        self.cycle_focus_tools = ttk.Frame(frame)
        self.cycle_focus_tools.grid(row=23, column=0, columnspan=3, sticky='ew')
        ttk.Label(self.cycle_focus_tools, text=t('Kaynak / kanal', 'Source / channel')).pack(side='left')
        self.cycle_focus_combo = ttk.Combobox(self.cycle_focus_tools, width=23, state='readonly')
        self.cycle_focus_combo.pack(side='left', padx=3)
        self.cycle_focus_combo.bind('<<ComboboxSelected>>', self.select_cycle_focus)
        self.cycle_fit_button = ttk.Button(self.cycle_focus_tools, text=t('Çevrime sığdır', 'Fit cycle'), command=self.fit_cycle)
        self.cycle_fit_button.pack(side='left', padx=2)
        self.cycle_open_button = ttk.Button(self.cycle_focus_tools, text=t('Ana dalgada aç', 'Open in main wave'), command=self.open_cycle)
        self.cycle_open_button.pack(side='left', padx=2)
        self.cycle_focus_detail = ttk.Label(frame, wraplength=680, justify='left')
        self.cycle_focus_detail.grid(row=24, column=0, columnspan=3, sticky='w')
        # Keep the existing cycle controls and the explicit focus near the waveform,
        # above lengthy interval statistics; no duplicate controls or new window.
        for widget, row in ((self.cycle_tools,14), (self.cycle_focus_tools,15),
                            (self.cycle_focus_detail,16), (self.preview_range,17),
                            (self.cursor_tools,18), (self.cursor_detail,19),
                            (self.interval_detail,20), (self.level_detail,21),
                            (self.edge_detail,22), (self.pulse_detail,23),
                            (self.cycle_detail,24)):
            widget.grid_configure(row=row)
        self.preview_canvas.bind('<Button-1>', self.pick_cursor)
        self.preview_canvas.bind('<B1-Motion>', self.pick_cursor)
        frame.columnconfigure(1, weight=1)
        self.invalidate()
        self.refresh()

    def set_entry(self, entry, value):
        entry.configure(state='normal'); entry.delete(0, 'end'); entry.insert(0, value); entry.configure(state='readonly')

    def draw_preview(self):
        widgets = (self.preview_tools, self.preview_canvas, self.preview_range, self.cursor_tools, self.cursor_detail, self.interval_detail)
        if self.result is None:
            for widget in widgets:
                widget.grid_remove()
            self.preview_range.configure(text='')
            self.cursor_detail.configure(text='')
            self.interval_detail.configure(text='')
            self.level_detail.configure(text='')
            self.level_detail.grid_remove()
            self.edge_detail.configure(text='')
            self.edge_detail.grid_remove()
            self.pulse_detail.configure(text='')
            self.pulse_detail.grid_remove()
            self.hide_cycles()
            preview.draw(self.preview_canvas, None, self.owner.t)
            return
        for widget in widgets:
            if not widget.winfo_manager():
                widget.grid()
        model = preview.window(self.result['preview'], self.preview_bounds)
        preview.draw(self.preview_canvas, model, self.owner.t, self.cursor_us, self.cursor2_us)
        observed = [sum(b-a for a,b,_ in p['runs']) for p in model['panels']]
        lo, hi = self.preview_bounds
        self.preview_range.configure(text=f'{lo} … {hi} µs | Δt {hi-lo} µs | '+
                                     self.owner.t('Gözlenen (ref/adayı): ', 'Observed (ref/candidate): ')+
                                     f'{observed[0]}/{observed[1]} µs')

        self.draw_cursor_detail()
        self.draw_interval_detail()
        cycle_focus.paint(self.preview_canvas, self.preview_bounds, self.cycle_focus_data, preview.plot_limits)

    def draw_cursor_detail(self):
        t = self.owner.t
        if self.cursor_us is None:
            self.cursor_detail.configure(text=t('Ortak imleç: iki grafikten birine tıklayın.', 'Shared cursor: click either plot.'))
            return
        lo, hi = self.preview_bounds
        outside = '' if lo <= self.cursor_us < hi else t(' (pencere dışında)', ' (outside window)')
        lines = [t('I · Nominal imleç: ', 'I · Nominal cursor: ')+f'{self.cursor_us:+d} µs'+outside]
        for i, value in enumerate(preview.read_cursor(self.result['preview'], self.cursor_us)):
            role = t('Ref', 'Ref') if i == 0 else t('Aday', 'Candidate')
            levels = ' / '.join(f'{label} CH{ch}={level if level is not None else "UNKNOWN"}' for label,ch,level in zip('AB',value['channels'],value['levels']))
            sample = ('UNKNOWN' if value['tick'] is None else
                      f"tick {value['tick']} ({value['nominal_us']:+d} µs)")
            lines.append(f"{role} P{value['page']} | {sample} | {levels} | T={value['period_us']} µs")
        self.cursor_detail.configure(text='\n'.join(lines))

    def draw_interval_detail(self):
        t = self.owner.t
        self.level_detail.configure(text='')
        self.level_detail.grid_remove()
        self.edge_detail.configure(text='')
        self.edge_detail.grid_remove()
        self.pulse_detail.configure(text='')
        self.pulse_detail.grid_remove()
        self.hide_cycles(reset=self.cursor_us is None or self.cursor2_us is None)
        if self.cursor2_us is None:
            self.interval_detail.configure(text='')
            return
        model = self.result['preview']
        lo, hi = self.preview_bounds
        outside = '' if lo <= self.cursor2_us < hi else t(' (pencere dışında)', ' (outside window)')
        lines = [f'II: {self.cursor2_us:+d} µs'+outside]
        for i, sample in enumerate(preview.read_cursor(model,self.cursor2_us)):
            role = t('Ref', 'Ref') if i == 0 else t('Aday', 'Candidate')
            tick = 'UNKNOWN' if sample['tick'] is None else f"tick {sample['tick']} ({sample['nominal_us']:+d} µs)"
            levels = ' / '.join(f'{label} CH{ch}={level if level is not None else "UNKNOWN"}' for label,ch,level in zip('AB',sample['channels'],sample['levels']))
            lines.append(f"{role} P{sample['page']} | {tick} | {levels} | T={sample['period_us']} µs")
        if self.cursor_us is not None:
            interval = preview.inspect_cycles(model,self.cursor_us,self.cursor2_us)
            lines.append(t('Nominal II−I: ', 'Nominal II−I: ')+f"{interval['signed_us']:+d} µs")
            for i, value in enumerate(interval['panels']):
                role = t('Ref', 'Ref') if i == 0 else t('Aday', 'Candidate')
                status = (t('uç UNKNOWN', 'endpoint UNKNOWN') if value['endpoint_unknown'] else
                          t('aynı konum', 'same position') if interval['span_us']==0 else
                          t('kesintisiz kapsama', 'continuous coverage') if value['continuous'] else
                          t('kesintili', 'interrupted'))
                lines.append(f"{role}: {t('gözlenen', 'observed')} {value['observed_us']} µs | GAP {value['gap_us']} µs | LOST {value['lost_us']} µs | {status}")
            self.draw_level_detail(interval)
            self.draw_edge_detail(interval)
            self.draw_pulse_detail(interval)
            self.draw_cycle_detail(interval)
        self.interval_detail.configure(text='\n'.join(lines))

    def draw_level_detail(self, interval):
        t = self.owner.t
        lines = [t('Nominal kanal süreleri · HIGH oranı = HIGH / gözlenen', 'Nominal channel durations · HIGH ratio = HIGH / observed')]
        for i, value in enumerate(interval['panels']):
            role = t('Ref', 'Ref') if i == 0 else t('Aday', 'Candidate')
            status = (t('tam kapsama', 'full coverage') if value['continuous'] else
                      t('aynı konum', 'same position') if interval['span_us'] == 0 else
                      t('eksik kapsama', 'incomplete coverage'))
            for ch in value['channels']:
                ratio = ch['high_ratio']
                percent = 'UNKNOWN' if ratio is None else f'{100*ratio[0]/ratio[1]:.2f}%'
                lines.append(f"{role} {ch['roles']} CH{ch['channel']} | HIGH {ch['high_us']} / LOW {ch['low_us']} / UNKNOWN {ch['unknown_us']} µs | {percent} | {status}")
        self.level_detail.configure(text='\n'.join(lines))
        self.level_detail.grid()

    def draw_edge_detail(self, interval):
        t = self.owner.t
        lines = [t('Gözlenen kenarlar · [başlangıç, bitiş) · kronolojik', 'Observed edges · [start, end) · chronological')]
        for i, value in enumerate(interval['panels']):
            role = t('Ref', 'Ref') if i == 0 else t('Aday', 'Candidate')
            status = (t('aynı konum', 'same position') if interval['span_us']==0 else
                      t('tam kapsama', 'full coverage') if value['continuous'] else
                      t('alt sınır (eksik)', 'lower bound (incomplete)'))
            def edge_text(edge):
                if edge is None:
                    return '—' if value['continuous'] or interval['span_us']==0 else 'UNKNOWN'
                tick, nominal, polarity = edge
                return f"{'↑' if polarity else '↓'} tick {tick} ({nominal:+d} µs)"
            for ch in value['channels']:
                lines.append(f"{role} {ch['roles']} CH{ch['channel']} | ↑ {ch['rising']} / ↓ {ch['falling']} | {status}")
                lines.append(t('İlk: ', 'First: ')+edge_text(ch['first_edge'])+' | '+t('Son: ', 'Last: ')+edge_text(ch['last_edge']))
        self.edge_detail.configure(text='\n'.join(lines))
        self.edge_detail.grid()

    def draw_pulse_detail(self, interval):
        t = self.owner.t
        lines = [t('Tam gözlenen nominal darbeler · iki gerçek kenar', 'Complete observed nominal pulses · two real edges')]
        for i, value in enumerate(interval['panels']):
            role = t('Ref', 'Ref') if i == 0 else t('Aday', 'Candidate')
            status = (t('tam kapsama', 'full coverage') if value['continuous'] else
                      t('aynı konum', 'same position') if interval['span_us']==0 else
                      t('eksik kapsama', 'incomplete coverage'))
            def width_text(pulse):
                if pulse is None:
                    return 'UNKNOWN'
                start, end, width = pulse
                return f'{width} µs (tick {start}→{end})'
            for ch in value['channels']:
                lines.append(f"{role} {ch['roles']} CH{ch['channel']} | {status}")
                for level, key in (('HIGH', 'high_pulses'), ('LOW', 'low_pulses')):
                    stats = ch[key]
                    lines.append(f"{level} n={stats['count']} | min {width_text(stats['shortest'])} | max {width_text(stats['longest'])}")
        self.pulse_detail.configure(text='\n'.join(lines))
        self.pulse_detail.grid()

    def hide_cycles(self, reset=True):
        self.cycle_tools.grid_remove()
        self.cycle_detail.grid_remove()
        self.cycle_detail.configure(text='')
        self.cycle_position.configure(text='')
        self.cycle_count = 0
        self.cycle_focus_data = None
        self.cycle_interval = None
        self.cycle_focus_tools.grid_remove()
        self.cycle_focus_detail.grid_remove()
        self.cycle_focus_detail.configure(text='')
        if reset:
            self.cycle_key = None
            self.cycle_index = 0
            self.cycle_focus_key = None
            self.cycle_focus_options = ()
            self.cycle_focus_combo.configure(values=())
            self.cycle_focus_combo.set('')

    def draw_cycle_detail(self, interval):
        t = self.owner.t
        key = tuple(sorted((self.cursor_us, self.cursor2_us)))
        if key != self.cycle_key:
            self.cycle_key = key
            self.cycle_index = 0
            self.cycle_focus_key = None
        self.cycle_count = max(ch['cycles']['count'] for p in interval['panels'] for ch in p['channels'])
        self.cycle_index = min(self.cycle_index, max(0, self.cycle_count-1))
        self.cycle_position.configure(text=(f'{self.cycle_index+1}/{self.cycle_count}' if self.cycle_count else '0/0'))
        lines = [t('Tam nominal çevrimler ↑→↑ · her kanalın sırası bağımsız', 'Complete nominal cycles ↑→↑ · independent channel order')]
        for i, value in enumerate(interval['panels']):
            role = t('Ref', 'Ref') if i == 0 else t('Aday', 'Candidate')
            status = (t('tam kapsama', 'full coverage') if value['continuous'] else
                      t('aynı konum', 'same position') if interval['span_us']==0 else
                      t('eksik kapsama', 'incomplete coverage'))
            for ch in value['channels']:
                stats = ch['cycles']
                def period_text(cycle):
                    return 'UNKNOWN' if cycle is None else f'{cycle[5]} µs (tick {cycle[0]}→{cycle[2]})'
                lines.append(f"{role} {ch['roles']} CH{ch['channel']} | n={stats['count']} | {status}")
                lines.append(f"T min {period_text(stats['shortest'])} | max {period_text(stats['longest'])}")
                if self.cycle_index < stats['count']:
                    start, middle, end, high, low, period = stats['cycles'][self.cycle_index]
                    lines.append(f"#{self.cycle_index+1} tick {start}→{middle}→{end} | HIGH {high} / LOW {low} µs | T {period} µs | HIGH {100*high/period:.2f}%")
                else:
                    lines.append(t('Bu sırada tam çevrim yok.', 'No complete cycle at this ordinal.'))
        self.cycle_detail.configure(text='\n'.join(lines))
        self.cycle_tools.grid()
        self.cycle_detail.grid()
        self.draw_cycle_focus(interval)
        self.refresh_cycle_buttons()

    def refresh_cycle_buttons(self):
        ready = not self.owner.worker and not self.owner.closing and self.result is not None
        for step, button in self.cycle_buttons.items():
            enabled = ready and 0 <= self.cycle_index+step < self.cycle_count
            button.configure(state='normal' if enabled else 'disabled')
        self.cycle_focus_combo.configure(state='readonly' if ready and self.cycle_focus_options else 'disabled')
        bounds = cycle_focus.fit_bounds(self.result['preview'], self.cycle_focus_data) if ready else None
        self.cycle_fit_button.configure(state='normal' if bounds is not None and bounds != self.preview_bounds else 'disabled')
        self.cycle_open_button.configure(state='normal' if ready and self.cycle_focus_data is not None and callable(getattr(self.owner, 'install_cycle', None)) else 'disabled')

    def draw_cycle_focus(self, interval):
        self.cycle_interval = interval
        t = self.owner.t
        options = cycle_focus.choices(interval)
        self.cycle_focus_options = tuple((role, channel) for role, channel, _ in options)
        self.cycle_focus_combo.configure(values=tuple(
            f"{t('Ref', 'Ref') if role == 0 else t('Aday', 'Candidate')} {roles} CH{channel}"
            for role, channel, roles in options))
        if self.cycle_focus_key in self.cycle_focus_options:
            self.cycle_focus_combo.current(self.cycle_focus_options.index(self.cycle_focus_key))
        else:
            self.cycle_focus_combo.set('')
        selected = cycle_focus.focus(self.result['preview'], interval, self.cycle_focus_key, self.cycle_index)
        self.cycle_focus_data = selected
        if self.cycle_focus_key is None:
            message = t('Vurgu için kaynak ve fiziksel kanal seçin.', 'Choose a source and physical channel to highlight.')
        elif selected is None:
            message = t('Seçilen kanalda bu sırada tam çevrim yok.', 'No complete cycle at this ordinal on selected channel.')
        else:
            a, b, c = selected['ticks']
            u, v, w = selected['times']
            message = (f"↑ tick {a} ({u:+d} µs) → ↓ tick {b} ({v:+d} µs) → ↑ tick {c} ({w:+d} µs) | "
                       + t('Yeşil HIGH', 'Green HIGH') + f" {selected['high_us']} µs | "
                       + t('Turuncu LOW', 'Orange LOW') + f" {selected['low_us']} µs | T {selected['total_us']} µs")
        self.cycle_focus_detail.configure(text=message)
        self.cycle_focus_tools.grid()
        self.cycle_focus_detail.grid()

    def select_cycle_focus(self, event=None):
        if self.owner.worker or self.owner.closing or self.result is None:
            return
        index = self.cycle_focus_combo.current()
        if not 0 <= index < len(self.cycle_focus_options):
            return
        try:
            inspection.check_live(self.result)
        except (ValueError, OSError) as exc:
            self.invalidate(self.owner.t('Rapor doğrulanamadı: ', 'Report verification failed: ')+str(exc))
            self.refresh()
            return
        self.cycle_focus_key = self.cycle_focus_options[index]
        self.draw_preview()
        self.refresh()

    def fit_cycle(self):
        if self.owner.worker or self.owner.closing or self.result is None or self.cycle_focus_data is None:
            return
        try:
            inspection.check_live(self.result)
            self.preview_bounds = cycle_focus.fit_bounds(self.result['preview'], self.cycle_focus_data)
        except (ValueError, OSError) as exc:
            self.invalidate(self.owner.t('Rapor doğrulanamadı: ', 'Report verification failed: ')+str(exc))
            self.refresh()
            return
        self.draw_preview()
        self.refresh()

    def cycle_transfer_confirmation_text(self, snapshot, selection, selected):
        if cycle_focus.focus(snapshot['preview'], self.cycle_interval, selection, selected['ordinal']) != selected:
            return None
        row = snapshot['comparison']['rows'][selection[0]]
        t = self.owner.t
        role = t('Referans','Reference') if selection[0] == 0 else t('Aday','Candidate')
        a,b,c = selected['ticks']
        high,low,period = (selected[k] for k in ('high_us','low_us','total_us'))
        return (t('Seçili çevrimi ana dalgada aç?','Open selected cycle in main wave?')
                + f"\n{role} | P{row['page']+1} | CH{selection[1]}\n{row['path']}\n\n"
                + t('Seçili çevrim (nominal)','Selected cycle (nominal)') + f": {a}→{b}→{c} tick\n"
                + f"HIGH {high} / LOW {low} / T {period} µs\nHIGH/T {100*high/period:.2f}%\n\n"
                + t('Onaydan sonra rapor ve iki kayıt tam SHA256 doğrulanacak. Ana ölçüm kanalı, A/B imleçleri ve görünüm değişecek.',
                    'After approval, full SHA256 of report and both recordings will be checked. Main measurement channel, A/B cursors and view will change.'))

    def open_cycle(self):
        owner = self.owner
        if owner.worker or owner.closing or self.result is None or self.cycle_focus_data is None or not callable(getattr(owner, 'install_cycle', None)):
            return
        snapshot = self.result
        selection, ordinal = self.cycle_focus_key, self.cycle_index
        cursors = (self.cursor_us, self.cursor2_us)
        selected = dict(self.cycle_focus_data)
        row = snapshot['comparison']['rows'][selection[0]]
        message = self.cycle_transfer_confirmation_text(snapshot, selection, selected)
        if message is None:return
        # Always ask, including when the main waveform already shows this recording.
        if not self.confirm_main_neighbor(message, row, selected, initial=True,
                                          original_path=snapshot['original_rows'][selection[0]]['path']):
            return
        if owner.worker or owner.closing or self.result is not snapshot or (self.cycle_focus_key, self.cycle_index, (self.cursor_us, self.cursor2_us), self.cycle_focus_data) != (selection, ordinal, cursors, selected):
            return
        owner.bookmark_start('pair_report_cycle', lambda stop: inspection.prepare_cycle_navigation(snapshot, selection, ordinal, cursors, selected, stop))

    def install_cycle_navigation(self, value):
        fresh, selection, ordinal, cursors, selected, pair, index, segments = value
        snapshot = self.result
        if snapshot is None or self.selection is None or (fresh['path'], fresh['sha256']) != self.selection[:2]:
            raise ValueError('Report selection changed')
        if any(fresh[key] != snapshot[key] for key in ('original_rows', 'effective_paths', 'data', 'preview')):
            raise ValueError('Report cycle selection changed')
        if (self.cycle_focus_key, self.cycle_index, (self.cursor_us, self.cursor2_us), self.cycle_focus_data) != (selection, ordinal, cursors, selected):
            raise ValueError('Selected cycle changed before display')
        inspection.check_live(fresh)
        self.owner.install_cycle(pair, index, segments, selected)
        self.bind_main_cycle(snapshot, selection, ordinal, cursors, selected)

    def bind_main_cycle(self, snapshot, selection, ordinal, cursors, selected):
        marker = getattr(self.owner, 'cycle_marker', None)
        if marker is not None:
            marker['report_context'] = (snapshot, selection, ordinal, cursors, dict(selected))
            self.owner.refresh_wave()

    def main_cycle_context(self, marker):
        if marker is None or self.result is None:return None
        context = marker.get('report_context')
        if context is None:return None
        snapshot, selection, ordinal, cursors, selected = context
        if (snapshot is not self.result or self.cycle_interval is None
                or (self.cycle_focus_key, self.cycle_index, (self.cursor_us,self.cursor2_us), self.cycle_focus_data)
                   != (selection,ordinal,cursors,selected)):
            return None
        return context

    def main_neighbor_ordinal(self, marker, step):
        context = self.main_cycle_context(marker)
        if context is None:return None
        return inspection.neighbor_ordinal(self.cycle_interval, context[4], step)

    def main_neighbor_details(self, marker):
        context = self.main_cycle_context(marker)
        if context is None:return None
        return inspection.neighbor_details(self.cycle_interval, context[4])

    def neighbor_confirmation_text(self, snapshot, selection, current, target, step):
        """Describe the existing observed list, not a new measurement or scan."""
        if (cycle_focus.focus(snapshot['preview'], self.cycle_interval, selection, current['ordinal']) != current
                or cycle_focus.focus(snapshot['preview'], self.cycle_interval, selection, target['ordinal']) != target
                or inspection.neighbor_ordinal(self.cycle_interval, current, step) != target['ordinal']):
            return None
        details = inspection.neighbor_details(self.cycle_interval, current)
        if details is None:return None
        _, total, _ = details
        t = self.owner.t
        row = snapshot['comparison']['rows'][selection[0]]
        direction = t('Önceki çevrim','Previous cycle') if step == -1 else t('Sonraki çevrim','Next cycle')
        role = t('Referans','Reference') if selection[0] == 0 else t('Aday','Candidate')
        def describe(label, item):
            a,b,c = item['ticks']
            high,low,period = (item[k] for k in ('high_us','low_us','total_us'))
            return (f"{label} {item['ordinal']+1}/{total}: {a}→{b}→{c} tick\n"
                    f"HIGH {high} / LOW {low} / T {period} µs\nHIGH/T {100*high/period:.2f}%")
        durations, pp = nominal_cycle_delta(current, target)
        return (direction + ' — ' + t('Seçili aralık (nominal)','Selected interval (nominal)')
                + f"\n{role} | P{row['page']+1} | CH{selection[1]}\n{row['path']}\n\n"
                + describe(t('Mevcut','Current'),current) + '\n\n'
                + describe(t('Hedef','Target'),target) + '\n\n'
                + t('Nominal fark (hedef − mevcut)','Nominal difference (target − current)') + '\n'
                + durations + '\nHIGH/T ' + pp + ' ' + t('yüzde puan','percentage points') + '\n\n'
                + t('Onaydan sonra rapor ve iki kayıt tam SHA256 doğrulanacak. A/B imleçleri ve görünüm değişecek.',
                    'After approval, full SHA256 of report and both recordings will be checked. A/B cursors and view will change.'))

    def confirm_main_neighbor(self, message, row, current, target=None, *, initial=False, original_path=None, recorded=False):
        """Use the same consent action, with a bounded readable layout for long data."""
        parent = self.owner.window
        items = (current,) if target is None else (current,target)
        if recorded:
            large = any(abs(row[k]) >= 100000 for k in ('a','b','ticks','us'))
        else:
            large = any(abs(item[k]) >= 100000 for item in items
                        for k in ('high_us','low_us','total_us'))
            large = large or any(abs(tick) >= 100000 for item in items for tick in item['ticks'])
        t = self.owner.t
        identity_suffix = ''
        if (initial or recorded) and original_path is not None and original_path != row['path']:
            identity_suffix = '\n\n'+t('Özgün kaynak yolu:','Original source path:')+'\n'+original_path
        digest_suffix = '\n\n'+t('Kaynak SHA256 (rapor): ','Source SHA256 (report): ')+row['sha256']
        if (len(row['path']) <= 80 and len(original_path or '') <= 80 and not large and parent.winfo_screenwidth() >= 800
                and parent.winfo_screenheight() >= 600):
            return messagebox.askyesno('LA05', message+identity_suffix+(digest_suffix if initial or recorded else ''), parent=parent)
        # Replace, rather than precede, the standard consent dialog. Never abbreviate
        # paths, tick values or measurements; scroll only the read-only content.
        previous = parent.grab_current()
        accepted = False
        dialog = Toplevel(parent, name='recorded_pair_consent' if recorded else 'cycle_transfer_consent' if initial else 'cycle_neighbor_consent')
        dialog.withdraw();dialog.title('LA05');dialog.transient(parent)
        def finish(value=False):
            nonlocal accepted
            accepted = value
            dialog.destroy()
        try:
            dialog.protocol('WM_DELETE_WINDOW',finish)
            dialog.bind('<Escape>',lambda e:finish())
            width = min(740, parent.winfo_screenwidth()-40)
            height = min(520, parent.winfo_screenheight()-60)
            x = max(0,min(parent.winfo_rootx()+(parent.winfo_width()-width)//2,parent.winfo_screenwidth()-width-20))
            y = max(0,min(parent.winfo_rooty()+(parent.winfo_height()-height)//2,parent.winfo_screenheight()-height-40))
            dialog.geometry(f'{width}x{height}+{x}+{y}')
            dialog.resizable(False,False)
            heading = (t('Çevrim aktarım onayı — tam metin (kaydırılabilir)',
                         'Cycle transfer consent — full text (scrollable)') if initial else
                       t('Komşu çevrim onayı — tam metin (kaydırılabilir)',
                         'Adjacent cycle consent — full text (scrollable)'))
            if recorded:heading = t('Kayıtlı A/B aktarım onayı — tam metin (kaydırılabilir)',
                                     'Recorded A/B transfer consent — full text (scrollable)')
            ttk.Label(dialog,text=heading,padding=6).pack(fill='x')
            actions = ttk.Frame(dialog,padding=8);actions.pack(side='bottom',fill='x')
            yes = ttk.Button(actions,name='yes',text=t('Evet','Yes'),command=lambda:finish(True))
            no = ttk.Button(actions,name='no',text=t('Hayır','No'),command=finish)
            no.pack(side='right',padx=4);yes.pack(side='right',padx=4)
            body = ttk.Frame(dialog,padding=(8,0,8,0));body.pack(fill='both',expand=True)
            scroll = ttk.Scrollbar(body,orient='vertical');scroll.pack(side='right',fill='y')
            content = Text(body,name='details',wrap='char',width=1,height=1,font='TkDefaultFont',
                           padx=6,pady=4,yscrollcommand=scroll.set)
            content.pack(side='left',fill='both',expand=True);scroll.configure(command=content.yview)
            # Keep the comparison first, and the complete identity in the same text.
            header, identity, rest = message.split('\n',2)
            prefix = row['path']+'\n\n'
            if rest.startswith(prefix):
                message = (header+'\n'+identity+'\n\n'+rest[len(prefix):]+'\n\n'
                           +t('Tam kaynak yolu:','Full source path:')+'\n'+row['path'])
            content.insert('1.0',message+identity_suffix+digest_suffix)
            content.configure(state='disabled')
            def select_all(event):
                content.tag_add('sel','1.0','end-1c')
                return 'break'
            content.bind('<Control-a>',select_all)
            dialog.deiconify();dialog.wait_visibility();dialog.grab_set();no.focus_set()
            parent.wait_window(dialog)
        except TclError:
            accepted = False
        finally:
            try:
                if dialog.winfo_exists():dialog.destroy()
                if previous is not None and previous.winfo_exists():previous.grab_set()
            except TclError:pass
        return accepted

    def open_main_neighbor(self, step):
        owner = self.owner
        if owner.worker or owner.closing or owner.window.grab_current() not in (None,owner.window):return
        marker = owner.valid_cycle_marker()
        context = self.main_cycle_context(marker)
        if context is None or marker['channel'] not in owner.visible_bits():return
        ordinal = self.main_neighbor_ordinal(marker, step)
        if ordinal is None:return
        snapshot, selection, _, cursors, current = context
        target = cycle_focus.focus(snapshot['preview'], self.cycle_interval, selection, ordinal)
        if target is None:return
        message = self.neighbor_confirmation_text(snapshot, selection, current, target, step)
        if message is None:return
        if not self.confirm_main_neighbor(message, snapshot['comparison']['rows'][selection[0]], current, target):return
        if (owner.worker or owner.closing or owner.valid_cycle_marker() is not marker
                or self.main_cycle_context(marker) is not context or marker['channel'] not in owner.visible_bits()):return
        owner.bookmark_start('pair_report_neighbor', lambda stop: (marker, context, step,
            inspection.prepare_neighbor_navigation(snapshot, selection, cursors, current, step, target, stop)))

    def install_neighbor_navigation(self, value):
        marker, context, step, navigation = value
        fresh, selection, ordinal, cursors, selected, pair, index, segments = navigation
        owner = self.owner
        if (owner.valid_cycle_marker() is not marker or self.main_cycle_context(marker) is not context
                or marker['channel'] not in owner.visible_bits() or self.main_neighbor_ordinal(marker, step) != ordinal):
            raise ValueError('Adjacent cycle context changed before display')
        snapshot = context[0]
        if any(fresh[key] != snapshot[key] for key in ('path','sha256','original_rows','effective_paths','data','preview')):
            raise ValueError('Report selection changed')
        inspection.check_live(fresh)
        owner.install_cycle(pair,index,segments,selected)
        self.cycle_index = ordinal
        self.draw_preview()
        self.refresh()
        self.bind_main_cycle(snapshot, selection, ordinal, cursors, selected)

    def step_cycle(self, step):
        if self.owner.worker or self.owner.closing or self.result is None or not 0 <= self.cycle_index+step < self.cycle_count:
            return
        try:
            inspection.check_live(self.result)
        except (ValueError, OSError) as exc:
            self.invalidate(self.owner.t('Rapor doğrulanamadı: ', 'Report verification failed: ')+str(exc))
            self.refresh()
            return
        self.cycle_index += step
        self.draw_preview()
        self.refresh()

    def set_cursor(self, value, role=0):
        if type(role) is not int or role not in (0,1):
            raise ValueError('Invalid cursor role')
        if self.owner.worker or self.owner.closing or self.result is None:
            return
        try:
            inspection.check_live(self.result)
            if value is not None:
                preview.read_cursor(self.result['preview'], value)
        except (ValueError, OSError) as exc:
            self.invalidate(self.owner.t('Rapor doğrulanamadı: ', 'Report verification failed: ')+str(exc))
            self.refresh()
            return
        if role == 0:
            self.cursor_us = value
        else:
            self.cursor2_us = value
        self.draw_preview()
        self.refresh()

    def pick_cursor(self, event):
        if self.result is None:
            return
        value = preview.cursor_at(self.preview_canvas.winfo_width(), self.preview_bounds, event.x, event.y)
        if value is not None:
            self.set_cursor(value,self.cursor_role.get())

    def step_cursor(self, action):
        if self.result is None:
            return
        role = self.cursor_role.get()
        if action == 0:
            self.set_cursor(None,role)
        else:
            lo, hi = self.preview_bounds
            step = max(p['row']['period_us'] for p in self.result['preview']['panels'])
            current = self.cursor_us if role == 0 else self.cursor2_us
            value = current+action*step if current is not None and lo <= current < hi else min(hi-1,max(lo,0))
            self.set_cursor(min(hi-1,max(lo,value)),role)

    def change_preview(self, action):
        if self.owner.worker or self.owner.closing or self.result is None:
            return
        try:
            inspection.check_live(self.result)
            self.preview_bounds = preview.adjust(self.result['preview'], self.preview_bounds, action)
        except (ValueError, OSError) as exc:
            self.invalidate(self.owner.t('Rapor doğrulanamadı: ', 'Report verification failed: ')+str(exc))
            self.refresh()
            return
        self.draw_preview()
        self.refresh()

    def invalidate(self, reason=None):
        self.result = None
        self.preview_bounds = None
        self.cursor_us = None
        self.cursor2_us = None
        self.cursor_role.set(0)
        self.draw_preview()
        for entry in self.entries:
            self.set_entry(entry, '')
        self.detail.configure(text=reason or self.owner.t('Henüz doğrulanmış rapor yok.', 'No verified report yet.'))

    def clear(self):
        if not self.owner.worker and not self.owner.closing:
            self.selection = None; self.replacements = [None, None]
            self.invalidate(); self.refresh()

    def refresh(self):
        ready = not self.owner.worker and not self.owner.closing
        self.open_button.configure(state='normal' if ready else 'disabled')
        self.clear_button.configure(state='normal' if ready else 'disabled')
        selected = self.selection is not None
        for button in (*self.source_buttons, self.reset_button, self.verify_button):
            button.configure(state='normal' if ready and selected else 'disabled')
        for button in self.navigation_buttons:
            button.configure(state='normal' if ready and self.result is not None else 'disabled')
        for action, button in self.preview_buttons.items():
            enabled = ready and self.result is not None and preview.adjust(self.result['preview'], self.preview_bounds, action) != self.preview_bounds
            button.configure(state='normal' if enabled else 'disabled')
        for button in self.cursor_roles:
            button.configure(state='normal' if ready and self.result is not None else 'disabled')
        active = self.cursor_us if self.cursor_role.get() == 0 else self.cursor2_us
        for action, button in self.cursor_buttons.items():
            enabled = ready and self.result is not None and (action != 0 or active is not None)
            button.configure(state='normal' if enabled else 'disabled')
        self.refresh_cycle_buttons()
        if callable(getattr(self.owner,'refresh_cycle_neighbors',None)):
            self.owner.refresh_cycle_neighbors(getattr(self.owner,'cycle_marker',None),ready)
        report_value = self.selection[0]+' | SHA256 '+self.selection[1] if selected else ''
        if self.selected_report.get() != report_value:
            self.set_entry(self.selected_report, report_value)
        for i, entry in enumerate(self.source_entries):
            if not selected:
                value = ''
            else:
                original = self.selection[2][i]['path']
                effective = self.replacements[i] or original
                if self.result is not None:
                    effective = self.result['effective_paths'][i]
                status = self.owner.t('Doğrulandı: ', 'Verified: ') if self.result is not None else self.owner.t('Bekliyor: ', 'Pending: ')
                value = status+effective
                if effective != original:
                    value += self.owner.t(' | Özgün: ', ' | Original: ')+original
            if entry.get() != value:
                self.set_entry(entry, value)

    def request(self):
        owner = self.owner
        if owner.worker or owner.closing:
            return
        path = filedialog.askopenfilename(parent=owner.window, filetypes=[('LA43-R23 JSON', '*.json')])
        if not path or owner.worker or owner.closing:
            return
        self.selection = None; self.replacements = [None, None]
        try:
            path = str(Path(path).absolute())
            raw, _ = inspection.read_bytes(path)
            _, rows = inspection.decode(raw)
            self.selection = (path, hashlib.sha256(raw).hexdigest(), rows)
        except (ValueError, OSError) as exc:
            self.invalidate(owner.t('Rapor doğrulanamadı: ', 'Report verification failed: ')+str(exc))
            self.refresh()
            return
        self.verify()

    def choose_source(self, role):
        owner = self.owner
        if owner.worker or owner.closing or self.selection is None:
            return
        selected = self.selection
        title = owner.t('Referans kaynağı seç', 'Choose reference source') if role == 0 else owner.t('Karşılaştırılan kaynağı seç', 'Choose candidate source')
        path = filedialog.askopenfilename(parent=owner.window, title=title, filetypes=[('JSONL', '*.jsonl')])
        if not path or owner.worker or owner.closing or self.selection is not selected:
            return
        self.replacements[role] = str(Path(path).absolute())
        self.invalidate(owner.t('Geçici yol seçildi; yeniden doğrula.', 'Temporary path selected; reverify.'))
        self.refresh()

    def reset_paths(self):
        if not self.owner.worker and not self.owner.closing and self.selection is not None:
            self.replacements = [None, None]
            self.invalidate(self.owner.t('Özgün yollar seçildi; yeniden doğrula.', 'Original paths selected; reverify.'))
            self.refresh()

    def verify(self):
        owner = self.owner
        if owner.worker or owner.closing or self.selection is None:
            return
        path, digest, _ = self.selection
        replacements = tuple(self.replacements)
        self.invalidate(owner.t('Rapor ve iki kaynak doğrulanıyor…', 'Verifying report and both sources…'))
        owner.bookmark_start('pair_report_review', lambda stop: inspection.inspect_report(path, stop, replacements=replacements, expected_sha256=digest))

    def install(self, result):
        inspection.check_live(result)
        if self.selection is None or (result['path'], result['sha256']) != self.selection[:2]:
            raise ValueError('Report selection changed')
        if self.result is None or self.result['preview'] != result['preview']:
            self.preview_bounds = (result['preview']['lo'], result['preview']['hi'])
            self.cursor_us = None
            self.cursor2_us = None
            self.cursor_role.set(0)
            self.cycle_key = None
            self.cycle_index = 0
            self.cycle_focus_key = None
        self.result = result
        t = self.owner.t
        data, fresh = result['data'], result['comparison']
        self.set_entry(self.entries[0], result['path']+' | SHA256 '+result['sha256'])
        for i, key in enumerate(('reference', 'candidate')):
            e = data[key]
            self.set_entry(self.entries[i+1], e['source_path']+' | SHA256 '+e['source_sha256'])
            self.set_entry(self.entries[i+3], e['label']+' | '+e['note'])
        delta = (t('Yeniden hesaplanan fark: ', 'Recomputed delta: ')+f"{fresh['delta_us']:+d} µs" if fresh['comparable'] else
                 t('Fark yok: fiziksel gruplar farklı.', 'No delta: physical groups differ.'))
        self.detail.configure(text=t('Doğrulanmış anlık rapor; imza doğrulaması değildir.', 'Verified report snapshot; not signature authentication.')+'\n'
                              + t('Referans: ', 'Reference: ')+pair_text(fresh['rows'][0])+' | '+data['reference']['record_version']+'\n'
                              + t('Karşılaştırılan: ', 'Candidate: ')+pair_text(fresh['rows'][1])+' | '+data['candidate']['record_version']+'\n'+delta)
        self.draw_preview()
        self.refresh()


    def recorded_pair_confirmation_text(self, snapshot, role):
        """Describe only the verified saved pair, never an inferred cycle."""
        if type(role) is not int or role not in (0,1):return None
        row = snapshot['comparison']['rows'][role]
        original = snapshot['original_rows'][role]
        if row != dict(original,path=snapshot['effective_paths'][role]):return None
        t = self.owner.t
        name = t('Referans','Reference') if role == 0 else t('Aday','Candidate')
        relations = {'after':t('B, A sonrasında','B after A'),
                     'before':t('B, A öncesinde','B before A'),
                     'same_tick':t('Aynı tick, farklı kanallar','Same tick, different channels'),
                     'same_edge':t('Aynı kenar','Same edge')}
        def edge(key):
            direction = t('yükselen','rising') if row['p'+key] else t('düşen','falling')
            return f"{key.upper()}: {row[key]} tick | CH{row['c'+key]+1} | {direction}"
        return (t('Kayıtlı A/B ölçümünü ana dalgada aç?','Open recorded A/B pair in main wave?')
                + f"\n{name} | P{row['page']+1}\n{row['path']}\n\n"
                + edge('a') + '\n' + edge('b') + '\n'
                + t('İlişki: ','Relation: ') + relations[row['kind']] + '\n'
                + t('Nominal B − A: ','Nominal B − A: ') + f"{row['ticks']:+d} tick | {row['us']:+d} µs\n\n"
                + t('Onaydan sonra rapor ve iki kayıt tam SHA256 doğrulanacak. A/B imleçleri ve görünüm değişecek.',
                    'After approval, full SHA256 of report and both recordings will be checked. A/B cursors and view will change.'))

    def open_pair(self, role):
        owner = self.owner
        if owner.worker or owner.closing or self.result is None or owner.window.grab_current() not in (None,owner.window):
            return
        snapshot = self.result
        message = self.recorded_pair_confirmation_text(snapshot,role)
        if message is None:return
        row = snapshot['comparison']['rows'][role]
        if not self.confirm_main_neighbor(message,row,None,recorded=True,original_path=snapshot['original_rows'][role]['path']):
            return
        if owner.worker or owner.closing or self.result is not snapshot:
            return
        owner.bookmark_start('pair_report_open', lambda stop: inspection.prepare_navigation(snapshot, role, stop))

    def install_navigation(self, value):
        fresh, role, index, segments = value
        snapshot = self.result
        if snapshot is None or self.selection is None or (fresh['path'], fresh['sha256']) != self.selection[:2]:
            raise ValueError('Report selection changed')
        for key in ('original_rows', 'effective_paths', 'data'):
            if fresh[key] != snapshot[key]:
                raise ValueError('Report navigation selection changed')
        self.install(fresh)
        inspection.check_live(fresh)
        self.owner.install_pair(fresh['comparison']['rows'][role], index, segments)
