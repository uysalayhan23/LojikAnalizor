"""LA05 industrial timing: same-source pattern, response and observed event timeline."""
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk
from industrial_timing import scan, location, STATUSES, EVENTS
from protocol_center_gui import ProtocolCenter
from pulse_search import ScanCancelled
from wave_bookmarks import live

LABELS = {'within':('Aralıkta','In window'),'early':('Erken','Early'),
          'missing':('Pencerede yok','Not in window'),'unknown':('UNKNOWN','UNKNOWN'),
          'overlap':('Çakışma','Overlap'),'entry':('Desen girişi','Pattern entry'),
          'trigger':('Nitelikli tetik','Qualified trigger'),'response':('Tepki kenarı','Response edge'),
          'unmatched':('Eşleşmeyen tepki','Unmatched response')}


def open_industrial(owner):
    if owner.worker or owner.closing or owner.index is None or owner.window.grab_current() not in (None,owner.window):return
    try:live(owner.index)
    except (ValueError,OSError) as exc:owner.status.configure(text=str(exc));return
    return IndustrialPanel(owner)


class IndustrialPanel(ProtocolCenter):
    """Reuse P2's source context, busy state, cancel/close and modal lifetime."""
    def __init__(self,owner):
        self.owner=owner;self.index=owner.index;t=owner.t;parent=owner.window;self.previous=parent.grab_current()
        self.snapshot=None;self.items={};self.job=None;self.stop=threading.Event();self.queue=queue.Queue();self.closing=False;self.timer=None
        self.window=w=tk.Toplevel(parent);w.title(t('LA05 — Endüstriyel zamanlama','LA05 — Industrial timing'));w.transient(parent)
        w.geometry(f'{min(760,w.winfo_screenwidth()-30)}x{min(550,w.winfo_screenheight()-40)}+10+10')
        w.protocol('WM_DELETE_WINDOW',self.close);w.bind('<Escape>',lambda e:self.close());w.bind('<Destroy>',self.destroyed,add='+')
        ttk.Label(w,text=t('Kayıt geneli • Yazılımsal tetik • Nominal 100 µs/tick • Nedensellik veya arıza hükmü değil',
            'Whole recording • Software trigger • Nominal 100 µs/tick • Not causal or fault proof'),wraplength=710).pack(fill='x',padx=8,pady=3)
        cfg=ttk.Frame(w);cfg.pack(fill='x',padx=8);self.controls=[]
        self.levels=[tk.StringVar(w,value='1' if i<2 else '–') for i in range(8)]
        for i,v in enumerate(self.levels):
            ttk.Label(cfg,text=f'CH{i+1}').grid(row=0,column=i,sticky='w')
            c=ttk.Combobox(cfg,textvariable=v,values=('–','0','1'),width=4,state='readonly');c.grid(row=1,column=i,padx=(0,6));self.controls.append((c,'readonly'))
        self.dwell=tk.StringVar(w,value='1');self.minimum=tk.StringVar(w,value='0');self.maximum=tk.StringVar(w,value='100')
        self.channel=tk.StringVar(w,value='3');self.polarity=tk.StringVar(w,value='↑')
        bar=ttk.Frame(w);bar.pack(fill='x',padx=8,pady=3)
        for label,var in ((t('Desen ≥ tick','Pattern ≥ tick'),self.dwell),(t('Min tick','Min tick'),self.minimum),(t('Max tick','Max tick'),self.maximum)):
            ttk.Label(bar,text=label).pack(side='left',padx=(0,2));e=ttk.Entry(bar,textvariable=var,width=6);e.pack(side='left',padx=(0,6));self.controls.append((e,'normal'))
        ttk.Label(bar,text=t('Tepki CH','Response CH')).pack(side='left');c=ttk.Combobox(bar,textvariable=self.channel,values=tuple(range(1,9)),width=2,state='readonly');c.pack(side='left');self.controls.append((c,'readonly'))
        c=ttk.Combobox(bar,textvariable=self.polarity,values=('↑','↓'),width=2,state='readonly');c.pack(side='left',padx=3);self.controls.append((c,'readonly'))
        self.cancel_button=ttk.Button(bar,text=t('İptal','Cancel'),command=self.stop.set,state='disabled');self.cancel_button.pack(side='right')
        self.run_button=ttk.Button(bar,text=t('Analiz et','Analyze'),command=self.start);self.run_button.pack(side='right',padx=3)
        self.summary=ttk.Label(w,text=t('–: serbest. Tepki kanalı desen dışında olmalı. Tetik = N. gözlenen eşleşme örneği.',
            '–: ignore. Response channel must be outside pattern. Trigger = Nth observed matching sample.'),wraplength=710,justify='left');self.summary.pack(fill='x',padx=8,pady=3)
        self.stats=ttk.Label(w,wraplength=710,justify='left');self.stats.pack(fill='x',padx=8,pady=2)
        filt=ttk.Frame(w);filt.pack(fill='x',padx=8)
        self.group=ttk.Combobox(filt,values=(t('Tepki sonuçları','Response results'),t('Olay zaman çizgisi','Event timeline')),width=21,state='readonly');self.group.current(0);self.group.pack(side='left')
        self.filter=ttk.Combobox(filt,width=22,state='readonly');self.filter.pack(side='left',padx=6)
        self.count=ttk.Label(filt);self.count.pack(side='left',fill='x',expand=True)
        frame=ttk.Frame(w);frame.pack(fill='both',expand=True,padx=8,pady=3)
        self.table=ttk.Treeview(frame,columns=('n','status','entry','trigger','response','delay'),show='headings',selectmode='browse',height=6)
        for key,label,width in (('n','#',38),('status',t('Durum / olay','Status / event'),135),('entry',t('Giriş','Entry'),112),('trigger',t('Tetik / olay','Trigger / event'),112),('response',t('Tepki','Response'),112),('delay',t('Gecikme µs','Delay µs'),100)):
            self.table.heading(key,text=label);self.table.column(key,width=width,minwidth=35)
        y=ttk.Scrollbar(frame,orient='vertical',command=self.table.yview);x=ttk.Scrollbar(frame,orient='horizontal',command=self.table.xview);self.table.configure(yscrollcommand=y.set,xscrollcommand=x.set)
        self.table.grid(row=0,column=0,sticky='nsew');y.grid(row=0,column=1,sticky='ns');x.grid(row=1,column=0,sticky='ew');frame.columnconfigure(0,weight=1);frame.rowconfigure(0,weight=1)
        self.table.bind('<<TreeviewSelect>>',lambda e:self.detail());self.group.bind('<<ComboboxSelected>>',lambda e:self.change_group());self.filter.bind('<<ComboboxSelected>>',lambda e:self.render())
        details=ttk.Frame(w);details.pack(fill='x',padx=8,pady=2);self.details=tk.Text(details,height=4,wrap='word',state='disabled',font='TkDefaultFont')
        sy=ttk.Scrollbar(details,orient='vertical',command=self.details.yview);self.details.configure(yscrollcommand=sy.set);sy.pack(side='right',fill='y');self.details.pack(fill='both',expand=True)
        footer=ttk.Frame(w);footer.pack(fill='x',padx=8,pady=3);self.jumps={}
        for endpoint,tr,en in (('entry','Girişi hazırla','Stage entry'),('trigger','Tetiği / olayı hazırla','Stage trigger / event'),('response','Tepkiyi hazırla','Stage response')):
            b=ttk.Button(footer,text=t(tr,en),command=lambda k=endpoint:self.navigate(k),state='disabled');b.pack(side='left',padx=(0,4));self.jumps[endpoint]=b
        self.report_button=ttk.Button(footer,text=t('Rapora ekle','Add to report'),command=self.add_report,state='disabled');self.report_button.pack(side='left',padx=4)
        ttk.Button(footer,text=t('Kapat','Close'),command=self.close).pack(side='right')
        self.change_group();w.grab_set();self.timer=w.after(40,self.poll)

    def label(self,key):return self.owner.t(*LABELS[key])

    def start(self):
        if self.job:return
        t=self.owner.t
        try:
            if not self.valid():raise ValueError(t('Kaynak değişti','Source changed'))
            levels=tuple(v.get() for v in self.levels);mask=sum(1<<i for i,v in enumerate(levels) if v!='–');value=sum(1<<i for i,v in enumerate(levels) if v=='1')
            args=(mask,value,int(self.dwell.get()),int(self.channel.get()),self.polarity.get()=='↑',int(self.minimum.get()),int(self.maximum.get()))
        except ValueError as exc:self.summary.configure(text=str(exc));return
        self.snapshot=None;self.stats.configure(text='');self.render();self.stop.clear();self.busy(True)
        self.summary.configure(text=t('Kayıt doğrulanıyor…','Verifying recording…'))
        index,stop,q=self.index,self.stop,self.queue
        def work():
            last=0.0
            def progress(d,n,c):
                nonlocal last
                now=time.monotonic()
                if d==n or now-last>=.1:q.put(('progress',(d,n,c)));last=now
            try:q.put(('ok',scan(index,*args,cancelled=stop.is_set,progress=progress)))
            except ScanCancelled:q.put(('cancel',None))
            except Exception as exc:q.put(('error',str(exc)))
        self.job=threading.Thread(target=work,daemon=True);self.job.start()

    def poll(self):
        t=self.owner.t
        while True:
            try:key,value=self.queue.get_nowait()
            except queue.Empty:break
            if key=='progress':self.summary.configure(text=f'P {value[0]}/{value[1]} | '+t('Tetik','Trigger')+f' {value[2]}');continue
            if self.job:self.job.join();self.job=None
            if self.closing:self.finish_close();return
            self.busy(False)
            if key=='ok' and not self.stop.is_set() and self.valid():
                self.snapshot=value;self.show_summary();self.render()
            else:self.summary.configure(text=t('İptal edildi','Cancelled') if key=='cancel' or self.stop.is_set() else str(value) if key=='error' else t('Kaynak değişti','Source changed'))
        if self.closing and not self.job:self.finish_close();return
        self.timer=self.window.after(40,self.poll)

    def show_summary(self):
        r=self.snapshot;s=r['stats'];t=self.owner.t
        coverage={'independent_blocks':t('LA02 ayrı bloklar','LA02 independent blocks'),'prefix':t('Geçerli ön ek','Valid prefix'),
                  'lost':t('Veri kaybı','Lost'),'stopped':t('Durdu','Stopped'),'incomplete':t('Eksik kayıt','Incomplete')}
        self.summary.configure(text=' | '.join(f'{self.label(k)} {v}' for k,v in r['counts'].items())+f' | {coverage[r["coverage"]]}\n'
            +t('Sınırda eşleşme / kısa / eksik desen / eşleşmeyen tepki: ','Boundary match / short / incomplete pattern / unmatched response: ')
            +f'{r["boundary_matches"]}/{r["short"]}/{r["unqualified"]}/{r["events"]["unmatched"]}')
        fmt=lambda k:'—' if s[k] is None else f'{s[k]*r["period_us"]:.1f}'
        self.stats.configure(text=t('Gözlenen gecikme (erken dahil) ','Observed delay (incl. early) ')+f'N={s["n"]} | min / '+t('ort','avg')+f' / max / σ = {fmt("min")} / {fmt("mean")} / {fmt("max")} / {fmt("stddev")} µs')

    def change_group(self):
        keys=STATUSES if self.group.current()==0 else EVENTS
        self.filter.configure(values=(self.owner.t('Tümü','All'),*(self.label(k) for k in keys)));self.filter.current(0);self.render()

    @staticmethod
    def pos(p):return '—' if p is None else f'P{p[0]+1}:{p[1]}'

    def render(self):
        self.table.delete(*self.table.get_children());self.items={};r=self.snapshot
        if r:
            outcome=self.group.current()==0;keys=STATUSES if outcome else EVENTS;field='status' if outcome else 'kind';items=r['rows' if outcome else 'timeline'];i=self.filter.current()
            for e in items:
                if i>0 and e[field]!=keys[i-1]:continue
                values=(e['ordinal'],self.label(e[field]),self.pos(e['entry']),self.pos(e['trigger']),self.pos(e['response']), '—' if e['delay'] is None else e['delay']*r['period_us']) if outcome else (e['ordinal'],self.label(e[field]),'—',self.pos(e['point']),'—','—')
                self.items[self.table.insert('','end',values=values)]=e
            total=sum(r['counts' if outcome else 'events'].values())
            self.count.configure(text=self.owner.t('Görünen / saklanan / toplam','Shown / retained / total')+f' {len(self.items)}/{len(items)}/{total}')
        else:self.count.configure(text='')
        self.detail()

    def detail(self):
        e=self.selected();r=self.snapshot;t=self.owner.t;ready=bool(e and r and not self.job);text=''
        self.report_button.configure(state='normal' if ready else 'disabled')
        for k,b in self.jumps.items():b.configure(state='normal' if ready and (e.get(k) is not None or k=='trigger' and 'point' in e) else 'disabled')
        if ready:
            text=self.label(e.get('status',e.get('kind')))+f' | mask {r["mask"]:02X}/{r["value"]:02X}, N={r["dwell"]}, CH{r["response"]} '+('↑' if r['rising'] else '↓')+f', [{r["minimum"]}, {r["maximum"]}] tick\n'
            text+=(' | '.join(f'{t(*LABELS[k]) if k in LABELS else k}: {self.pos(e[k])} / 0x{e[k][2]:02X}' for k in ('entry','trigger','response','point') if e.get(k) is not None))
            text+='\n'+t('UNKNOWN: pencere tamamen gözlenmedi. Konumu aç tam SHA doğrular; A/B değişir.','UNKNOWN: window not fully observed. Open location verifies full SHA; A/B changes.')+f'\n{r["path"]}\nSHA256 {r["sha256"]}'
        self.details.configure(state='normal');self.details.delete('1.0','end');self.details.insert('1.0',text);self.details.configure(state='disabled')

    def add_report(self):
        from service_report import industrial_item
        from service_report_gui import collect,result_text
        e=self.selected()
        if self.job or not e or not self.snapshot:return
        try:
            if not self.valid():raise ValueError('Source/context changed')
            self.count.configure(text=result_text(self.owner,collect(self.owner,industrial_item(self.index,self.snapshot,e))))
        except (ValueError,OSError,IndexError) as exc:self.count.configure(text=str(exc))

    def navigate(self,endpoint):
        e=self.selected();t=self.owner.t
        if self.job or not e or not self.snapshot:return
        try:
            if not self.valid():raise ValueError(t('Kaynak değişti; yeniden açın.','Source changed; reopen.'))
            jump=location(self.index,self.snapshot,e,'point' if 'point' in e and endpoint=='trigger' else endpoint)
            if not self.owner.stage_jump(jump):raise ValueError(t('Ana dalga meşgul','Main wave busy'))
        except (ValueError,OSError,IndexError) as exc:self.count.configure(text=str(exc));return
        self.finish_close()
