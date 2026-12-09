"""Inline R22 controls for the existing measurement memory section."""
from pathlib import Path
from tkinter import ttk, filedialog
import wave_pair_compare as comparison
import wave_pair_report as reporting


def pair_text(row):
    arrow = lambda p: '↑' if p else '↓'
    return (f"CH{row['ca']+1}{arrow(row['pa'])} → CH{row['cb']+1}{arrow(row['pb'])}"
            f" | P{row['page']+1} | A{row['a']}/B{row['b']} | {row['us']:+d} µs")


class PairComparisonPanel:
    def __init__(self, owner):
        self.owner = owner
        self.rows = ()
        self.result = None
        t = owner.t
        frame = ttk.LabelFrame(owner.section_frames['memory'], padding=3,
                               text=t('İki ölçümü karşılaştır', 'Compare two saved pairs'))
        frame.pack(fill='x')
        self.choices, self.identities, self.open_buttons = [], [], []
        for i, title in enumerate((t('Referans', 'Reference'), t('Karşılaştırılan', 'Candidate'))):
            ttk.Label(frame, text=title).grid(row=i*2, column=0, sticky='w', padx=2)
            choice = ttk.Combobox(frame, state='disabled', width=43)
            choice.grid(row=i*2, column=1, sticky='ew', padx=2)
            choice.bind('<<ComboboxSelected>>', self.selection_changed)
            self.choices.append(choice)
            button = ttk.Button(frame, text=t('Konumu aç', 'Open pair'),
                                command=lambda i=i: self.open_pair(i), state='disabled')
            button.grid(row=i*2, column=2, padx=2)
            self.open_buttons.append(button)
            identity = ttk.Entry(frame, state='readonly', width=43)
            identity.grid(row=i*2+1, column=1, columnspan=2, sticky='ew', padx=2)
            self.identities.append(identity)
        self.run = ttk.Button(frame, text=t('Doğrula ve karşılaştır', 'Verify and compare'),
                              command=self.request, state='disabled')
        self.run.grid(row=4, column=0, columnspan=3, sticky='w', pady=2)
        self.report_button = ttk.Button(frame, text=t('Servis raporu (JSON)', 'Service report (JSON)'),
                                        command=self.export_report, state='disabled')
        self.report_button.grid(row=4, column=1, columnspan=2, sticky='e', pady=2)
        self.detail = ttk.Label(frame, wraplength=680, justify='left')
        self.detail.grid(row=5, column=0, columnspan=3, sticky='w', padx=2)
        frame.columnconfigure(1, weight=1)
        self.refresh()

    def selected(self):
        return tuple(self.rows[w.current()] if 0 <= w.current() < len(self.rows) else None
                     for w in self.choices)

    def invalidate(self):
        self.result = None
        self.detail.configure(text=self.owner.t('İki farklı kayıtlı ölçüm seçin; doğrulama gerekli.',
                                               'Choose two distinct saved pairs; verification required.'))

    def selection_changed(self, _event=None):
        self.invalidate()
        self.refresh()

    def refresh(self):
        owner = self.owner
        rows = tuple(dict(r) for r in owner.bookmarks)
        if rows != self.rows:
            previous = self.selected()
            self.rows = rows
            values = tuple(f"{i+1}. {Path(r['path']).name} | {pair_text(r)}" for i, r in enumerate(rows))
            for w, old in zip(self.choices, previous):
                w.configure(values=values)
                if old in rows:
                    w.current(rows.index(old))
                else:
                    w.set('')
            self.invalidate()
        selected = self.selected()
        if self.result is not None and selected != self.result['rows']:
            self.invalidate()
        if self.result is None and not self.detail.cget('text'):
            self.invalidate()
        ready = not owner.worker and not owner.closing
        for w, identity, row in zip(self.choices, self.identities, selected):
            w.configure(state='readonly' if ready and rows else 'disabled')
            text = '' if row is None else row['path'] + ' | SHA256 ' + row['sha256']
            if identity.get() != text:
                identity.configure(state='normal')
                identity.delete(0, 'end'); identity.insert(0, text)
                identity.configure(state='readonly')
        self.run.configure(state='normal' if ready and None not in selected and selected[0] != selected[1] else 'disabled')
        for b in (*self.open_buttons, self.report_button):
            b.configure(state='normal' if ready and self.result is not None else 'disabled')

    def request(self):
        owner = self.owner
        if owner.worker or owner.closing:
            return
        a, b = self.selected()
        if a is None or b is None or a == b:
            return
        self.invalidate()
        self.refresh()
        owner.bookmark_start('pair_compare', lambda stop: comparison.compare(a, b, stop))

    def install(self, result):
        if self.selected() != result['rows']:
            raise ValueError('Comparison selection changed')
        comparison.check_live(result)
        self.result = result
        t = self.owner.t
        a, b = result['rows']
        delta = (t('Fark (karşılaştırılan − referans)', 'Difference (candidate − reference)')
                 + f": {result['delta_us']:+d} µs" if result['comparable'] else
                 t('Fark hesaplanmadı: fiziksel kanal/yön grupları farklı.',
                   'Delta not computed: physical channel/edge groups differ.'))
        self.detail.configure(text=t('Doğrulanmış anlık sonuç', 'Verified snapshot') + '\n'
                              + t('Referans: ', 'Reference: ') + pair_text(a) + '\n'
                              + t('Karşılaştırılan: ', 'Candidate: ') + pair_text(b) + '\n'
                              + delta + ' | ' + t('Nominal; fiziksel nedensellik kanıtı değil.',
                                                   'Nominal; not proof of physical causality.'))
        self.refresh()

    def validate_navigation(self):
        if self.result is None or self.selected() != self.result['rows']:
            raise ValueError('Comparison selection changed')
        comparison.check_live(self.result)

    def open_pair(self, which):
        owner = self.owner
        if owner.worker or owner.closing or self.result is None or self.selected() != self.result['rows']:
            return
        try:
            self.validate_navigation()
        except (ValueError, OSError) as exc:
            self.invalidate(); self.refresh()
            owner.status.configure(text=str(exc))
            return
        owner.open_group_pair(self.result['rows'][which], 'pair_compare_open')

    def export_report(self):
        owner = self.owner
        if owner.worker or owner.closing or self.result is None:
            return
        snapshot = self.result
        try:
            self.validate_navigation()
        except (ValueError, OSError) as exc:
            self.invalidate(); self.refresh()
            owner.status.configure(text=str(exc))
            return
        path = filedialog.asksaveasfilename(parent=owner.window, defaultextension='.json',
                                          filetypes=[('LA43-R23 JSON', '*.json')])
        if not path or owner.worker or owner.closing or self.result is not snapshot:
            return
        if self.selected() != snapshot['rows']:
            self.invalidate(); self.refresh()
            return
        owner.bookmark_start('pair_report', lambda stop: reporting.report(snapshot, path, stop))
