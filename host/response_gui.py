"""TR/EN response timing workbench, on validated recorded intervals."""
import gc
import queue
import threading
import tkinter as tk
from tkinter import ttk
from response_core import scan
from pulse_search import ScanCancelled


class ResponsePanel:
    def __init__(self, win, wb):
        self.win,self.wb,self.index=win,wb,wb.index
        self.t=wb.t
        self.result=None;self.job=None;self.stop=threading.Event();self.queue=queue.Queue()
        win.title(self.t('Kanallar arası tepki süresi','Channel response timing'));win.geometry('1000x710')
        self.source=tk.StringVar(win,'1');self.target=tk.StringVar(win,'2')
        self.edge_names={self.t('Yükselen','Rising'):True,self.t('Düşen','Falling'):False}
        self.source_edge=tk.StringVar(win,next(iter(self.edge_names)));self.target_edge=tk.StringVar(win,next(iter(self.edge_names)))
        self.window=tk.StringVar(win,'100')
        bar=ttk.Frame(win,padding=8);bar.pack(fill='x')
        for n,(label,ch,edge) in enumerate(((self.t('Tetik','Trigger'),self.source,self.source_edge),(self.t('Yanıt','Response'),self.target,self.target_edge))):
            ttk.Label(bar,text=label).grid(row=n,column=0,sticky='w')
            ttk.Combobox(bar,textvariable=ch,values=tuple(range(1,9)),width=4,state='readonly').grid(row=n,column=1)
            ttk.Combobox(bar,textvariable=edge,values=tuple(self.edge_names),width=12,state='readonly').grid(row=n,column=2)
        ttk.Label(bar,text=self.t('Azami yanıt (tick × 100 µs)','Max response (tick × 100 µs)')).grid(row=0,column=3,padx=6)
        ttk.Entry(bar,textvariable=self.window,width=12).grid(row=0,column=4)
        self.run=ttk.Button(bar,text=self.t('Ölç','Measure'),command=self.start);self.run.grid(row=1,column=3)
        ttk.Button(bar,text=self.t('İptal','Cancel'),command=self.stop.set).grid(row=1,column=4)
        ttk.Label(win,text=self.t('İlk gözlenen yanıt eşlenir. Bekleyen tetik varken yeni tetik: örtüşme; son örtüşme süresi dolana dek eşleme yok. Aynı tick fiziksel eşzamanlılık değildir.','First observed response is paired. New trigger while pending: overlap; no pairing until latest overlap deadline expires. Same tick is not physical simultaneity.'),wraplength=960).pack(fill='x',padx=8)
        self.info=ttk.Label(win,wraplength=960,padding=8);self.info.pack(fill='x')
        self.stats=ttk.Label(win,wraplength=960,padding=8);self.stats.pack(fill='x')
        self.chart=tk.Canvas(win,height=145,bg='#101827',highlightthickness=0);self.chart.pack(fill='x',padx=8)
        self.chart.bind('<Configure>',lambda e:self.draw_histogram())
        frame=ttk.Frame(win);frame.pack(fill='both',expand=True,padx=8)
        cols=('status','page','tick','target_page','target_tick','delay')
        self.table=ttk.Treeview(frame,columns=cols,show='headings',selectmode='browse')
        for col,label in zip(cols,(self.t('Durum','Status'),self.t('Tetik sayfası','Trigger page'),self.t('Tetik tick','Trigger tick'),self.t('Yanıt sayfası','Response page'),self.t('Yanıt tick','Response tick'),self.t('Nominal µs','Nominal µs'))):
            self.table.heading(col,text=label);self.table.column(col,width=140)
        scroll=ttk.Scrollbar(frame,orient='vertical',command=self.table.yview);self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right',fill='y');self.table.pack(fill='both',expand=True)
        actions=ttk.Frame(win,padding=8);actions.pack(fill='x')
        self.go=ttk.Button(actions,text=self.t('Tetiğe git','Go to trigger'),command=lambda:self.navigate(False),state='disabled');self.go.pack(side='left')
        self.end=ttk.Button(actions,text=self.t('Yanıta git','Go to response'),command=lambda:self.navigate(True),state='disabled');self.end.pack(side='left')
        self.table.bind('<<TreeviewSelect>>',lambda e:self.selection())
        win.protocol('WM_DELETE_WINDOW',self.close);self.timer=win.after(100,self.poll)

    def start(self):
        if self.job is not None:return
        try:args=(self.index,int(self.source.get())-1,int(self.target.get())-1,self.edge_names[self.source_edge.get()],self.edge_names[self.target_edge.get()],int(self.window.get()))
        except (ValueError,KeyError) as exc:self.info.configure(text=str(exc));return
        self.stop.clear();self.run.configure(state='disabled');self.go.configure(state='disabled');self.end.configure(state='disabled')
        self.info.configure(text=self.t('Kayıt inceleniyor…','Scanning recording…'));gc.collect()
        out,cancelled=self.queue,self.stop.is_set
        def worker():
            last=-1
            def progress(done,total,count):
                nonlocal last
                percent=100*done//max(1,total)
                if last!=percent:last=percent;out.put(('progress',(done,total,count)))
            try:out.put(('ok',scan(*args,cancelled=cancelled,progress=progress)))
            except ScanCancelled:out.put(('cancel',None))
            except Exception as exc:out.put(('error',str(exc)))
        self.job=threading.Thread(target=worker,daemon=True);self.job.start()

    def poll(self):
        while True:
            try:status,value=self.queue.get_nowait()
            except queue.Empty:break
            if status=='progress':
                self.info.configure(text=f'{value[0]}/{value[1]} | {value[2]} | '+self.t('Doğrulama bekleniyor','Awaiting verification'));continue
            self.job.join();self.job=None;self.run.configure(state='normal')
            if status=='ok':self.render(value)
            else:self.info.configure(text=(self.t('İptal edildi','Cancelled') if status=='cancel' else value)+(' | '+self.t('Önceki sonuç','Previous result') if self.result else ''))
            self.selection()
        self.timer=self.win.after(100,self.poll)

    def render(self,r):
        self.result=r;self.table.delete(*self.table.get_children())
        names=dict(paired=self.t('Eşleşen','Paired'),missing=self.t('Yanıt gözlenmedi','No response observed'),censored=self.t('Gözlem yetersiz','Censored'),overlap=self.t('Örtüşme','Overlap'))
        arrow=lambda v:'↑' if v else '↓'
        note=f"CH{r['trigger']+1}{arrow(r['trigger_rise'])} → CH{r['response']+1}{arrow(r['response_rise'])} | ≤{r['window']*r['period_us']} µs | SHA256 {r['source_sha256'][:12]}"
        if r['version']=='LA02':note+=' | BLOCK GAP'
        elif r['terminal'] is None:note+=' | INCOMPLETE'
        if r['observed_terminal']==5:note+=' | LOST'
        if r['prefix_error']:note+=' | PREFIX'
        self.info.configure(text=note)
        fmt=lambda x:'—' if x is None else f'{x*r["period_us"]:.2f}'
        self.stats.configure(text=' | '.join(f'{names[k]}: {v}' for k,v in r['counts'].items())+f" | {self.t('Aynı tick','Same tick')}: {r['simultaneous']} | {self.t('Eşlenmemiş yanıt','Unassigned responses')}: {r['unmatched']} | min/max/mean µs: {fmt(r['min_ticks'])}/{fmt(r['max_ticks'])}/{fmt(r['mean_ticks'])} | {self.t('Ayrıntı','Details')}: {len(r['rows'])}/{sum(r['counts'].values())}")
        for n,row in enumerate(r['rows']):
            self.table.insert('','end',iid=str(n),values=(names[row['status']],row['page']+1,row['tick'],'' if row['response_page'] is None else row['response_page']+1,'' if row['response_tick'] is None else row['response_tick'],'' if row['delay_ticks'] is None else row['delay_ticks']*r['period_us']))
        self.draw_histogram()

    def draw_histogram(self):
        c=self.chart;c.delete('all')
        if self.result is None:return
        r=self.result;w=max(1,c.winfo_width());h=max(1,c.winfo_height());scale=max(1,*r['histogram'])
        for n,(count,(lo,hi)) in enumerate(zip(r['histogram'],r['bin_ranges'])):
            x=(n+.5)*w/10;y=h-28-count*max(1,h-55)/scale
            c.create_rectangle(x-w/25,y,x+w/25,h-28,fill='#60a5fa',outline='')
            c.create_text(x,y-8,text=str(count),fill='white')
            c.create_text(x,h-15,text=f'{lo}–{hi}' if lo<=hi else '—',fill='white',font=('TkDefaultFont',8))
        c.create_text(w/2,10,text=self.t('Gecikme dağılımı (tick)','Delay distribution (ticks)'),fill='white')

    def selection(self):
        sel=self.table.selection();row=self.result['rows'][int(sel[0])] if self.result and sel else None
        self.go.configure(state='normal' if row and self.job is None else 'disabled')
        self.end.configure(state='normal' if row and row['response_tick'] is not None and self.job is None else 'disabled')

    def navigate(self,response):
        sel=self.table.selection()
        if self.job is not None or not sel or self.result is None or self.wb.index is not self.index:return
        row=self.result['rows'][int(sel[0])];page,tick=(row['response_page'],row['response_tick']) if response else (row['page'],row['tick'])
        if page is None:return
        old=self.wb.page_no
        try:self.wb.page_no=page;self.wb.load_page()
        except (ValueError,OSError,KeyError,TypeError,IndexError) as exc:self.wb.page_no=old;self.info.configure(text=str(exc));return
        self.wb.channel.set(self.result['trigger']+1);self.wb.target.set(self.result['response']+1)
        self.wb.cursors=[tick,tick];self.wb.draw();self.close()

    def close(self):
        self.stop.set()
        if self.timer is not None:self.win.after_cancel(self.timer);self.timer=None
        if self.job is not None and self.job.is_alive():self.win.withdraw();self.timer=self.win.after(50,self.close);return
        if self.job is not None:self.job.join();self.job=None
        self.win.destroy()
