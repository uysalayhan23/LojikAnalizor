"""Native TR/EN ranked event inspection from a selected matrix cell."""
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog
from pathlib import Path
from cycle_reference_gui import ReferenceApp
from session_index import SessionIndex
from diagnostic_jump import receiver,ticket
from event_core import MAX_TICK, PERIOD_US
import cycle_step_events as events


class EventsApp(ReferenceApp):
    def __init__(self,root,language,evidence,path,snapshot,record,ordinal):
        self.root=root;self.tr=language=='TR';self.evidence=evidence;self.path=path;self.snapshot=snapshot
        self.record=record;self.ordinal=ordinal;self.result=self.wave=self.job=self.timer=self.selected_id=None
        self.messages=queue.Queue();self.stop=threading.Event();self.items={}
        root.title(self.t('Kritik süre sapmaları','Critical timing deviations'));root.geometry('1180x850')
        r=snapshot['reports'][record];ref=evidence['variants'][snapshot['sequence']][ordinal-1]
        ttk.Label(root,text=f"{record+1}: {Path(path).name} | {self.t('Adım','Step')} {ordinal} | {self.sequence(snapshot['sequence'])} | {self.t('Referans','Reference')} {ref['min']*PERIOD_US}–{ref['max']*PERIOD_US} µs | N={r['matched']} / {r['complete']}\nSHA256 {r['source_sha256']} | model {snapshot['model_sha256']}",wraplength=1120,padding=6).pack(fill='x')
        bar=ttk.Frame(root,padding=6);bar.pack(fill='x')
        ttk.Label(bar,text=self.t('Asgari sapma (tick)','Minimum deviation (tick)')).pack(side='left')
        self.threshold=tk.StringVar(root,'1');self.threshold_box=ttk.Spinbox(bar,from_=1,to=MAX_TICK,textvariable=self.threshold,width=10);self.threshold_box.pack(side='left',padx=4)
        self.limit=ttk.Combobox(bar,state='readonly',values=('10','25','50','100','250','500','1000'),width=6);self.limit.set('100');self.limit.pack(side='left')
        self.kind=ttk.Combobox(bar,state='readonly',values=(self.t('Her iki yön','Both directions'),self.t('Uzun','Long'),self.t('Kısa','Short')),width=17);self.kind.current(0);self.kind.pack(side='left',padx=4)
        self.run_button=ttk.Button(bar,text=self.t('Tüm çevrimleri tara','Scan all cycles'),command=self.analyze);self.run_button.pack(side='left',padx=4)
        ttk.Button(bar,text=self.t('İptal','Cancel'),command=self.stop.set).pack(side='right')
        ttk.Label(root,text=self.t('1 tick = nominal 100 µs. Yalnız yeterli referanslı uzun/kısa adımlar; eşik dahil. Sapma fiziksel arıza nedeni değildir.','1 tick = nominal 100 µs. Confirmed long/short steps only; inclusive threshold. Deviation is not a physical fault cause.'),wraplength=1120,padding=4).pack(fill='x')
        self.summary=ttk.Label(root,wraplength=1120,padding=4);self.summary.pack(fill='x')
        self.rows=self.table(root,('rank','occurrence','cycle','kind','duration','delta','first','last'),(self.t('Sıra','Rank'),self.t('Eşleşme','Occurrence'),self.t('Çevrim','Cycle'),self.t('Tür','Kind'),self.t('Süre µs','Duration µs'),self.t('Sapma µs','Deviation µs'),self.t('İlk','First'),self.t('Son','Last')),8)
        self.rows.bind('<<TreeviewSelect>>',lambda e:self.selection_changed());self.rows.bind('<Double-1>',lambda e:self.navigate())
        self.graph=tk.Canvas(root,bg='white',height=230);self.graph.pack(fill='both',expand=True);self.graph.bind('<Configure>',lambda e:self.plot());self.graph.bind('<Button-1>',self.click)
        nav=ttk.Frame(root,padding=6);nav.pack(fill='x');self.endpoint=ttk.Combobox(nav,state='readonly',values=(self.t('Başlangıç','First sample'),self.t('Son örnek','Last sample')),width=16);self.endpoint.current(0);self.endpoint.pack(side='left')
        self.go=ttk.Button(nav,text=self.t('Seçili olaya git','Go to selected event'),command=self.navigate);self.go.pack(side='left',padx=6)
        self.context_button=ttk.Button(nav,text=self.t('Olay çevrimini incele','Inspect event cycle'),command=self.open_context);self.context_button.pack(side='left',padx=4)
        self.export_button=ttk.Button(nav,text=self.t('Tam filtreli CSV','Full filtered CSV'),command=self.save);self.export_button.pack(side='left',padx=4)
        self.jump_receiver=receiver(root)
        self.jump_button=ttk.Button(nav,text=self.t('Ana ekrana aktar','Stage in Workbench'),command=self.stage_jump)
        if self.jump_receiver:self.jump_button.pack(side='left',padx=4)
        self.info=ttk.Label(root,wraplength=1120);self.info.pack(fill='x')
        self.canvas=tk.Canvas(root,bg='#101827',height=230);self.canvas.pack(fill='both',expand=True);self.canvas.bind('<Configure>',lambda e:self.draw())
        self.threshold.trace_add('write',lambda *a:self.invalidate());self.kind.bind('<<ComboboxSelected>>',lambda e:self.invalidate());self.limit.bind('<<ComboboxSelected>>',lambda e:self.invalidate())
        self.refresh();root.protocol('WM_DELETE_WINDOW',self.close);self.timer=root.after(40,self.poll)

    def invalidate(self):
        if self.job:return
        self.result=None;self.selected_id=None;self.clear_wave();self.rows.delete(*self.rows.get_children());self.summary.configure(text='');self.plot();self.refresh()

    def analyze(self):
        if self.job:return
        try:
            threshold=int(self.threshold.get());limit=int(self.limit.get());kind=events.KINDS[self.kind.current()]
            if not 1<=threshold<=MAX_TICK:raise ValueError()
        except (ValueError,IndexError):self.info.configure(text=self.t('Geçerli tam sayı eşik seçin.','Choose a valid integer threshold.'));return
        self.invalidate();p=self.path;e=self.evidence;s=self.snapshot;i=self.record;j=self.ordinal
        self.launch(lambda stop:('result',(p,dict(events.scan(SessionIndex(p),e,s,i,j,threshold,limit,kind,stop),model=e['model']))))

    def selected(self):
        sel=self.rows.selection();return int(sel[0]) if self.result and sel else None

    def selection_changed(self):
        s=self.selected()
        if s!=self.selected_id:self.selected_id=s;self.clear_wave();self.plot()
        self.refresh()

    def render(self):
        r=self.result;p=r['period_us'];self.rows.delete(*self.rows.get_children())
        self.summary.configure(text=self.t('Eşleşen çevrim / tamamlanan','Matched cycles / complete')+f" {r['matched']}/{r['complete']} | "+self.t('Eşiği geçen / gösterilen / dışarıda','Qualifying / retained / omitted')+f" {r['total']}/{len(r['rows'])}/{r['omitted']} | "+self.t('Uzun / kısa / belirsiz','Long / short / uncertain')+f" {r['counts']['long']}/{r['counts']['short']}/{r['uncertain']} | +{r['totals']['long']*p} / −{r['totals']['short']*p} µs")
        for i,row in enumerate(r['rows']):
            self.rows.insert('','end',iid=str(i),values=(i+1,row['occurrence'],row['cycle'],self.t('Uzun','Long') if row['status']=='long' else self.t('Kısa','Short'),row['ticks']*p,f"{row['delta_ticks']*p:+d}",self.pos(row['first']),self.pos(row['last'])))
        self.plot();self.refresh()

    def refresh(self):
        busy=bool(self.job);self.run_button.configure(state='disabled' if busy else 'normal');self.threshold_box.configure(state='disabled' if busy else 'normal')
        for w in (self.kind,self.limit,self.endpoint):w.configure(state='disabled' if busy else 'readonly')
        self.go.configure(state='normal' if not busy and self.selected() is not None else 'disabled')
        self.jump_button.configure(state='normal' if self.jump_receiver and not busy and self.selected() is not None else 'disabled')
        self.context_button.configure(state='normal' if not busy and self.selected() is not None else 'disabled')
        self.export_button.configure(state='normal' if not busy and self.result is not None else 'disabled')

    def open_context(self):
        rank=self.selected()
        if self.job or rank is None:return
        from cycle_step_event_context_gui import open_context
        open_context(self.root,'TR' if self.tr else 'EN',self.evidence,self.path,self.snapshot,self.result,rank)

    def save(self):
        if self.job or self.result is None:return
        dest=filedialog.asksaveasfilename(parent=self.root,defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if dest:
            from cycle_step_event_detail import export
            p=self.path;e=self.evidence;m=self.snapshot;r=self.result
            self.launch(lambda stop:('export',export(SessionIndex(p),e,m,r,dest,stop)))

    def poll(self):
        self.timer=None
        while True:
            try:k,v=self.messages.get_nowait()
            except queue.Empty:break
            self.job.join();self.job=None
            if k=='export':self.info.configure(text=self.t('Tam CSV kaydedildi; olay: ','Full CSV saved; events: ')+str(v))
            elif self.stop.is_set() or k=='cancel':self.info.configure(text=self.t('İptal edildi','Cancelled'))
            elif k=='error':self.info.configure(text=v)
            elif k=='result':self.path,self.result=v;self.render();self.info.configure(text=self.t('Teşhis hazır','Diagnosis ready'))
            elif k=='wave':
                request,wave=v
                if request==self.selected():self.wave=wave;self.draw();self.info.configure(text=self.t('Doğrulanan kayıt görüntüsü','Verified recording snapshot'))
                else:self.info.configure(text=self.t('Seçim değişti','Selection changed'))
            self.refresh()
        self.timer=self.root.after(40,self.poll)

    def plot(self):
        c=self.graph;c.delete('all');self.items={}
        if not self.result:return
        rows=self.result['rows'][:10];w=max(360,c.winfo_width());h=max(140,c.winfo_height());dy=(h-27)/max(1,len(rows));center=w/2;scale=(w/2-100)/max([1]+[r['magnitude_ticks'] for r in rows]);p=self.result['period_us']
        c.create_text(8,10,anchor='w',fill='#334155',text=self.t('En büyük 10 | kısa ← 0 → uzun (µs)','Top 10 | short ← 0 → long (µs)'));c.create_line(center,24,center,h,fill='#475569')
        for i,r in enumerate(rows):
            y=25+i*dy;end=center+r['delta_ticks']*scale;selected=self.selected()==i
            item=c.create_rectangle(min(center,end),y+1,max(center,end),y+dy-1,fill='#b45309' if r['status']=='long' else '#0369a1',outline='#172033' if selected else '',width=3 if selected else 1);self.items[item]=i
            c.create_text(8,y+dy/2,anchor='w',text=f"#{i+1} / {r['occurrence']}",fill='#334155');c.create_text(w-8,y+dy/2,anchor='e',text=f"{r['delta_ticks']*p:+d}",fill='#334155')

    def click(self,event):
        if self.job:return
        hits=[k for k in self.graph.find_overlapping(event.x,event.y,event.x,event.y) if k in self.items]
        if hits:
            row=str(self.items[hits[-1]]);self.rows.selection_set(row);self.rows.see(row);self.selection_changed()

    def stage_jump(self):
        selected=self.selected()
        if self.job or selected is None or not self.jump_receiver:return
        row=self.result['rows'][selected];occurrence=row['occurrence']
        endpoint='last' if self.endpoint.current()==1 else 'first'
        j=ticket(self.path,self.result,row,endpoint,occurrence)
        if self.jump_receiver(j):self.info.configure(text=self.t('Konum hazırlandı. Ana ekrana dönüp Konumu aç düğmesini kullanın.','Location staged. Return to Workbench and choose Open location.'))

    def navigate(self):
        rank=self.selected()
        if self.job or rank is None:return
        self.clear_wave();p=self.path;r=self.result;endpoint='last' if self.endpoint.current()==1 else 'first'
        self.launch(lambda stop:('wave',(rank,events.locate(SessionIndex(p),r,rank,endpoint,stop))))


def open_events(parent,language,evidence,path,snapshot,record,ordinal):
    previous=parent.grab_current();child=tk.Toplevel(parent);child.transient(parent)
    try:
        app=EventsApp(child,language,evidence,path,snapshot,record,ordinal);child.grab_set();app.analyze();parent.wait_window(child)
    finally:
        if child.winfo_exists():child.destroy()
        if previous is not None and previous.winfo_exists():previous.grab_set()
