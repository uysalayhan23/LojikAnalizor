"""Native R43-R1 comparison of a verified R43 evidence snapshot."""
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog
from pathlib import Path
from cycle_reference_gui import ReferenceApp
from session_index import SessionIndex
import cycle_step_trend as trend

COLORS = ('#087e8b','#b45309','#7c3aed','#be185d','#2563eb','#15803d','#b91c1c','#475569')


class TrendApp(ReferenceApp):
    def __init__(self, root, language, evidence, target=''):
        self.root=root;self.tr=language=='TR';self.evidence=evidence
        self.paths=(target,) if target else ();self.path=self.result=self.wave=self.job=self.timer=self.selected_id=None
        self.stop=threading.Event();self.messages=queue.Queue();self.controls=[]
        root.title(self.t('Çevrim adım trendleri','Cycle step trends'));root.geometry('1180x820')
        bar=ttk.Frame(root,padding=6);bar.pack(fill='x')
        self.choose_button=ttk.Button(bar,text=self.t('2–8 hedef kayıt seç','Choose 2–8 targets'),command=self.choose);self.choose_button.pack(side='left')
        self.keys=sorted(evidence['variants']);self.variant=ttk.Combobox(bar,state='readonly',values=[self.sequence(k) for k in self.keys],width=32);self.variant.pack(side='left');self.variant.current(0);self.variant.bind('<<ComboboxSelected>>',self.change_variant)
        self.ordinal=ttk.Combobox(bar,state='readonly',width=6);self.ordinal.pack(side='left');self.ordinal.bind('<<ComboboxSelected>>',lambda e:self.reset());self.ordinal.configure(values=list(range(1,len(self.keys[0])+1)));self.ordinal.current(0)
        self.run_button=ttk.Button(bar,text=self.t('Karşılaştır','Compare'),command=self.analyze);self.run_button.pack(side='left')
        ttk.Button(bar,text=self.t('İptal','Cancel'),command=self.stop.set).pack(side='right')
        self.info=ttk.Label(root,wraplength=1120);self.info.pack(fill='x')
        self.files=ttk.Label(root,wraplength=1120);self.files.pack(fill='x')
        ttk.Label(root,text=self.t('Anlık doğrulanmış R43 referansı; x = aynı varyantın gözlenen çevrim sırası, zaman değil. İlk/son 100 nokta; istatistikler tüm eşleşmeleri kapsar.','Verified R43 reference snapshot; x = observed occurrence rank, not elapsed time. First/last 100 points; statistics include every match.'),wraplength=1120).pack(fill='x')
        self.summary=ttk.Label(root,wraplength=1120);self.summary.pack(fill='x')
        self.rows=self.table(root,('record','coverage','n','range','mean','slope','change','streak','first','selected'),(self.t('Kayıt','Record'),self.t('Kapsam','Coverage'),'N','Min–max',self.t('Ort.','Mean'),self.t('Eğim','Slope'),'Δ5',self.t('Geç dizi','Long streak'),self.t('İlk sapma','First deviation'),self.t('Seçili adım','Selected step')),5)
        self.rows.bind('<<TreeviewSelect>>',lambda e:self.selection_changed());self.rows.column('record',width=145);self.rows.column('first',width=140);self.rows.column('selected',width=140)
        self.graph=tk.Canvas(root,bg='#ffffff',height=240);self.graph.pack(fill='both',expand=True);self.graph.bind('<Configure>',lambda e:self.plot())
        bar=ttk.Frame(root);bar.pack(fill='x');self.nav={}
        for key,tr,en in [('first_deviation','İlk sapmaya git','Go to first deviation'),('first_selected','İlk seçili adım sapmasına git','Go to first selected-step deviation')]:
            b=ttk.Button(bar,text=self.t(tr,en),command=lambda k=key:self.navigate(k));b.pack(side='left',padx=3);self.nav[key]=b
        self.identity=ttk.Label(root,wraplength=1120);self.identity.pack(fill='x')
        self.canvas=tk.Canvas(root,bg='#101827',height=215);self.canvas.pack(fill='both',expand=True);self.canvas.bind('<Configure>',lambda e:self.draw())
        self.reset();root.protocol('WM_DELETE_WINDOW',self.close);self.timer=root.after(40,self.poll)

    def choose(self):
        if self.job:return
        paths=filedialog.askopenfilenames(parent=self.root,filetypes=[('JSONL','*.jsonl'),('All','*')])
        if paths:self.paths=tuple(paths);self.reset()
    def change_variant(self,event=None):
        self.ordinal.configure(values=list(range(1,len(self.keys[self.variant.current()])+1)));self.ordinal.current(0);self.reset()
    def reset(self):
        self.result=self.path=None;self.clear_wave();self.rows.delete(*self.rows.get_children());self.summary.configure(text='');self.identity.configure(text='');self.files.configure(text=' | '.join(str(Path(p)) for p in self.paths));self.plot();self.refresh()
    def analyze(self):
        if self.job or not 2<=len(self.paths)<=trend.MAX_TARGETS:return
        paths=self.paths;seq=self.keys[self.variant.current()];ordinal=int(self.ordinal.get());evidence=self.evidence
        self.reset()
        self.launch(lambda stop:('result',(paths,dict(trend.compare([SessionIndex(p) for p in paths],evidence,seq,ordinal,stop),model=evidence['model']))))
    def selected(self):
        s=self.rows.selection();return int(s[0]) if self.result and s else None
    def selection_changed(self):
        self.clear_wave();i=self.selected()
        self.identity.configure(text='' if i is None else f"{self.path[i]} | SHA256 {self.result['reports'][i]['source_sha256']}")
        self.refresh()
    def refresh(self):
        busy=bool(self.job);self.choose_button.configure(state='disabled' if busy else 'normal');self.run_button.configure(state='normal' if not busy and 2<=len(self.paths)<=trend.MAX_TARGETS else 'disabled')
        for box in (self.variant,self.ordinal):box.configure(state='disabled' if busy else 'readonly')
        i=self.selected();r=self.result['reports'][i] if i is not None else {}
        for key,b in self.nav.items():b.configure(state='normal' if not busy and r.get(key) else 'disabled')
    @staticmethod
    def fmt(x):return '—' if x is None else f'{x:.3f}'
    def pos_text(self,row):
        if row is None:return '—'
        p,t=row['first'];return f"{row['ordinal']} | P{p+1}:{t} | {row['status']}"
    def render(self):
        self.rows.delete(*self.rows.get_children());ref=self.result['reference']
        self.summary.configure(text=f"100 µs/tick | {self.sequence(self.result['sequence'])} | {self.t('Adım','Step')} {self.result['ordinal']} | ref {ref['min']}–{ref['max']} / {ref['mean']:.3f} | SHA256 {self.result['model_sha256']}")
        for i,r in enumerate(self.result['reports']):
            self.rows.insert('','end',iid=str(i),values=(f'{i+1}: {Path(self.path[i]).name}',r['coverage'],r['n'],f"{r['min']}–{r['max']}" if r['n'] else '—',self.fmt(r['mean']),self.fmt(r['slope']),self.fmt(r['window_change']),r['longest_long'],self.pos_text(r['first_deviation']),self.pos_text(r['first_selected'])))
        self.plot();self.refresh()
    def plot(self):
        c=self.graph;c.delete('all')
        if not self.result:return
        r=self.result;ref=r['reference'];reports=r['reports'];n=max([1]+[v['n'] for v in reports]);lo=min([ref['min']]+[v['min'] for v in reports if v['n']]);hi=max([ref['max']]+[v['max'] for v in reports if v['n']]);lo=max(0,lo-1);hi=max(lo+1,hi+1)
        w=max(100,c.winfo_width());h=max(100,c.winfo_height());left=55;right=max(left+1,w-20);top=30;bottom=max(top+1,h-45)
        x=lambda rank:left+(right-left)*(rank-1)/max(1,n-1)
        y=lambda ticks:bottom-(bottom-top)*(ticks-lo)/(hi-lo)
        c.create_rectangle(left,y(ref['max']),right,y(ref['min']),fill='#dbeafe',outline='');c.create_line(left,y(ref['mean']),right,y(ref['mean']),fill='#64748b',dash=(4,3));c.create_line(left,top,left,bottom,right,bottom,fill='#475569')
        for k in (lo,hi):c.create_text(left-5,y(k),text=str(k),anchor='e',fill='#334155')
        c.create_text(left,bottom+8,text='1',anchor='n');c.create_text(right,bottom+8,text=str(n),anchor='n')
        c.create_text((left+right)/2,bottom+24,text=self.t('Varyant çevrim sırası','Variant occurrence rank'))
        for i,report in enumerate(reports):
            color=COLORS[i];c.create_text(left+i*(right-left)/len(reports),12,text=f'{i+1}: N={report["n"]}',fill=color,anchor='w')
            for row in report['points']:
                a,b=x(row['occurrence']),y(row['ticks']);c.create_oval(a-2,b-2,a+2,b+2,fill=color,outline=color)
    def navigate(self,key):
        i=self.selected()
        if self.job or i is None:return
        report=self.result['reports'][i];row=report[key]
        if row is None:return
        path=self.path[i];self.clear_wave();self.launch(lambda stop:('wave',(i,trend.locate(SessionIndex(path),report,row,cancelled=stop))))
