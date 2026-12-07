"""TR/EN recording-wide SPI/I2C search in the LA05 workbench."""
import gc
import json
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from decoder_scan import scan, export_csv
from decoder_export import export_all
from decoder_pages import page_count, result_pages
from pulse_search import ScanCancelled
from diagnostic_context import inspect as inspect_context


class DecoderScanPanel:
    def __init__(self, win, wb):
        self.win, self.wb, self.index = win, wb, wb.index
        self.t = wb.t
        self.result = None
        self.locations = []
        self.ends = []
        self.page_numbers = (1, 1)
        self.job = None
        self.stop = threading.Event()
        self.queue = queue.Queue()
        win.title(self.t('Kayıt geneli protokol arama', 'Recording-wide protocol search'))
        win.geometry('1050x680')
        self.kind = tk.StringVar(win, 'SPI')
        self.ch = [tk.StringVar(win, str(i+1)) for i in range(4)]
        self.mode = tk.StringVar(win, '0')
        self.order = tk.StringVar(win, 'MSB')
        self.duplex = tk.BooleanVar(win, False)
        self.queries = {self.t('Tümü','All'):'all',self.t('Veri baytı','Payload byte'):'byte',
                        self.t('I2C adresi','I2C address'):'address','I2C NACK':'nack'}
        self.query = tk.StringVar(win, next(iter(self.queries)))
        self.value = tk.StringVar(win, '0xA5')
        bar = ttk.Frame(win, padding=8);bar.pack(fill='x')
        ttk.Label(bar,text=self.t('Protokol','Protocol')).grid(row=0,column=0)
        ttk.Combobox(bar,textvariable=self.kind,values=('SPI','I2C'),width=8,state='readonly').grid(row=0,column=1)
        for i,label in enumerate(('CLK/SCL','MOSI/SDA','CS','MISO')):
            ttk.Label(bar,text=label).grid(row=1,column=i*2)
            ttk.Combobox(bar,textvariable=self.ch[i],values=tuple(range(1,9)),width=4,state='readonly').grid(row=1,column=i*2+1)
        ttk.Label(bar,text='SPI mode').grid(row=2,column=0)
        ttk.Combobox(bar,textvariable=self.mode,values=('0','1','2','3'),width=4,state='readonly').grid(row=2,column=1)
        ttk.Combobox(bar,textvariable=self.order,values=('MSB','LSB'),width=5,state='readonly').grid(row=2,column=2)
        ttk.Checkbutton(bar,text='MISO',variable=self.duplex).grid(row=2,column=3)
        ttk.Combobox(bar,textvariable=self.query,values=tuple(self.queries),width=17,state='readonly').grid(row=3,column=0,columnspan=2)
        ttk.Entry(bar,textvariable=self.value,width=10).grid(row=3,column=2)
        self.run=ttk.Button(bar,text=self.t('Kayıt genelinde ara','Search recording'),command=self.start);self.run.grid(row=3,column=3,columnspan=2)
        ttk.Button(bar,text=self.t('İptal','Cancel'),command=self.stop.set).grid(row=3,column=5)
        ttk.Label(win,text=self.t('Deneysel SPI/I2C ≤200 Hz; fiziksel doğrulama yok. LA02 blokları ayrı. En çok 1000 eşleşme ve 1000 uyarı saklanır. NACK her zaman hata değildir.', 'Experimental SPI/I2C ≤200 Hz; hardware unverified. LA02 blocks separate. Retain up to 1000 matches and 1000 issues. NACK is not always a fault.'),wraplength=1000).pack(fill='x',padx=8)
        self.info=ttk.Label(win,padding=8,wraplength=1000);self.info.pack(fill='x')
        frame=ttk.Frame(win);frame.pack(fill='both',expand=True,padx=8)
        self.pagers = []
        for group, label in enumerate((self.t('İşlemler','Transactions'),self.t('Uyarılar','Issues'))):
            bar=ttk.Frame(frame);bar.pack(fill='x')
            ttk.Label(bar,text=label,width=14).pack(side='left')
            var=tk.StringVar(win,'1')
            prev=ttk.Button(bar,text=self.t('Önceki','Previous'),command=lambda g=group:self.change_page(g,-1),state='disabled');prev.pack(side='left')
            nxt=ttk.Button(bar,text=self.t('Sonraki','Next'),command=lambda g=group:self.change_page(g,1),state='disabled');nxt.pack(side='left')
            entry=ttk.Entry(bar,textvariable=var,width=7,state='disabled');entry.pack(side='left',padx=4)
            jump=ttk.Button(bar,text=self.t('Git','Go'),command=lambda g=group:self.change_page(g),state='disabled');jump.pack(side='left')
            entry.bind('<Return>',lambda e,g=group:self.change_page(g))
            label_=ttk.Label(bar,text='1 / 1');label_.pack(side='left',padx=8)
            self.pagers.append((var,prev,nxt,entry,jump,label_))
        cols=('type','page','tick','summary','end','duration')
        self.table=ttk.Treeview(frame,columns=cols,show='headings',selectmode='browse')
        for col,title,width in zip(cols,(self.t('Tür','Type'),self.t('Kayıt sayfası','Recording page'),self.t('Nominal µs','Nominal µs'),self.t('İçerik','Content'),self.t('Bitiş µs','End µs'),self.t('Süre µs','Duration µs')),(80,100,110,440,110,110)):
            self.table.heading(col,text=title);self.table.column(col,width=width,stretch=col=='summary')
        scroll=ttk.Scrollbar(frame,orient='vertical',command=self.table.yview);self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right',fill='y');self.table.pack(fill='both',expand=True)
        self.detail=tk.Text(win,height=10,wrap='word',state='disabled');self.detail.pack(fill='x',padx=8)
        self.table.bind('<<TreeviewSelect>>',lambda e:self.show_detail())
        actions=ttk.Frame(win,padding=8);actions.pack(fill='x')
        self.go=ttk.Button(actions,text=self.t('Başlangıca git','Go to start'),command=self.navigate,state='disabled');self.go.pack(side='left')
        self.end=ttk.Button(actions,text=self.t('Bitişe git','Go to end'),command=lambda:self.navigate(True),state='disabled');self.end.pack(side='left')
        self.save=ttk.Button(actions,text=self.t('İlk sonuçlar CSV','First results CSV'),command=self.export,state='disabled');self.save.pack(side='left')
        self.save_all=ttk.Button(actions,text=self.t('Tam protokol CSV','Full protocol CSV'),command=self.export_full,state='disabled');self.save_all.pack(side='left')
        self.radius=tk.StringVar(win,'100')
        ttk.Label(actions,text=self.t('± tick','± ticks')).pack(side='left',padx=4)
        ttk.Entry(actions,textvariable=self.radius,width=6).pack(side='left')
        self.context=ttk.Button(actions,text=self.t('8 kanal olay çevresi','8-channel context'),command=self.inspect_selected,state='disabled');self.context.pack(side='left')
        win.protocol('WM_DELETE_WINDOW',self.close)
        self.timer=win.after(100,self.poll)

    def start(self):
        if self.job is not None:return
        try:
            kind=self.kind.get();n=2 if kind=='I2C' else 4 if self.duplex.get() else 3
            chs=tuple(int(v.get())-1 for v in self.ch[:n]);query=self.queries[self.query.get()]
            raw=self.value.get().strip();value=int(raw,16 if raw.lower().startswith('0x') else 10) if query in ('byte','address') else None
            args=(self.index,kind,chs,int(self.mode.get()),self.order.get()=='LSB',query,value)
        except (ValueError,KeyError) as exc:
            self.info.configure(text=str(exc));return
        self.stop.clear();self.result=None;self.locations=[];self.ends=[];self.page_numbers=(1,1);self.table.delete(*self.table.get_children());self.show_detail()
        for b in (self.run,self.go,self.end,self.save,self.save_all,self.context):b.configure(state='disabled')
        self.refresh_pagers(False)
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
            if status in ('progress','export_progress','page_progress'):
                label=self.t('Tam CSV: kayıt sayfası','Full CSV: recording page') if status=='export_progress' else self.t('Kayıt sayfası','Recording page')
                if status=='page_progress':label=self.t('Sonuç doğrulama: kayıt sayfası','Verifying results: recording page')
                self.info.configure(text=label+f' {value[0]}/{value[1]} | {value[2]} | '+self.t('Doğrulama bekleniyor','Awaiting verification'))
                continue
            self.job.join();self.job=None;self.run.configure(state='normal')
            if status=='ok':self.render(value)
            elif status=='page_ok':
                self.page_numbers,rows,issues=value
                self.render_rows(rows,issues)
                self.info.configure(text=self.t('Son arama doğrulandı','Last search verified')+' | '+self.summary)
            else:
                if self.result is not None:
                    self.save.configure(state='normal');self.save_all.configure(state='normal')
                    if self.locations:self.go.configure(state='normal')
                    self.show_detail()
                if status=='context_ok':
                    self.show_context(value)
                elif status=='export_ok':
                    self.info.configure(text=self.t('Tam CSV kaydedildi','Full CSV saved')+f': {value[0]} / {value[1]} | '+self.summary)
                else:
                    note=self.t('İptal edildi','Cancelled') if status=='cancel' else value
                    self.info.configure(text=note+(' | '+self.summary if self.result is not None else ''))
            for n,pager in enumerate(self.pagers):pager[0].set(str(self.page_numbers[n]))
            self.refresh_pagers()
        self.timer=self.win.after(100,self.poll)

    def render(self,result):
        self.result=result
        note=f"{result['kind']} | {self.t('Tam','Complete')}: {result['complete']} | {self.t('Eşleşme','Matches')}: {result['matches']} ({len(result['rows'])}) | {self.t('Uyarı','Issues')}: {result['issue_count']} ({len(result['issues'])}) | SHA256 {result['source_sha256'][:12]}…"
        if result['discontinuous']:note+=' | BLOCK GAP'
        elif result['terminal'] is None:note+=' | INCOMPLETE'
        if result['observed_terminal']==5:note+=' | LOST'
        if result['prefix_error']:note+=' | '+self.t('Doğrulanmış önek','Validated prefix')
        self.summary=note
        self.info.configure(text=note)
        self.page_numbers=(1,1)
        self.render_rows(result['rows'],result['issues'])

    def render_rows(self,rows,issues):
        self.table.delete(*self.table.get_children());self.locations=[];self.ends=[]
        result=self.result
        for row in rows:
            if result['kind']=='SPI':
                text='MOSI: '+' '.join(f'{b:02X}' for b in row['mosi'])
                if row['miso'] is not None:text+=' | MISO: '+' '.join(f'{b:02X}' for b in row['miso'])
            else:
                text=f"0x{row['address']:02X} {'R' if row['read'] else 'W'} {'ACK' if row['address_ack'] else 'NACK'} | "+' '.join(f"{b:02X}({'ACK' if ack else 'NACK'})" for b,ack in row['data'])+' | '+row['end']
            self.add_row(row['page'],row['tick'],self.t('İşlem','Frame'),text,json.dumps(row,ensure_ascii=False),(row['end_page'],row['end_tick']))
        for page,tick,message in issues:
            self.add_row(page,tick,self.t('Uyarı','Issue'),message,message)
        self.go.configure(state='normal' if self.locations else 'disabled')
        self.save.configure(state='normal');self.save_all.configure(state='normal')
        self.show_detail();self.refresh_pagers()

    def refresh_pagers(self,ready=True):
        ready=ready and self.result is not None and self.job is None
        for n,(var,prev,nxt,entry,jump,label) in enumerate(self.pagers):
            page=self.page_numbers[n];group=('rows','issues')[n]
            total=self.result[('matches','issue_count')[n]] if self.result else 0
            pages=page_count(self.result,group) if self.result else 1
            size=self.result['limit'] if self.result else 1000
            lo=(page-1)*size+1 if total else 0;hi=min(page*size,total)
            label.configure(text=f'{page} / {pages} | {lo}–{hi} / {total}')
            for button,enabled in ((prev,ready and page>1),(nxt,ready and page<pages),(entry,ready),(jump,ready)):
                button.configure(state='normal' if enabled else 'disabled')

    def change_page(self,group,delta=None):
        if self.job is not None or self.result is None:return
        var=self.pagers[group][0]
        try:page=int(var.get()) if delta is None else self.page_numbers[group]+delta
        except ValueError:page=0
        if not 1<=page<=page_count(self.result,('rows','issues')[group]):
            var.set(str(self.page_numbers[group]));self.info.configure(text=self.t('Geçersiz sonuç sayfası','Invalid result page')+' | '+self.summary);return
        pages=list(self.page_numbers);pages[group]=page;pages=tuple(pages)
        self.stop.clear()
        for b in (self.run,self.go,self.end,self.save,self.save_all,self.context):b.configure(state='disabled')
        self.refresh_pagers(False)
        self.info.configure(text=self.t('Son arama kaynağı doğrulanıyor…','Verifying last search source…'))
        gc.collect()
        queue_,cancelled=self.queue,self.stop.is_set
        index,snapshot=self.index,self.result
        def worker():
            last=-1
            def progress(done,total,count):
                nonlocal last
                percent=100*done//max(1,total)
                if percent!=last:
                    last=percent;queue_.put(('page_progress',(done,total,count)))
            try:
                rows,issues=result_pages(index,snapshot,*pages,cancelled,progress)
                queue_.put(('page_ok',(pages,rows,issues)))
            except ScanCancelled:queue_.put(('cancel',None))
            except Exception as exc:queue_.put(('error',str(exc)))
        self.job=threading.Thread(target=worker,daemon=True);self.job.start()

    def add_row(self,page,tick,kind,text,detail,end=None):
        self.table.insert('','end',iid=str(len(self.locations)),values=(kind,page+1,tick*100,text,end[1]*100 if end else '',(end[1]-tick)*100 if end else ''))
        self.locations.append((page,tick,detail));self.ends.append(end)

    def show_detail(self):
        selection=self.table.selection()
        self.detail.configure(state='normal');self.detail.delete('1.0','end')
        selected=int(selection[0]) if selection else None
        if selected is not None and selected<len(self.locations):self.detail.insert('end',self.locations[selected][2])
        self.detail.configure(state='disabled')
        self.end.configure(state='normal' if self.job is None and selected is not None and selected<len(self.ends) and self.ends[selected] is not None else 'disabled')
        self.context.configure(state='normal' if self.job is None and selected is not None and selected<len(self.locations) and self.result is not None else 'disabled')

    def inspect_selected(self):
        selection=self.table.selection()
        if self.job is not None or self.result is None or not selection:return
        page,tick,_=self.locations[int(selection[0])]
        try:radius=int(self.radius.get())
        except ValueError:radius=0
        if not 1<=radius<=10000:
            self.info.configure(text=self.t('Çevre aralığı 1–10000 tick','Context radius 1–10000 ticks'));return
        self.stop.clear()
        for b in (self.run,self.go,self.end,self.save,self.save_all,self.context):b.configure(state='disabled')
        self.refresh_pagers(False)
        self.info.configure(text=self.t('Olay çevresi doğrulanıyor…','Verifying event context…'))
        gc.collect()
        index,sha=self.index,self.result['source_sha256']
        queue_,cancelled=self.queue,self.stop.is_set
        def worker():
            try:queue_.put(('context_ok',inspect_context(index,page,tick,radius,sha,cancelled)))
            except ScanCancelled:queue_.put(('cancel',None))
            except Exception as exc:queue_.put(('error',str(exc)))
        self.job=threading.Thread(target=worker,daemon=True);self.job.start()

    def show_context(self,result):
        self.info.configure(text=self.t('Olay çevresi doğrulandı','Event context verified')+' | '+self.summary)
        selection=self.table.selection()
        if not selection or self.locations[int(selection[0])][:2]!=(result['page'],result['tick']):
            self.info.configure(text=self.t('Seçim değişti; tekrar inceleyin','Selection changed; inspect again')+' | '+self.summary);return
        def edge(v):
            if v is None:return '—'
            direction=self.t('↑ yükselen','↑ rising') if v[1]=='rising' else self.t('↓ düşen','↓ falling')
            return f'{v[0]*result["period_us"]:+d} µs {direction}'
        lines=[self.t('Nominal zaman; nedensellik kanıtı değil.','Nominal time; not proof of causality.')+f' | P{result["page"]+1} tick {result["tick"]}',
               f'[{result["lo"]}, {result["hi"]}) '+self.t('gözlenen tick aralığı','observed tick range')]
        if result['clipped_before'] or result['clipped_after']:lines[-1]+=' | '+self.t('Sınırda kırpıldı','Clipped at boundary')
        if result['local']:lines[-1]+=' | LA02 BLOCK GAP'
        for row in result['rows']:
            lines.append(f'CH{row["channel"]}: {row["level"]} | ↑{row["rising"]} ↓{row["falling"]} | {edge(row["before"])} / {edge(row["after"])}')
        self.detail.configure(state='normal');self.detail.delete('1.0','end');self.detail.insert('end','\n'.join(lines));self.detail.configure(state='disabled')

    def navigate(self,end=False):
        selection=self.table.selection()
        if self.job is not None or not selection or self.wb.index is not self.index:return
        selected=int(selection[0])
        page,tick,_=self.locations[selected]
        if end:
            if self.ends[selected] is None:return
            page,tick=self.ends[selected]
        old=self.wb.page_no
        try:self.wb.page_no=page;self.wb.load_page()
        except (ValueError,OSError,KeyError,TypeError,IndexError) as exc:
            self.wb.page_no=old;self.info.configure(text=str(exc));return
        self.wb.channel.set(self.result['channels'][0]+1)
        self.wb.cursors=[tick,tick];self.wb.draw();self.close()

    def export(self):
        if self.job is not None or self.result is None:return
        path=filedialog.asksaveasfilename(parent=self.win,defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if not path:return
        try:
            with open(path,'x',encoding='utf-8-sig',newline='') as f:export_csv(f,self.result)
        except (OSError,ValueError) as exc:messagebox.showerror('LA26',str(exc),parent=self.win)

    def export_full(self):
        if self.job is not None or self.result is None:return
        path=filedialog.asksaveasfilename(parent=self.win,defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if not path:return
        self.stop.clear()
        for b in (self.run,self.go,self.end,self.save,self.save_all,self.context):b.configure(state='disabled')
        self.refresh_pagers(False)
        self.info.configure(text=self.t('Son arama raporu hazırlanıyor…','Preparing last search report…'))
        gc.collect()
        queue_,cancelled=self.queue,self.stop.is_set
        index,snapshot=self.index,self.result
        def worker():
            last=-1
            def progress(done,total,count):
                nonlocal last
                percent=100*done//max(1,total)
                if percent!=last:
                    last=percent;queue_.put(('export_progress',(done,total,count)))
            try:queue_.put(('export_ok',export_all(index,snapshot,path,cancelled,progress)))
            except ScanCancelled:queue_.put(('cancel',None))
            except Exception as exc:queue_.put(('error',str(exc)))
        self.job=threading.Thread(target=worker,daemon=True);self.job.start()

    def close(self):
        self.stop.set()
        if self.timer is not None:self.win.after_cancel(self.timer);self.timer=None
        if self.job is not None and self.job.is_alive():
            self.win.withdraw();self.timer=self.win.after(50,self.close);return
        if self.job is not None:self.job.join();self.job=None
        self.win.destroy()
