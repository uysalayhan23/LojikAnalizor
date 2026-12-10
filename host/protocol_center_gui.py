"""LA05 shared protocol diagnosis panel. Tk stays on the UI thread."""
import json
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk
from protocol_center import KINDS,scan_all,entries,select,location
from pulse_search import ScanCancelled
from wave_bookmarks import live
from event_core import STOP,LOST,TIMEOUT,LIMIT

WARNINGS={
    'UART framing error':'UART çerçeve hatası',
    'truncated UART frame':'Kesilmiş UART çerçevesi',
    'unobserved SPI select start':'SPI seçim başlangıcı gözlenmedi',
    'truncated SPI select':'Kesilmiş SPI seçimi',
    'SPI ambiguous/fast/incomplete transaction':'SPI belirsiz/hızlı/eksik işlem',
    'unobserved I2C start or non-idle bus':'I2C başlangıcı gözlenmedi veya hat boşta değil',
    'I2C ambiguous/fast/incomplete or unsupported 10-bit address':'I2C belirsiz/hızlı/eksik veya desteklenmeyen 10 bit adres',
    'truncated I2C transaction':'Kesilmiş I2C işlemi',
    'Transaction exceeds observed segment limit':'İşlem gözlenen segment sınırını aşıyor',
}


def open_center(owner):
    if owner.worker or owner.closing or owner.index is None or owner.window.grab_current() not in (None,owner.window):return
    try:live(owner.index)
    except (ValueError,OSError) as exc:owner.status.configure(text=str(exc));return
    return ProtocolCenter(owner)


class ProtocolCenter:
    def __init__(self,owner):
        self.owner=owner;self.index=owner.index;t=owner.t;parent=owner.window;self.previous=parent.grab_current()
        self.snapshot=None;self.records=[];self.items={};self.job=None;self.stop=threading.Event();self.queue=queue.Queue();self.closing=False;self.timer=None
        self.window=w=tk.Toplevel(parent);w.title(t('LA05 — Protokol teşhis merkezi','LA05 — Protocol diagnosis center'));w.transient(parent)
        w.geometry(f'{min(760,w.winfo_screenwidth()-30)}x{min(550,w.winfo_screenheight()-40)}+10+10')
        w.protocol('WM_DELETE_WINDOW',self.close);w.bind('<Escape>',lambda e:self.close());w.bind('<Destroy>',self.destroyed,add='+')
        ttk.Label(w,text=t('Kayıt geneli • UART 8N1 ≤600 baud, SPI/I2C ≤200 Hz • Nominal, fiziksel hüküm değil','Whole recording • UART 8N1 ≤600 baud, SPI/I2C ≤200 Hz • Nominal, not a physical verdict'),wraplength=710).pack(fill='x',padx=8,pady=3)
        cfg=ttk.Frame(w);cfg.pack(fill='x',padx=8);self.controls=[];self.enabled={};self.channels={}
        self.mode=tk.StringVar(w,value='0');self.order=tk.StringVar(w,value='MSB');self.duplex=tk.BooleanVar(w,value=False);self.baud=tk.StringVar(w,value='300')
        for row,(kind,labels,defaults) in enumerate((('SPI',('CLK','MOSI','CS','MISO'),(1,2,3,4)),('I2C',('SCL','SDA'),(5,6)),('UART',('RX',),(7,)))):
            self.enabled[kind]=tk.BooleanVar(w,value=kind=='UART');b=ttk.Checkbutton(cfg,text=kind,variable=self.enabled[kind]);b.grid(row=row,column=0,sticky='w');self.controls.append((b,'normal'))
            self.channels[kind]=[]
            for col,(label,default) in enumerate(zip(labels,defaults)):
                v=tk.StringVar(w,value=str(default));self.channels[kind].append(v);ttk.Label(cfg,text=label).grid(row=row,column=1+2*col,sticky='e')
                c=ttk.Combobox(cfg,textvariable=v,values=tuple(range(1,9)),width=2,state='readonly');c.grid(row=row,column=2+2*col,sticky='w');self.controls.append((c,'readonly'))
        ttk.Label(cfg,text=t('Mod','Mode')).grid(row=0,column=9);c=ttk.Combobox(cfg,textvariable=self.mode,values=(0,1,2,3),width=2,state='readonly');c.grid(row=0,column=10);self.controls.append((c,'readonly'))
        c=ttk.Combobox(cfg,textvariable=self.order,values=('MSB','LSB'),width=4,state='readonly');c.grid(row=0,column=11);self.controls.append((c,'readonly'))
        b=ttk.Checkbutton(cfg,text=t('Çift yön','Duplex'),variable=self.duplex);b.grid(row=1,column=5,columnspan=3,sticky='w');self.controls.append((b,'normal'))
        ttk.Label(cfg,text='Baud').grid(row=2,column=3);e=ttk.Entry(cfg,textvariable=self.baud,width=6);e.grid(row=2,column=4);self.controls.append((e,'normal'))
        self.run_button=ttk.Button(cfg,text=t('Çözümle','Scan'),command=self.start);self.run_button.grid(row=2,column=7,columnspan=3,sticky='ew')
        self.cancel_button=ttk.Button(cfg,text=t('İptal','Cancel'),command=self.stop.set,state='disabled');self.cancel_button.grid(row=2,column=10,columnspan=2,sticky='ew')
        self.summary=ttk.Label(w,text=t('Protokolleri seçin; kanal eşlemesini doğrulayın.','Select protocols and verify channel mapping.'),wraplength=710,justify='left');self.summary.pack(fill='x',padx=8,pady=3)
        filters=ttk.Frame(w);filters.pack(fill='x',padx=8)
        self.protocol=ttk.Combobox(filters,values=(t('Tümü','All'),*KINDS),width=6,state='readonly');self.protocol.current(0);self.protocol.pack(side='left')
        self.group=ttk.Combobox(filters,values=(t('Tümü','All'),t('Veri','Data'),t('Uyarı','Warnings'),'NACK'),width=9,state='readonly');self.group.current(0);self.group.pack(side='left',padx=3)
        self.byte=tk.StringVar(w);self.address=tk.StringVar(w);self.warning=tk.StringVar(w)
        for label,var,width in ((t('Bayt HEX','Byte HEX'),self.byte,4),(t('Adres HEX','Address HEX'),self.address,4),(t('Uyarı metni','Warning text'),self.warning,12)):
            ttk.Label(filters,text=label).pack(side='left',padx=(4,1));ttk.Entry(filters,textvariable=var,width=width).pack(side='left')
        self.filter_button=ttk.Button(filters,text=t('Filtrele','Filter'),command=self.render);self.filter_button.pack(side='right')
        self.count=ttk.Label(w,wraplength=710);self.count.pack(fill='x',padx=8,pady=2)
        frame=ttk.Frame(w);frame.pack(fill='both',expand=True,padx=8)
        self.table=ttk.Treeview(frame,columns=('protocol','kind','page','tick','data'),show='headings',selectmode='browse',height=7)
        for key,label,width in (('protocol',t('Protokol','Protocol'),64),('kind',t('Tür','Type'),90),('page','P',40),('tick','Tick',90),('data',t('Veri / uyarı','Data / warning'),420)):
            self.table.heading(key,text=label);self.table.column(key,width=width,minwidth=35)
        y=ttk.Scrollbar(frame,orient='vertical',command=self.table.yview);x=ttk.Scrollbar(frame,orient='horizontal',command=self.table.xview);self.table.configure(yscrollcommand=y.set,xscrollcommand=x.set)
        self.table.grid(row=0,column=0,sticky='nsew');y.grid(row=0,column=1,sticky='ns');x.grid(row=1,column=0,sticky='ew');frame.columnconfigure(0,weight=1);frame.rowconfigure(0,weight=1)
        self.table.bind('<<TreeviewSelect>>',lambda e:self.detail());self.protocol.bind('<<ComboboxSelected>>',lambda e:self.render());self.group.bind('<<ComboboxSelected>>',lambda e:self.render())
        detail=ttk.Frame(w);detail.pack(fill='x',padx=8,pady=3);self.details=tk.Text(detail,height=4,wrap='word',state='disabled',font='TkDefaultFont');sy=ttk.Scrollbar(detail,orient='vertical',command=self.details.yview);self.details.configure(yscrollcommand=sy.set);sy.pack(side='right',fill='y');self.details.pack(fill='both',expand=True)
        footer=ttk.Frame(w);footer.pack(fill='x',padx=8,pady=3)
        self.start_jump=ttk.Button(footer,text=t('Başlangıç / uyarıyı hazırla','Stage start / warning'),command=self.navigate,state='disabled');self.start_jump.pack(side='left')
        self.end_jump=ttk.Button(footer,text=t('Bitiş / stop örneği','Stage end / stop sample'),command=lambda:self.navigate(True),state='disabled');self.end_jump.pack(side='left',padx=4)
        self.report_button=ttk.Button(footer,text=t('Rapora ekle','Add to report'),command=self.add_report,state='disabled');self.report_button.pack(side='left',padx=4)
        ttk.Button(footer,text=t('Kapat','Close'),command=self.close).pack(side='right')
        w.grab_set();self.timer=w.after(40,self.poll)

    def valid(self):
        if self.owner.closing or self.owner.worker or self.owner.index is not self.index:return False
        try:live(self.index)
        except (ValueError,OSError):return False
        return True

    def configs(self):
        result=[]
        for kind in KINDS:
            if not self.enabled[kind].get():continue
            chs=tuple(int(v.get())-1 for v in self.channels[kind]);mode=0;lsb=False;baud=300
            if kind=='SPI':chs=chs if self.duplex.get() else chs[:3];mode=int(self.mode.get());lsb=self.order.get()=='LSB'
            if kind=='UART':baud=int(self.baud.get())
            result.append((kind,chs,mode,lsb,baud))
        return tuple(result)

    def start(self):
        if self.job:return
        try:
            if not self.valid():raise ValueError(self.owner.t('Kaynak değişti','Source changed'))
            configs=self.configs()
            if not configs:raise ValueError(self.owner.t('Protokol seçin','Select a protocol'))
        except ValueError as exc:self.summary.configure(text=str(exc));return
        self.snapshot=None;self.records=[];self.render();self.stop.clear();self.busy(True)
        self.summary.configure(text=self.owner.t('Kayıt doğrulanıyor ve çözülüyor…','Verifying and decoding recording…'))
        index,stop,q=self.index,self.stop,self.queue
        def work():
            last=0.0
            def progress(k,d,n,c):
                nonlocal last
                now=time.monotonic()
                if d==n or now-last>=.1:q.put(('progress',(k,d,n,c)));last=now
            try:q.put(('ok',scan_all(index,configs,stop.is_set,progress)))
            except ScanCancelled:q.put(('cancel',None))
            except Exception as exc:q.put(('error',str(exc)))
        self.job=threading.Thread(target=work,daemon=True);self.job.start()

    def busy(self,active):
        self.run_button.configure(state='disabled' if active else 'normal');self.cancel_button.configure(state='normal' if active else 'disabled')
        for control,state in self.controls:control.configure(state='disabled' if active else state)
        self.detail()

    def poll(self):
        t=self.owner.t
        while True:
            try:key,value=self.queue.get_nowait()
            except queue.Empty:break
            if key=='progress':
                k,d,n,c=value;self.summary.configure(text=f'{k} | {d}/{n} | '+t('Veri','Data')+f' {c}');continue
            if self.job:self.job.join();self.job=None
            if self.closing:self.finish_close();return
            self.busy(False)
            if key=='ok' and not self.stop.is_set() and self.valid():
                self.snapshot=value;self.records=entries(value);parts=[]
                for k,r in value['results'].items():parts.append(f'{k}: '+t('veri','data')+f' {r["matches"]}, '+t('uyarı','warnings')+f' {r["issue_count"]}')
                first=next(iter(value['results'].values()));flags=(' | '+t('Kesintili LA02','Independent LA02 blocks') if first['discontinuous'] else '')+(' | '+t('Geçersiz son ek','Invalid suffix') if first['prefix_error'] else '')
                terminal={STOP:t('DURDU','STOP'),LOST:t('VERİ KAYBI','LOST'),TIMEOUT:t('ZAMAN AŞIMI','TIMEOUT'),LIMIT:t('SINIR','LIMIT')}.get(first['terminal'],'UNKNOWN')
                self.summary.configure(text=t('Son çözümleme: ','Last scan: ')+' • '.join(parts)+f' | {first["version"]} | '+terminal+flags)
                self.render()
            else:self.summary.configure(text=t('İptal edildi','Cancelled') if key=='cancel' or self.stop.is_set() else str(value) if key=='error' else t('Kaynak değişti','Source changed'))
        if self.closing and not self.job:self.finish_close();return
        self.timer=self.window.after(40,self.poll)

    def row_text(self,e):
        r=e['raw'];t=self.owner.t;hexes=lambda values:' '.join(f'{v:02X}' for v in values)
        if e['group']=='warning':return t(WARNINGS.get(r,r),r)
        if e['protocol']=='UART':return f'{r["byte"]:02X} | '+(chr(r['byte']) if 32<=r['byte']<=126 else '·')
        if e['protocol']=='SPI':return 'MOSI '+hexes(r['mosi'])+(' | MISO '+hexes(r['miso']) if r['miso'] is not None else '')
        return f'0x{r["address"]:02X} '+('R' if r['read'] else 'W')+' '+('ACK' if r['address_ack'] else 'NACK')+' | '+' '.join(f'{v:02X} '+('ACK' if ack else 'NACK') for v,ack in r['data'])+' | '+r['end']

    def render(self):
        t=self.owner.t;self.table.delete(*self.table.get_children());self.items={}
        try:
            parse=lambda v:int(v,16) if v.strip() else None
            rows=select(self.records,('all',*KINDS)[self.protocol.current()],('all','data','warning','nack')[self.group.current()],parse(self.byte.get()),parse(self.address.get()))
            query=self.warning.get().strip().casefold()
            if query:rows=[e for e in rows if e['group']=='warning' and (query in e['raw'].casefold() or query in WARNINGS.get(e['raw'],'').casefold())]
        except ValueError as exc:self.count.configure(text=str(exc));self.detail();return
        for e in rows:
            label=t('Uyarı','Warning') if e['group']=='warning' else 'NACK' if e['nack'] else t('Veri','Data')
            i=self.table.insert('','end',values=(e['protocol'],label,e['page']+1,e['tick'],self.row_text(e)));self.items[i]=e
        self.count.configure(text=t('Görünen / saklanan','Shown / retained')+f' {len(rows)}/{len(self.records)} | '+t('Her tür/protokol en çok 1000; NACK tek başına arıza değildir.','At most 1000 per group/protocol; NACK alone is not a fault.'))
        self.detail()

    def selected(self):
        s=self.table.selection();return self.items.get(s[0]) if s else None

    def detail(self):
        e=self.selected();t=self.owner.t;ready=bool(e and self.snapshot and not self.job)
        self.report_button.configure(state='normal' if ready else 'disabled')
        self.start_jump.configure(state='normal' if ready else 'disabled');self.end_jump.configure(state='normal' if ready and e['end'] else 'disabled')
        text=''
        if ready:
            config=next(c for c in self.snapshot['configs'] if c[0]==e['protocol'])
            text=f'{e["protocol"]} CH'+','.join(str(c+1) for c in config[1])
            if e['protocol']=='SPI':text+=f' | mode {config[2]} | '+('LSB' if config[3] else 'MSB')
            if e['protocol']=='UART':text+=f' | {config[4]} baud 8N1'
            text+=f' | P{e["page"]+1} tick {e["tick"]}\n'+self.row_text(e)
            if e['end']:text+='\n'+(t('Stop örneği','Stop sample') if e['protocol']=='UART' else t('Gözlenen bitiş','Observed end'))+f': P{e["end"][0]+1} tick {e["end"][1]}'
            if e['nack']:text+='\n'+t('NACK gözlenen protokol yanıtıdır; son okuma NACK normal olabilir.','NACK is an observed protocol response; a final read NACK can be normal.')
            text+='\n'+t('Ana dalgada Konumu aç ile doğrulanır; A/B değişir.','Open location in main wave verifies source; A/B changes.')
            text+='\n'+json.dumps(e['raw'],ensure_ascii=False)+f'\n{self.snapshot["path"]}\nSHA256 {self.snapshot["sha256"]}'
        self.details.configure(state='normal');self.details.delete('1.0','end');self.details.insert('1.0',text);self.details.configure(state='disabled')

    def add_report(self):
        from service_report import protocol_item
        from service_report_gui import collect,result_text
        e=self.selected()
        if self.job or not e or not self.snapshot:return
        try:
            if not self.valid():raise ValueError('Source/context changed')
            self.count.configure(text=result_text(self.owner,collect(self.owner,protocol_item(self.index,self.snapshot,e))))
        except (ValueError,OSError,IndexError) as exc:self.count.configure(text=str(exc))

    def navigate(self,end=False):
        e=self.selected();t=self.owner.t
        if self.job or not e or not self.snapshot:return
        try:
            if not self.valid():raise ValueError(t('Kaynak değişti; yeniden açın.','Source changed; reopen.'))
            jump=location(self.index,self.snapshot,e,end)
            if not self.owner.stage_jump(jump):raise ValueError(t('Ana dalga meşgul','Main wave busy'))
        except (ValueError,OSError,IndexError) as exc:self.count.configure(text=str(exc));return
        self.finish_close()

    def destroyed(self,event):
        if event.widget is self.window:self.stop.set()

    def close(self):
        self.closing=True;self.stop.set()
        if self.job:self.window.withdraw();return
        self.finish_close()

    def finish_close(self):
        if self.timer is not None:self.window.after_cancel(self.timer);self.timer=None
        self.window.destroy()
        if self.previous is not None and self.previous.winfo_exists():self.previous.grab_set()
