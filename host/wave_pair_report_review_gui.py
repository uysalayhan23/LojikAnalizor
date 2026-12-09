"""Inline report inspection, separate from saved-pair selection and memory."""
from tkinter import ttk, filedialog
from wave_pair_compare_gui import pair_text
import wave_pair_report_review as inspection


class PairReportReviewPanel:
    def __init__(self, owner):
        self.owner = owner
        self.result = None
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
        frame.columnconfigure(1, weight=1)
        self.invalidate()
        self.refresh()

    def set_entry(self, entry, value):
        entry.configure(state='normal'); entry.delete(0, 'end'); entry.insert(0, value); entry.configure(state='readonly')

    def invalidate(self, reason=None):
        self.result = None
        for entry in self.entries:
            self.set_entry(entry, '')
        self.detail.configure(text=reason or self.owner.t('Henüz doğrulanmış rapor yok.', 'No verified report yet.'))

    def clear(self):
        if not self.owner.worker and not self.owner.closing:
            self.invalidate(); self.refresh()

    def refresh(self):
        ready = not self.owner.worker and not self.owner.closing
        self.open_button.configure(state='normal' if ready else 'disabled')
        self.clear_button.configure(state='normal' if ready else 'disabled')

    def request(self):
        owner = self.owner
        if owner.worker or owner.closing:
            return
        path = filedialog.askopenfilename(parent=owner.window, filetypes=[('LA43-R23 JSON', '*.json')])
        if not path or owner.worker or owner.closing:
            return
        self.invalidate(owner.t('Rapor ve iki kaynak doğrulanıyor…', 'Verifying report and both sources…'))
        owner.bookmark_start('pair_report_review', lambda stop: inspection.inspect_report(path, stop))

    def install(self, result):
        inspection.check_live(result)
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
        self.refresh()
