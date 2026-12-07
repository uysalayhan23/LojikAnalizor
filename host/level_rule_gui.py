"""TR/EN observed level-rule diagnosis and waveform navigation."""
import gc
import queue
import threading
import tkinter as tk
from tkinter import ttk
from level_rule import scan, validate
from pulse_search import ScanCancelled, fingerprint


def open_level_rule(wb):
    if wb.worker or not wb.index:return
    win=tk.Toplevel(wb.window);win.transient(wb.window)
    LevelRulePanel(win,wb)
    win.grab_set();wb.window.wait_window(win);wb.window.grab_set()


class LevelRulePanel:
    def __init__(self,win,wb):
        self.win,self.wb,self.index=win,wb,wb.index
        self.t=wb.t;self.job=None;self.result=None;self.stop=threading.Event();self.queue=queue.Queue();self.timer=None
        win.title(self.t('Seviye koşulu','Level rule'));win.geometry('1050x620')
        ttk.Label(win,text=self.t('Seçilen seviyelerin tümü birlikte gözlenir. Süre nominaldir; koşulun gözlenmesi donanımsal güvenlik kanıtı değildir.','All selected levels must be observed together. Timing is nominal; a match is not proof of hardware safety.'),wraplength=990,padding=8).pack(fill='x')
        bar=ttk.Frame(win,padding=8);bar.pack(fill='x')
        self.names={self.t('Önemsiz','Ignore'):None,'0':0,'1':1};self.levels=[]
        for n in range(8):
            ttk.Label(bar,text=f'CH{n+1}').grid(row=0,column=n)
            var=tk.StringVar(win,'1' if n<2 else next(iter(self.names)));self.levels.append(var)
            ttk.Combobox(bar,textvariable=var,values=tuple(self.names),state='readonly',width=9).grid(row=1,column=n,padx=2)
        ttk.Label(bar,text=self.t('Asgari tick','Minimum ticks')).grid(row=2,column=0,columnspan=2,sticky='w',pady=5)
        self.minimum=tk.StringVar(win,'3');ttk.Entry(bar,textvariable=self.minimum,width=12).grid(row=2,column=2,columnspan=2,sticky='w')
        self.run=ttk.Button(bar,text=self.t('İncele','Analyze'),command=self.start);self.run.grid(row=2,column=4,columnspan=2)
        ttk.Button(bar,text=self.t('İptal','Cancel'),command=self.stop.set).grid(row=2,column=6,columnspan=2)
        self.info=ttk.Label(win,wraplength=990,padding=8);self.info.pack(fill='x')
        self.summary=ttk.Label(win,wraplength=990,padding=8);self.summary.pack(fill='x')
        body=ttk.Frame(win,padding=8);body.pack(fill='both',expand=True)
        cols=('status','first','proof','last','exit','ticks','duration','bounds')
        self.table=ttk.Treeview(body,columns=cols,show='headings',selectmode='browse')
        labels=(self.t('Durum','Status'),self.t('İlk','First'),self.t('Eşik','Threshold'),self.t('Son','Last'),self.t('Çıkış','Exit'),'Tick','µs',self.t('Sınır','Boundary'))
        for c,label in zip(cols,labels):self.table.heading(c,text=label);self.table.column(c,width=110,minwidth=55)
        scroll=ttk.Scrollbar(body,orient='vertical',command=self.table.yview);self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right',fill='y');self.table.pack(fill='both',expand=True)
        bottom=ttk.Frame(win,padding=8);bottom.pack(fill='x');self.buttons={}
        for key,tr,en in [('first','İlke git','Go to first'),('proof','Eşiğe git','Go to threshold'),('last','Sona git','Go to last'),('exit','Çıkışa git','Go to exit')]:
            b=ttk.Button(bottom,text=self.t(tr,en),command=lambda k=key:self.navigate(k),state='disabled');b.pack(side='left',padx=3);self.buttons[key]=b
        self.table.bind('<<TreeviewSelect>>',lambda e:self.select())
        win.protocol('WM_DELETE_WINDOW',self.close);self.timer=win.after(50,self.poll)

    def start(self):
        if self.job is not None:return
        try:levels=validate(tuple(self.names[v.get()] for v in self.levels),int(self.minimum.get()));minimum=int(self.minimum.get())
        except (ValueError,KeyError) as exc:self.info.configure(text=str(exc));return
        self.stop.clear();self.run.configure(state='disabled');self.info.configure(text=self.t('İnceleniyor…','Scanning…'));gc.collect()
        index,out,cancelled=self.index,self.queue,self.stop.is_set
        def worker():
            last=-1
            def progress(done,total,count):
                nonlocal last
                percent=100*done//max(1,total)
                if percent!=last:last=percent;out.put(('progress',(done,total,count)))
            try:out.put(('ok',scan(index,levels,minimum,cancelled=cancelled,progress=progress)))
            except ScanCancelled:out.put(('cancel',None))
            except (ValueError,OSError,TypeError,KeyError,IndexError) as exc:out.put(('error',str(exc)))
        self.job=threading.Thread(target=worker,daemon=True);self.job.start();self.select()

    def poll(self):
        self.timer=None
        while True:
            try:kind,value=self.queue.get_nowait()
            except queue.Empty:break
            if kind=='progress':self.info.configure(text=f'{value[0]}/{value[1]} | {value[2]}');continue
            self.job.join();self.job=None;self.run.configure(state='normal')
            if kind=='ok':self.result=value;self.render()
            else:self.info.configure(text=self.t('İptal edildi','Cancelled') if kind=='cancel' else value)
            self.select()
        self.timer=self.win.after(50,self.poll)

    def render(self):
        r=self.result;self.table.delete(*self.table.get_children())
        rule=' AND '.join(f'CH{i+1}={v}' for i,v in enumerate(r['levels']) if v is not None)
        warning=(' | LA02 blocks' if r['discontinuous'] else '')+(' | LOST' if r['observed_terminal']==5 else '')+(' | PREFIX' if r['prefix_error'] else '')
        self.info.configure(text=f'{rule} | ≥ {r["minimum_ticks"]} tick | SHA256 {r["source_sha256"][:16]}{warning}')
        c=r['counts'];fraction='—' if r['matching_fraction'] is None else f'{100*r["matching_fraction"]:.2f}%'
        self.summary.configure(text=self.t('Eşiğe ulaşan / Kısa / Belirsiz','Threshold reached / Short / Censored')+f': {c["qualified"]} / {c["short"]} / {c["censored"]} | '+self.t('Gözlenen / Eşleşen / En uzun (tick)','Observed / Matching / Longest (ticks)')+f': {r["observed_ticks"]} / {r["matching_ticks"]} / {r["longest_ticks"]} | {fraction} | {len(r["rows"])}/{sum(c.values())}')
        statuses={'qualified':self.t('Eşik aşıldı','Threshold met'),'short':self.t('Kısa','Short'),'censored':self.t('Belirsiz','Censored')}
        def loc(p):return '—' if p is None else f'{p[0]+1}:{p[1]}'
        for i,row in enumerate(r['rows']):
            bounds=('L' if row['left_censored'] else '')+('R' if row['right_censored'] else '')
            self.table.insert('','end',iid=str(i),values=(statuses[row['status']],*(loc(row[k]) for k in ('first','proof','last','exit')),row['ticks'],row['ticks']*r['period_us'],bounds or '—'))

    def selected(self):
        sel=self.table.selection()
        return self.result['rows'][int(sel[0])] if self.result is not None and sel else None

    def select(self):
        row=self.selected()
        for k,b in self.buttons.items():b.configure(state='normal' if self.job is None and row and row[k] is not None else 'disabled')

    def navigate(self,key):
        row=self.selected()
        if self.job is not None or not row or row[key] is None or self.wb.index is not self.index:return
        page,tick=row[key];old=self.wb.page_no
        try:
            if fingerprint(self.index,lambda:False)!=self.result['source_sha256']:raise ValueError('Recording changed')
            levels=self.result['levels'];state=next((s for a,b,s in self.index.page(page) if a<=tick<b),None)
            if state is None or all(v is None or (state>>i)&1==v for i,v in enumerate(levels))==(key=='exit'):raise ValueError('Observed location unavailable')
            self.wb.page_no=page;self.wb.load_page()
        except (ValueError,OSError,KeyError,TypeError,IndexError) as exc:self.wb.page_no=old;self.info.configure(text=str(exc));return
        self.wb.channel.set(next(i+1 for i,v in enumerate(levels) if v is not None));self.wb.cursors=[tick,tick];self.wb.draw();self.close()

    def close(self):
        self.stop.set()
        if self.timer is not None:self.win.after_cancel(self.timer);self.timer=None
        if self.job is not None and self.job.is_alive():self.win.withdraw();self.timer=self.win.after(50,self.close);return
        if self.job is not None:self.job.join();self.job=None
        self.win.destroy()
