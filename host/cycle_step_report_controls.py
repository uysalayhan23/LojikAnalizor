"""Native R43-R2 report controls; callbacks belong to the recording adapter."""
import tkinter as tk
from tkinter import ttk


class ReportControls(ttk.Frame):
    def __init__(self, parent, tr, navigate, export, invalidate):
        super().__init__(parent, padding=5)
        self.tr=tr; self.navigate=navigate; self.export=export; self.invalidate=invalidate
        self.snapshot=None; self.record=None; self.points=[]; self.busy=False
        bar=ttk.Frame(self); bar.pack(fill='x')
        ttk.Label(bar,text=self.t('Gecikme eşiği (ardışık çevrim)','Delay threshold (adjacent cycles)')).pack(side='left')
        self.threshold=ttk.Combobox(bar,state='readonly',values=list(range(2,101)),width=5)
        self.threshold.set('3');self.threshold.pack(side='left',padx=5)
        self.threshold.bind('<<ComboboxSelected>>',lambda e:self.invalidate())
        self.export_button=ttk.Button(bar,text=self.t('Tam CSV kaydet','Save full CSV'),command=self.export)
        self.export_button.pack(side='right')
        self.summary=ttk.Label(self,wraplength=1080,justify='left');self.summary.pack(fill='x')
        row=ttk.Frame(self);row.pack(fill='x')
        ttk.Label(row,text=self.t('Grafik örneği','Plot observation')).pack(side='left')
        self.point=ttk.Combobox(row,state='disabled',width=32);self.point.pack(side='left',padx=4)
        self.point.bind('<<ComboboxSelected>>',lambda e:self.refresh())
        self.which=ttk.Combobox(row,state='readonly',values=(self.t('Başlangıç','First'),self.t('Son örnek','Last')),width=12)
        self.which.current(0);self.which.pack(side='left')
        self.point_button=ttk.Button(row,text=self.t('Örneğe git','Go to point'),command=self.go_point);self.point_button.pack(side='left',padx=4)
        self.onset_buttons={}
        for key,tr_text,en in [('before','Önceki','Before'),('start','Gecikme başlangıcı','Delay onset'),('confirmed','Doğrulama','Confirmation')]:
            b=ttk.Button(row,text=self.t(tr_text,en),command=lambda k=key:self.go_onset(k));b.pack(side='left',padx=2);self.onset_buttons[key]=b
        self.refresh()

    def t(self,tr,en):return tr if self.tr else en

    def set_snapshot(self,snapshot):
        self.snapshot=snapshot;self.set_record(None)

    def set_record(self,record):
        self.record=record if self.snapshot is not None and type(record) is int and 0<=record<len(self.snapshot['reports']) else None
        r=self.current_report();self.points=[] if r is None else r['points']
        self.point.configure(values=[f"#{p['occurrence']} | {p['ticks']} tick | P{p['first'][0]+1}:{p['first'][1]} | {p['status']}" for p in self.points])
        self.point.set('')
        if self.points:self.point.current(0)
        if r is None:
            msg=self.t('Bir kayıt seçin. Başlangıç, gözlenen uzun adım dizisidir; fiziksel arıza zamanı değildir.','Select a record. Onset is an observed long-step run, not the physical fault time.')
        elif not r.get('onset'):
            msg=self.t('Seçilen eşikte ardışık uzun adım dizisi gözlenmedi.','No adjacent long-step run observed at the selected threshold.')
        else:
            o=r['onset'];a,b=o['start'],o['confirmed'];p=o['before']
            prior=self.t('Önceki bitişik gözlem yok','No preceding adjacent observation') if p is None else f"#{p['occurrence']} P{p['first'][0]+1}:{p['first'][1]}"
            msg=self.t('Gözlenen başlangıç','Observed onset')+f" #{a['occurrence']} P{a['first'][0]+1}:{a['first'][1]} → #{b['occurrence']} P{b['first'][0]+1}:{b['first'][1]} ({o['threshold']}) | "+prior
        self.summary.configure(text=msg);self.refresh()

    def current_report(self):
        return None if self.snapshot is None or self.record is None else self.snapshot['reports'][self.record]

    def select_occurrence(self,rank):
        for i,p in enumerate(self.points):
            if p['occurrence']==rank:
                self.point.current(i);self.refresh();return True
        return False

    def set_busy(self,busy):self.busy=busy;self.refresh()

    def refresh(self):
        self.threshold.configure(state='disabled' if self.busy else 'readonly')
        self.export_button.configure(state='normal' if self.snapshot is not None and not self.busy else 'disabled')
        self.point.configure(state='readonly' if self.points and not self.busy else 'disabled')
        self.which.configure(state='disabled' if self.busy else 'readonly')
        self.point_button.configure(state='normal' if self.points and self.point.current()>=0 and not self.busy else 'disabled')
        r=self.current_report();o=r.get('onset') if r else None
        for k,b in self.onset_buttons.items():b.configure(state='normal' if o and o.get(k) is not None and not self.busy else 'disabled')

    def endpoint(self):return 'last' if self.which.current()==1 else 'first'

    def go_point(self):
        i=self.point.current()
        if not self.busy and self.record is not None and 0<=i<len(self.points):self.navigate(self.record,'point',self.points[i]['occurrence'],self.endpoint())

    def go_onset(self,key):
        r=self.current_report();o=r.get('onset') if r else None
        if not self.busy and o and o.get(key) is not None:self.navigate(self.record,'onset',key,self.endpoint())
