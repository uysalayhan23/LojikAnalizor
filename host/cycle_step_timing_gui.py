"""R43 read-only step timing child of the R42 reference tool."""
import gc
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog
from pathlib import Path
from cycle_reference_gui import ReferenceApp
import cycle_step_timing as step
import multi_cycle_reference as multi
from session_index import SessionIndex


class StepTimingApp(ReferenceApp):
    def __init__(self, root, language, model, sources=(), target=''):
        self.root=root;self.tr=language=='TR';self.model=multi.decode(multi.encode(model))
        self.source_paths=tuple(sources);self.target=tk.StringVar(root,target)
        self.result=self.path=self.wave=self.job=self.timer=self.selected_id=None
        self.stop=threading.Event();self.messages=queue.Queue();self.controls=[]
        root.title(self.t('Çevrim adım süreleri','Cycle step timing'));root.geometry('1100x760')
        bar=ttk.Frame(root,padding=6);bar.pack(fill='x')
        self.source_label=ttk.Label(bar);self.source_label.pack(side='left')
        for tr,en,fn in [('Kaynak seç','Choose sources',self.choose_sources),('Hedef seç','Choose target',self.choose_target),('Analiz et','Analyze',self.analyze)]:
            b=ttk.Button(bar,text=self.t(tr,en),command=fn);b.pack(side='left',padx=3);self.controls.append(b)
        self.analyze_button=self.controls[-1]
        self.trend_button=ttk.Button(bar,text=self.t("Süre trendleri","Step trends"),command=self.open_trends);self.trend_button.pack(side="left",padx=3)
        self.report_button=ttk.Button(bar,text=self.t("Trend raporu","Trend report"),command=self.open_report);self.report_button.pack(side="left",padx=3)
        ttk.Button(bar,text=self.t('İptal','Cancel'),command=self.stop.set).pack(side='right')
        ttk.Label(root,textvariable=self.target,wraplength=1050).pack(fill='x')
        ttk.Label(root,text=self.t('Tamamlanmış çevrimler; 100 µs/tick nominal. Aralık fiziksel tolerans veya bağımsız deney kanıtı değildir.','Complete cycles; nominal 100 µs/tick. Envelopes are not physical tolerances or independent experiment evidence.'),wraplength=1050).pack(fill='x')
        self.workflow=ttk.Label(root,wraplength=1050,padding=4);self.workflow.pack(fill='x')
        self.tabs=ttk.Notebook(root);self.tabs.pack(fill='both',expand=True)
        proof=ttk.Frame(self.tabs);self.report=ttk.Frame(self.tabs)
        self.tabs.add(proof,text=self.t('Adım dağılımları','Step distributions'));self.tabs.add(self.report,text=self.t('Sapmalar','Deviations'))
        self.variant=ttk.Combobox(proof,state='readonly');self.variant.pack(fill='x');self.variant.bind('<<ComboboxSelected>>',lambda e:self.render_steps())
        self.steps=self.table(proof,('ordinal','state','n','min','max','mean','sd','sources'),('Step','Hex','N','Min','Max','Mean','SD','Sources'),8)
        self.steps.bind('<<TreeviewSelect>>',lambda e:self.render_sources())
        self.sources=self.table(proof,('sha','n','min','max','mean','sd'),('SHA256','N','Min','Max','Mean','SD'),6);self.sources.column('sha',width=490)
        self.labels=dict(zip(step.STATUSES,[self.t('Kısa','Short'),self.t('Uzun','Long'),self.t('Aralıkta','Within'),self.t('Kaynak boşluğu','Source gap'),self.t('Zayıf destek','Weak support'),self.t('Yetersiz','Insufficient'),self.t('Yeni sıra','Novel')]))
        self.summary=ttk.Label(self.report,wraplength=1050);self.summary.pack(fill='x')
        bar=ttk.Frame(self.report);bar.pack(fill='x');self.filter=tk.StringVar(root,self.labels['long'])
        box=ttk.Combobox(bar,textvariable=self.filter,values=tuple(self.labels.values()),state='readonly');box.pack(side='left');box.bind('<<ComboboxSelected>>',lambda e:self.render_rows())
        self.retained=ttk.Label(bar);self.retained.pack(side='left');self.nav={}
        for k,tr,en in [('first','İlk örnek','First sample'),('last','Son örnek','Last sample')]:
            b=ttk.Button(bar,text=self.t(tr,en),command=lambda k=k:self.navigate(k));b.pack(side='left');self.nav[k]=b
        self.rows=self.table(self.report,('cycle','sequence','step','ticks','delta','support','first','last'),('Cycle','Sequence','Step','Tick','Δ mean','Support','First','Last'),5)
        self.rows.bind('<<TreeviewSelect>>',lambda e:self.selection_changed());self.canvas=tk.Canvas(self.report,bg='#101827',height=230);self.canvas.pack(fill='both',expand=True);self.canvas.bind('<Configure>',lambda e:self.draw())
        self.info=ttk.Label(root,wraplength=1050);self.info.pack(fill='x')
        self.update_paths();root.protocol('WM_DELETE_WINDOW',self.close);self.timer=root.after(40,self.poll)

    def update_paths(self):
        self.source_label.configure(text=f"{len(self.source_paths)}/{len(self.model['records'])} "+self.t('kaynak','sources'));self.refresh()
    def reset(self):
        self.result=None;self.path=None;self.variant.configure(values=());self.variant.set('');self.summary.configure(text='');self.render_steps();self.render_rows();self.update_paths()
    def choose_sources(self):
        if self.job:return
        paths=filedialog.askopenfilenames(parent=self.root,filetypes=[('JSONL','*.jsonl'),('All','*')])
        if paths:self.source_paths=tuple(paths);self.reset()
    def choose_target(self):
        if self.job:return
        path=filedialog.askopenfilename(parent=self.root,filetypes=[('JSONL','*.jsonl'),('All','*')])
        if path:self.target.set(path);self.reset()
    def analyze(self):
        if self.job or not self.target.get() or len(self.source_paths)!=len(self.model['records']):return
        paths,p,m=self.source_paths,self.target.get(),self.model
        self.reset()
        def work(stop):
            evidence=step.learn([SessionIndex(x) for x in paths],m,stop)
            r=step.diagnose(SessionIndex(p),evidence,cancelled=stop)
            return 'result',(p,dict(r,model=evidence['model'],evidence=evidence))
        self.launch(work)
    def refresh(self):
        for b in self.controls:b.configure(state='disabled' if self.job else 'normal')
        self.analyze_button.configure(state='normal' if not self.job and self.target.get() and len(self.source_paths)==len(self.model['records']) else 'disabled')
        for b in self.nav.values():b.configure(state='normal' if not self.job and self.selected() else 'disabled')
        self.trend_button.configure(state='normal' if not self.job and self.result else 'disabled')
        self.report_button.configure(state='normal' if not self.job and self.result and self.result['evidence']['variants'] else 'disabled')
        if self.job:msg=self.t('Özgün kaynaklar ve hedef kayıt işleniyor.','Checking original sources and target recording.')
        elif len(self.source_paths)!=len(self.model['records']):msg=self.t('Modelin tüm özgün kaynaklarını seçin.','Choose all original model sources.')
        elif not self.target.get().strip():msg=self.t('Hedef kayıt seçin.','Choose target recording.')
        elif not self.result:msg=self.t('Analiz et: kaynak doğrulaması ve hedef teşhisi zorunlu. Hata ayrıntısı aşağıda.','Analyze: source verification and target diagnosis required. Error details below.')
        elif not self.result['evidence']['variants']:msg=self.t('Karşılaştırılabilir referans varyantı yok.','No comparable reference variant.')
        else:msg=self.t('Trend raporu: 2–8 farklı hedef seçin. Gecikme yükü → Matris → Kritik olaylar → Olay çevrimi / Tam CSV.','Trend report: choose 2–8 distinct targets. Delay burden → Matrix → Critical events → Event cycle / Full CSV.')
        self.workflow.configure(text=msg)
    def render(self):
        r=self.result;self.keys=sorted(r['evidence']['variants']);self.variant.configure(values=[self.sequence(k) for k in self.keys])
        if self.keys:self.variant.current(0)
        self.render_steps();self.summary.configure(text=f"N={r['complete']} | SHA256 {r['source_sha256']}\n"+' | '.join(f'{self.labels[k]}: {r["counts"][k]}' for k in step.STATUSES));self.render_rows();self.tabs.select(self.report)
    def current_steps(self):
        i=self.variant.current();return self.result['evidence']['variants'][self.keys[i]] if self.result and i>=0 else []
    @staticmethod
    def values(s):return s['n'],s['min'],s['max'],f"{s['mean']:.3f}",f"{s['stddev']:.3f}"
    def render_steps(self):
        self.steps.delete(*self.steps.get_children());self.sources.delete(*self.sources.get_children())
        for i,s in enumerate(self.current_steps()):self.steps.insert('','end',iid=str(i),values=(i+1,f'{self.keys[self.variant.current()][i]:02X}',*self.values(s),len(s['sources'])))
    def render_sources(self):
        self.sources.delete(*self.sources.get_children());sel=self.steps.selection();stats=self.current_steps()
        if sel and stats:
            for sha,s in stats[int(sel[0])]['sources'].items():self.sources.insert('','end',values=(sha,*self.values(s)))
    def render_rows(self):
        self.clear_wave();self.selected_id=None;self.rows.delete(*self.rows.get_children());self.retained.configure(text='')
        if self.result:
            k=self.category();rs=self.result['rows'][k];self.retained.configure(text=f'{len(rs)}/{self.result["counts"][k]}')
            for i,r in enumerate(rs):self.rows.insert('','end',iid=str(i),values=(r['cycle'],self.sequence(r['sequence']),r['ordinal'],r['ticks'],'—' if r['delta_mean'] is None else f'{r["delta_mean"]:+.3f}',len(r['support']),self.pos(r['first']),self.pos(r['last'])))
        self.refresh()
    def navigate(self,which):
        s=self.selected()
        if self.job or s is None:return
        self.clear_wave();p,r=self.path,self.result;self.launch(lambda stop:('wave',(s,step.locate(SessionIndex(p),r,*s,which,stop))))

    def open_trends(self):
        if self.job or not self.result:return
        from cycle_step_trend_gui import TrendApp
        parent=self.root;previous=parent.grab_current();child=tk.Toplevel(parent);child.transient(parent)
        try:
            TrendApp(child,'TR' if self.tr else 'EN',self.result['evidence'],self.path)
            child.grab_set();parent.wait_window(child)
        finally:
            if child.winfo_exists():child.destroy()
            if previous is not None and previous.winfo_exists():previous.grab_set()

    def open_report(self):
        if self.job or not self.result or not self.result['evidence']['variants']:return
        from cycle_step_report_gui import open_report
        open_report(self.root,'TR' if self.tr else 'EN',self.result['evidence'],self.path)
