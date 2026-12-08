"""Native delay contribution comparison, separate from the trend snapshot."""
import queue
import threading
import tkinter as tk
from tkinter import ttk
from pathlib import Path
from cycle_reference_gui import ReferenceApp
from session_index import SessionIndex
import cycle_step_burden as burden


class BurdenApp(ReferenceApp):
    def __init__(self,root,language,evidence,paths,trend_snapshot):
        self.root=root;self.tr=language=='TR';self.evidence=evidence;self.path=tuple(paths)
        self.snapshot=trend_snapshot;self.result=self.wave=self.job=self.timer=self.selected_id=None
        self.messages=queue.Queue();self.stop=threading.Event()
        root.title(self.t('Çevrim gecikme yükü','Cycle delay burden'));root.geometry('1180x820')
        bar=ttk.Frame(root,padding=6);bar.pack(fill='x')
        self.run_button=ttk.Button(bar,text=self.t('Gecikmeleri hesapla','Calculate delays'),command=self.analyze);self.run_button.pack(side='left')
        self.matrix_button=ttk.Button(bar,text=self.t('Karşılaştırmalı matris','Comparative matrix'),command=self.open_matrix);self.matrix_button.pack(side='left',padx=6)
        ttk.Button(bar,text=self.t('İptal','Cancel'),command=self.stop.set).pack(side='right')
        self.info=ttk.Label(root,wraplength=1120);self.info.pack(fill='x')
        ttk.Label(root,text=self.t('Yalnız doğrulanmış uzun adımlar: toplam max(0, süre − referans üst sınırı). Fiziksel kayıp veya neden değildir. Aynı varyant ve tamamlanan gözlenen çevrimler.','Confirmed-long steps only: sum max(0, duration − reference upper bound). Not physical loss or cause. Same variant and observed complete cycles.'),wraplength=1120).pack(fill='x')
        self.records=self.table(root,('record','coverage','matched','complete','total','rate','short','uncertain'),(self.t('Kayıt','Record'),self.t('Kapsam','Coverage'),self.t('Eşleşen','Matched'),self.t('Tamamlanan','Complete'),self.t('Fazla µs','Excess µs'),self.t('µs/çevrim','µs/cycle'),self.t('Eksik µs','Deficit µs'),self.t('Belirsiz adım','Uncertain steps')),4)
        self.records.bind('<<TreeviewSelect>>',lambda e:self.change_record())
        self.detail=ttk.Label(root,wraplength=1120);self.detail.pack(fill='x')
        self.rows=self.table(root,('ordinal','state','long','total','rate','share','peak','first','last'),(self.t('Adım','Step'),self.t('Durum','State'),self.t('Uzun N','Long N'),self.t('Fazla µs','Excess µs'),self.t('µs/çevrim','µs/cycle'),self.t('Pay %','Share %'),self.t('Tepe µs','Peak µs'),self.t('İlk','First'),self.t('Son','Last')),5)
        self.rows.bind('<<TreeviewSelect>>',lambda e:self.selection_changed())
        self.graph=tk.Canvas(root,bg='#fff',height=190);self.graph.pack(fill='both',expand=True);self.graph.bind('<Configure>',lambda e:self.plot())
        self.graph.bind('<Button-1>',self.graph_clicked);self.bar_items={}
        nav=ttk.Frame(root);nav.pack(fill='x');self.nav={}
        self.endpoint=ttk.Combobox(nav,state='readonly',width=14,values=(self.t('Başlangıç','First sample'),self.t('Son örnek','Last sample')));self.endpoint.current(0);self.endpoint.pack(side='left')
        for k,tr,en in [('first','İlk uzun adım','First long step'),('peak','En büyük sapma','Peak deviation'),('last','Son uzun adım','Last long step')]:
            b=ttk.Button(nav,text=self.t(tr,en),command=lambda key=k:self.navigate(key));b.pack(side='left',padx=4);self.nav[k]=b
        self.canvas=tk.Canvas(root,bg='#101827',height=185);self.canvas.pack(fill='both',expand=True);self.canvas.bind('<Configure>',lambda e:self.draw())
        self.refresh();root.protocol('WM_DELETE_WINDOW',self.close);self.timer=root.after(40,self.poll)

    def analyze(self):
        if self.job:return
        paths=self.path;e=self.evidence;s=self.snapshot
        self.result=None;self.clear_wave();self.records.delete(*self.records.get_children());self.rows.delete(*self.rows.get_children());self.detail.configure(text='');self.plot()
        self.launch(lambda stop:('result',(paths,dict(burden.compare([SessionIndex(p) for p in paths],e,s['sequence'],[r['source_sha256'] for r in s['reports']],stop),model=e['model']))))

    def open_matrix(self):
        if self.job or not self.result:return
        from cycle_step_matrix_gui import open_matrix
        open_matrix(self.root,'TR' if self.tr else 'EN',self.evidence,self.path,self.result)

    def record(self):
        sel=self.records.selection();return int(sel[0]) if self.result and sel else None

    def selected(self):
        i=self.record();s=self.rows.selection();return (i,int(s[0])) if i is not None and s else None

    def fmt(self,v):return '—' if v is None else f'{v:.2f}'

    def render(self):
        self.records.delete(*self.records.get_children());period=self.result['period_us']
        for i,r in enumerate(self.result['reports']):
            rate=r['per_cycle_ticks'];counts=r['counts']
            self.records.insert('','end',iid=str(i),values=(f'{i+1}: {Path(self.path[i]).name}',r['coverage'],r['matched'],r['complete'],r['excess_ticks']*period,self.fmt(None if rate is None else rate*period),r['deficit_ticks']*period,sum(counts.get(k,0) for k in ('gap','weak','insufficient'))))
        self.records.selection_set('0');self.change_record()

    def change_record(self):
        self.rows.delete(*self.rows.get_children());self.selected_id=None;self.clear_wave();i=self.record()
        if i is not None:
            r=self.result['reports'][i];p=self.result['period_us']
            self.detail.configure(text=f"{self.sequence(self.result['sequence'])} | {self.path[i]} | SHA256 {r['source_sha256']} | model {self.result['model_sha256']}")
            for s in burden.ranked(r):
                peak=s['peak'];rate=s['per_cycle_ticks'];share=s['share']
                self.rows.insert('','end',iid=str(s['ordinal']),values=(s['ordinal'],f"{s['state']:02X}",s['counts'].get('long',0),s['excess_ticks']*p,self.fmt(None if rate is None else rate*p),self.fmt(None if share is None else share*100),'—' if peak is None else peak['excess_ticks']*p,self.pos(None if s['first'] is None else s['first']['first']),self.pos(None if s['last'] is None else s['last']['last'])))
        self.plot();self.refresh()

    def selection_changed(self):
        sel=self.selected()
        if sel!=self.selected_id:self.selected_id=sel;self.clear_wave()
        self.refresh()

    def refresh(self):
        busy=bool(self.job);self.run_button.configure(state='disabled' if busy else 'normal');self.endpoint.configure(state='disabled' if busy else 'readonly')
        self.matrix_button.configure(state='normal' if not busy and self.result else 'disabled')
        sel=self.selected();s=self.result['reports'][sel[0]]['steps'][sel[1]-1] if sel else {}
        for key,b in self.nav.items():b.configure(state='normal' if not busy and s.get(key) else 'disabled')

    def plot(self):
        c=self.graph;c.delete('all');self.bar_items={};i=self.record()
        if i is None:return
        r=self.result['reports'][i];p=self.result['period_us'];rows=burden.ranked(r)[:8]
        w=max(200,c.winfo_width());h=max(100,c.winfo_height());maximum=max([1]+[s['excess_ticks'] for s in rows]);dy=max(7,(h-28)/max(1,len(rows)))
        c.create_text(8,8,anchor='nw',text=self.t('İlk 8 adım — fazla süre (µs)','Top 8 steps — excess duration (µs)'),fill='#334155')
        for j,s in enumerate(rows):
            y=25+j*dy;x=72+(w-165)*s['excess_ticks']/maximum
            c.create_text(8,y+dy/2,anchor='w',text=f"#{s['ordinal']:02d}",fill='#334155')
            item=c.create_rectangle(72,y+1,max(73,x),y+dy-1,fill='#d97706' if s['excess_ticks'] else '#cbd5e1',outline='')
            self.bar_items[item]=s['ordinal'];c.create_text(w-7,y+dy/2,anchor='e',text=str(s['excess_ticks']*p),fill='#334155')

    def graph_clicked(self,event):
        if self.job:return
        hits=[x for x in self.graph.find_overlapping(event.x,event.y,event.x,event.y) if x in self.bar_items]
        if hits:
            self.rows.selection_set(str(self.bar_items[hits[-1]]));self.selection_changed()

    def navigate(self,key):
        sel=self.selected()
        if self.job or sel is None:return
        i,ordinal=sel;p=self.path[i];snap=self.result;endpoint='last' if self.endpoint.current()==1 else 'first'
        self.clear_wave();self.launch(lambda stop:('wave',(sel,burden.locate(SessionIndex(p),snap,i,ordinal,key,endpoint,stop))))


def open_burden(parent,language,evidence,paths,snapshot):
    previous=parent.grab_current();child=tk.Toplevel(parent);child.transient(parent)
    try:
        app=BurdenApp(child,language,evidence,paths,snapshot);child.grab_set();app.analyze();parent.wait_window(child)
    finally:
        if child.winfo_exists():child.destroy()
        if previous is not None and previous.winfo_exists():previous.grab_set()
