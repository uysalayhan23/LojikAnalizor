"""TR/EN observed sequence editor and waveform navigation."""
import gc
import queue
import threading
import tkinter as tk
from tkinter import ttk
from pulse_search import ScanCancelled
from signal_order import scan, MAX_STEPS


def open_signal_order(wb):
    if wb.worker or not wb.index:return
    win=tk.Toplevel(wb.window);win.transient(wb.window)
    SignalOrderPanel(win,wb)
    win.grab_set();wb.window.wait_window(win);wb.window.grab_set()


class SignalOrderPanel:
    def __init__(self,win,wb):
        self.win,self.wb,self.index=win,wb,wb.index
        self.t=wb.t;self.job=None;self.result=None;self.stop=threading.Event();self.queue=queue.Queue()
        self.locations=[];self.timer=None
        win.title(self.t('Çok adımlı sinyal sırası','Multi-step signal order'));win.geometry('1080x720')
        ttk.Label(win,text=self.t('Gözlenen kenar sırası; her adım için önceki kenardan itibaren min/max tick (100 µs nominal). Aynı tick belirsizdir; fiziksel nedensellik değildir.','Observed edge order; min/max ticks from previous edge (100 µs nominal). Same tick is ambiguous; not physical causality.'),wraplength=1010,padding=8).pack(fill='x')
        body=ttk.Frame(win,padding=8);body.pack(fill='both',expand=True)
        editor=ttk.Frame(body);editor.pack(side='left',fill='y',padx=(0,10))
        right=ttk.Frame(body);right.pack(side='left',fill='both',expand=True)
        top=ttk.Frame(editor);top.pack(fill='x')
        ttk.Label(top,text=self.t('Adım sayısı','Step count')).pack(side='left')
        self.count=tk.StringVar(win,'3')
        cb=ttk.Combobox(top,textvariable=self.count,values=tuple(range(2,MAX_STEPS+1)),state='readonly',width=4);cb.pack(side='left');cb.bind('<<ComboboxSelected>>',lambda e:self.resize())
        self.edge_names={self.t('Yükselen','Rising'):True,self.t('Düşen','Falling'):False}
        self.vars=[];self.widgets=[]
        grid=ttk.Frame(editor);grid.pack(fill='x')
        for col,label in enumerate(('#','CH',self.t('Kenar','Edge'),'min','max')):ttk.Label(grid,text=label).grid(row=0,column=col)
        for n in range(MAX_STEPS):
            ch=tk.StringVar(win,str(1 if n==0 else 2+(n-1)%7));edge=tk.StringVar(win,next(iter(self.edge_names)))
            lo=tk.StringVar(win,'0' if n==0 else '1');hi=tk.StringVar(win,'0' if n==0 else '100')
            self.vars.append((ch,edge,lo,hi))
            widgets=(ttk.Label(grid,text=str(n+1)),ttk.Combobox(grid,textvariable=ch,values=tuple(range(1,9)),width=3,state='readonly'),ttk.Combobox(grid,textvariable=edge,values=tuple(self.edge_names),width=9,state='readonly'),ttk.Entry(grid,textvariable=lo,width=7,state='disabled' if n==0 else 'normal'),ttk.Entry(grid,textvariable=hi,width=8,state='disabled' if n==0 else 'normal'))
            for col,w in enumerate(widgets):w.grid(row=n+1,column=col,pady=1)
            self.widgets.append(widgets)
        self.resize()
        bar=ttk.Frame(editor);bar.pack(fill='x',pady=8)
        self.run=ttk.Button(bar,text=self.t('Doğrula','Verify'),command=self.start);self.run.pack(side='left')
        ttk.Button(bar,text=self.t('İptal','Cancel'),command=self.stop.set).pack(side='left')
        self.info=ttk.Label(right,wraplength=610);self.info.pack(fill='x')
        self.summary=ttk.Label(right,wraplength=610);self.summary.pack(fill='x',pady=4)
        self.table=self.make_table(right,('status','page','tick','steps'),(self.t('Durum','Status'),self.t('Sayfa','Page'),'Tick',self.t('Adımlar','Steps')),7)
        self.details=self.make_table(right,('step','edge','page','tick','delay'),(self.t('Adım','Step'),self.t('Kenar','Edge'),self.t('Sayfa','Page'),'Tick','Δ µs'),7)
        self.table.bind('<<TreeviewSelect>>',lambda e:self.select_result())
        self.details.bind('<<TreeviewSelect>>',lambda e:self.select_location())
        self.go=ttk.Button(right,text=self.t('Dalga biçimine git','Go to waveform'),command=self.navigate,state='disabled');self.go.pack(anchor='w',pady=5)
        win.protocol('WM_DELETE_WINDOW',self.close);self.timer=win.after(50,self.poll)

    def make_table(self,parent,cols,labels,height):
        frame=ttk.Frame(parent);frame.pack(fill='both',expand=True)
        table=ttk.Treeview(frame,columns=cols,show='headings',height=height,selectmode='browse')
        for col,label in zip(cols,labels):table.heading(col,text=label);table.column(col,width=95,minwidth=45)
        scroll=ttk.Scrollbar(frame,orient='vertical',command=table.yview);table.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right',fill='y');table.pack(fill='both',expand=True)
        return table

    def resize(self):
        for n,widgets in enumerate(self.widgets):
            for w in widgets:
                if n<int(self.count.get()):w.grid()
                else:w.grid_remove()

    def start(self):
        if self.job is not None:return
        try:steps=tuple((int(ch.get()),self.edge_names[e.get()],int(lo.get()),int(hi.get())) for ch,e,lo,hi in self.vars[:int(self.count.get())])
        except (ValueError,KeyError):self.info.configure(text=self.t('Geçersiz adım','Invalid step'));return
        self.stop.clear();self.run.configure(state='disabled');self.go.configure(state='disabled')
        self.info.configure(text=self.t('Kayıt inceleniyor…','Scanning recording…'));gc.collect()
        index,out,cancelled=self.index,self.queue,self.stop.is_set
        def worker():
            last=-1
            def progress(done,total,count):
                nonlocal last
                percent=100*done//max(1,total)
                if percent!=last:last=percent;out.put(('progress',(done,total,count)))
            try:out.put(('ok',scan(index,steps,cancelled=cancelled,progress=progress)))
            except ScanCancelled:out.put(('cancel',None))
            except Exception as exc:out.put(('error',str(exc)))
        self.job=threading.Thread(target=worker,daemon=True);self.job.start()

    def poll(self):
        while True:
            try:status,value=self.queue.get_nowait()
            except queue.Empty:break
            if status=='progress':self.info.configure(text=f'{value[0]}/{value[1]} | {value[2]}');continue
            self.job.join();self.job=None;self.run.configure(state='normal')
            if status=='ok':self.render(value)
            else:self.info.configure(text=(self.t('İptal edildi','Cancelled') if status=='cancel' else value)+(' | '+self.t('Önceki sonuç','Previous result') if self.result else ''))
            self.select_location()
        self.timer=self.win.after(50,self.poll)

    def render(self,r):
        self.result=r;self.table.delete(*self.table.get_children());self.details.delete(*self.details.get_children());self.locations=[]
        names=dict(passed=self.t('Uygun','Passed'),missing=self.t('Eksik adım','Missing step'),censored=self.t('Gözlem yetersiz','Censored'),wrong_order=self.t('Yanlış sıra','Wrong order'),too_early=self.t('Erken adım','Too early'),ambiguous=self.t('Belirsiz','Ambiguous'),overlap=self.t('Örtüşme','Overlap'))
        edge=lambda ch,rise:f'CH{ch}'+('↑' if rise else '↓')
        note=' → '.join(edge(ch,rise)+(f' [{lo}–{hi}]' if n else '') for n,(ch,rise,lo,hi) in enumerate(r['steps']))
        note+=f" | {r['version']} | SHA256 {r['source_sha256'][:12]}"
        if r['version']=='LA02':note+=' | BLOCK GAP'
        elif r['terminal'] is None:note+=' | INCOMPLETE'
        if r['observed_terminal']==5:note+=' | LOST'
        if r['prefix_error']:note+=' | PREFIX'
        self.info.configure(text=note)
        self.summary.configure(text=' | '.join(f'{names[k]}: {v}' for k,v in r['counts'].items())+f" | {self.t('Ayrıntı','Details')}: {len(r['rows'])}/{sum(r['counts'].values())}")
        for n,row in enumerate(r['rows']):
            page,tick,*_=row['observed'][0]
            self.table.insert('','end',iid=str(n),values=(names[row['status']],page+1,tick,f"{len(row['observed'])}/{len(r['steps'])}"))

    def select_result(self):
        self.details.delete(*self.details.get_children());self.locations=[]
        sel=self.table.selection()
        if self.result is not None and sel:
            row=self.result['rows'][int(sel[0])];prev=None
            for n,(page,tick,ch,rise) in enumerate(row['observed']):
                self.add_location(str(n+1),page,tick,ch,rise,'' if prev is None else (tick-prev)*self.result['period_us']);prev=tick
            if row['evidence'] is not None:
                page,tick,edges=row['evidence']
                for ch,rise in edges:self.add_location(self.t('İhlal','Evidence'),page,tick,ch,rise,'')
        self.select_location()

    def add_location(self,label,page,tick,ch,rise,delay):
        n=len(self.locations);self.locations.append((page,tick,ch))
        self.details.insert('','end',iid=str(n),values=(label,f'CH{ch}'+('↑' if rise else '↓'),page+1,tick,delay))

    def select_location(self):
        self.go.configure(state='normal' if self.job is None and self.details.selection() else 'disabled')

    def navigate(self):
        sel=self.details.selection()
        if self.job is not None or not sel or self.wb.index is not self.index:return
        page,tick,ch=self.locations[int(sel[0])];old=self.wb.page_no
        try:
            if not any(a<=tick<b for a,b,s in self.index.page(page)):raise ValueError('Observed location unavailable')
            self.wb.page_no=page;self.wb.load_page()
        except (ValueError,OSError,KeyError,TypeError,IndexError) as exc:
            self.wb.page_no=old;self.info.configure(text=str(exc));return
        self.wb.channel.set(ch);self.wb.cursors=[tick,tick];self.wb.draw();self.close()

    def close(self):
        self.stop.set()
        if self.timer is not None:self.win.after_cancel(self.timer);self.timer=None
        if self.job is not None and self.job.is_alive():self.win.withdraw();self.timer=self.win.after(50,self.close);return
        if self.job is not None:self.job.join();self.job=None
        self.win.destroy()
