"""TR/EN recording-wide UART search, separate from SPI/I2C tools."""
import gc
import queue
import threading
import tkinter as tk
from tkinter import ttk
from uart_scan import scan
from pulse_search import ScanCancelled


class UARTScanPanel:
    def __init__(self, win, wb):
        self.win, self.wb, self.index = win, wb, wb.index
        self.t = wb.t
        self.result = None
        self.job = None
        self.stop = threading.Event()
        self.queue = queue.Queue()
        self.locations = []
        win.title(self.t('Kayıt geneli UART', 'Recording-wide UART'))
        win.geometry('950x600')
        self.channel = tk.StringVar(win, '1')
        self.baud = tk.StringVar(win, '300')
        self.value = tk.StringVar(win, '')
        bar = ttk.Frame(win, padding=8);bar.pack(fill='x')
        ttk.Label(bar,text=self.t('Kanal','Channel')).pack(side='left')
        ttk.Combobox(bar,textvariable=self.channel,values=tuple(range(1,9)),width=4,state='readonly').pack(side='left',padx=4)
        for label,var in (('Baud',self.baud),(self.t('Bayt (boş=tümü)','Byte (blank=all)'),self.value)):
            ttk.Label(bar,text=label).pack(side='left')
            ttk.Entry(bar,textvariable=var,width=10).pack(side='left',padx=4)
        self.run=ttk.Button(bar,text=self.t('Ara','Search'),command=self.start);self.run.pack(side='left')
        ttk.Button(bar,text=self.t('İptal','Cancel'),command=self.stop.set).pack(side='left')
        ttk.Label(win,text=self.t('Deneysel 8N1, 1–600 baud, 100 µs nominal örnekleme. Stop merkezi gerçek bitiş kenarı değildir. İlk 1000 eşleşme ve 1000 uyarı gösterilir; fiziksel kabul yok.', 'Experimental 8N1, 1–600 baud, nominal 100 µs sampling. Stop center is not an observed end edge. First 1000 matches and 1000 issues shown; hardware unverified.'),wraplength=900).pack(fill='x',padx=8)
        self.info=ttk.Label(win,padding=8,wraplength=900);self.info.pack(fill='x')
        frame=ttk.Frame(win);frame.pack(fill='both',expand=True,padx=8)
        cols=('type','page','tick','hex','decimal','ascii','stop')
        self.table=ttk.Treeview(frame,columns=cols,show='headings',selectmode='browse')
        for key,label,width in zip(cols,(self.t('Tür','Type'),self.t('Sayfa','Page'),self.t('Başlangıç µs','Start µs'),'HEX',self.t('Ondalık','Decimal'),'ASCII',self.t('Stop örneği µs','Stop sample µs')),(190,80,140,80,80,80,150)):
            self.table.heading(key,text=label);self.table.column(key,width=width)
        scroll=ttk.Scrollbar(frame,orient='vertical',command=self.table.yview);self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right',fill='y');self.table.pack(fill='both',expand=True)
        actions=ttk.Frame(win,padding=8);actions.pack(fill='x')
        self.go=ttk.Button(actions,text=self.t('Başlangıca git','Go to start'),command=self.navigate,state='disabled');self.go.pack(side='left')
        self.end=ttk.Button(actions,text=self.t('Stop örneğine git','Go to stop sample'),command=lambda:self.navigate(True),state='disabled');self.end.pack(side='left')
        self.table.bind('<<TreeviewSelect>>',lambda e:self.selection())
        win.protocol('WM_DELETE_WINDOW',self.close)
        self.timer=win.after(100,self.poll)

    def start(self):
        if self.job is not None:return
        try:
            raw=self.value.get().strip()
            value=int(raw,16 if raw.lower().startswith('0x') else 10) if raw else None
            args=(self.index,int(self.channel.get())-1,int(self.baud.get()),value)
        except ValueError as exc:
            self.info.configure(text=str(exc));return
        self.stop.clear();self.result=None;self.locations=[]
        self.table.delete(*self.table.get_children())
        for b in (self.run,self.go,self.end):b.configure(state='disabled')
        self.info.configure(text=self.t('Kayıt taranıyor…','Scanning recording…'))
        gc.collect()
        queue_,cancelled=self.queue,self.stop.is_set
        def worker():
            last=-1
            def progress(done,total,count):
                nonlocal last
                percent=100*done//max(1,total)
                if percent!=last:
                    last=percent;queue_.put(('progress',(done,total,count)))
            try:queue_.put(('ok',scan(*args,cancelled=cancelled,progress=progress)))
            except ScanCancelled:queue_.put(('cancel',None))
            except Exception as exc:queue_.put(('error',str(exc)))
        self.job=threading.Thread(target=worker,daemon=True);self.job.start()

    def poll(self):
        while True:
            try:status,value=self.queue.get_nowait()
            except queue.Empty:break
            if status=='progress':
                self.info.configure(text=self.t('Kayıt sayfası','Recording page')+f' {value[0]}/{value[1]} | {value[2]} | '+self.t('Doğrulama bekleniyor','Awaiting verification'))
                continue
            self.job.join();self.job=None;self.run.configure(state='normal')
            if status=='ok':self.render(value)
            else:self.info.configure(text=self.t('İptal edildi','Cancelled') if status=='cancel' else value)
        self.timer=self.win.after(100,self.poll)

    def render(self,r):
        self.result=r
        note=f"CH{r['ch']+1} | {r['baud']} baud | {self.t('Tam','Complete')}: {r['complete']} | {self.t('Eşleşme','Matches')}: {r['matches']} ({len(r['rows'])}) | {self.t('Uyarı','Issues')}: {r['issue_count']} ({len(r['issues'])}) | SHA256 {r['source_sha256'][:12]}…"
        if r['discontinuous']:note+=' | BLOCK GAP'
        elif r['terminal'] is None:note+=' | INCOMPLETE'
        if r['observed_terminal']==5:note+=' | LOST'
        if r['prefix_error']:note+=' | '+self.t('Doğrulanmış önek','Validated prefix')
        self.info.configure(text=note)
        for row in r['rows']:
            v=row['byte'];page,tick=row['page'],row['tick']
            self.table.insert('','end',iid=str(len(self.locations)),values=(self.t('Çerçeve','Frame'),page+1,tick*100,f'0x{v:02X}',v,chr(v) if 32<=v<=126 else '—',row['stop_tick']*100))
            self.locations.append((page,tick,(row['stop_page'],row['stop_tick'])))
        for page,tick,msg in r['issues']:
            label=self.t('Çerçeve hatası','Framing error') if msg=='UART framing error' else self.t('Eksik çerçeve','Truncated frame')
            self.table.insert('','end',iid=str(len(self.locations)),values=(label,page+1,tick*100,'','','',''))
            self.locations.append((page,tick,None))
        self.selection()

    def selection(self):
        selection=self.table.selection()
        ready=self.job is None and bool(selection) and int(selection[0])<len(self.locations)
        self.go.configure(state='normal' if ready else 'disabled')
        self.end.configure(state='normal' if ready and self.locations[int(selection[0])][2] is not None else 'disabled')

    def navigate(self,end=False):
        selected=self.table.selection()
        if self.job is not None or not selected or self.wb.index is not self.index:return
        page,tick,stop=self.locations[int(selected[0])]
        if end:
            if stop is None:return
            page,tick=stop
        old=self.wb.page_no
        try:self.wb.page_no=page;self.wb.load_page()
        except (ValueError,OSError,KeyError,TypeError,IndexError) as exc:
            self.wb.page_no=old;self.info.configure(text=str(exc));return
        self.wb.channel.set(self.result['ch']+1);self.wb.cursors=[tick,tick];self.wb.draw();self.close()

    def close(self):
        self.stop.set()
        if self.timer is not None:self.win.after_cancel(self.timer);self.timer=None
        if self.job is not None and self.job.is_alive():
            self.win.withdraw();self.timer=self.win.after(50,self.close);return
        if self.job is not None:self.job.join();self.job=None
        self.win.destroy()
