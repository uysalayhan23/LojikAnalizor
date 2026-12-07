"""TR/EN pulse search in the existing LA05 recording workbench."""
import gc
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pulse_search import search, export_csv, export_summary_csv, ScanCancelled, BIN_LABELS
from pulse_export import export_all
from pulse_pages import page_count, result_page


class PulsePanel:
    def __init__(self, win, workbench):
        self.win, self.wb, self.index = win, workbench, workbench.index
        self.t = workbench.t
        self.result = None
        self.visible_hits = []
        self.result_page_no = 1
        self.stop = threading.Event()
        self.results = queue.Queue()
        self.job = None
        self.timer = None
        win.title(self.t('Darbe arama', 'Pulse search'))
        win.geometry('1050x600')
        bar = ttk.Frame(win, padding=8)
        bar.pack(fill='x')
        self.all_label = self.t('Tümü', 'All')
        self.level_labels = {self.t('Her ikisi', 'Both'): 'both',
                             self.t('Yüksek (1)', 'High (1)'): 'high',
                             self.t('Düşük (0)', 'Low (0)'): 'low'}
        self.channel = tk.StringVar(win, self.all_label)
        self.level = tk.StringVar(win, next(iter(self.level_labels)))
        self.minimum = tk.StringVar(win, '100')
        self.maximum = tk.StringVar(win, '1000')
        for label, var, values in ((self.t('Kanal','Channel'), self.channel, (self.all_label, *map(str, range(1,9)))), (self.t('Seviye (1/0)','Level (1/0)'), self.level, tuple(self.level_labels))):
            ttk.Label(bar, text=label).pack(side='left')
            ttk.Combobox(bar, textvariable=var, values=values, width=11, state='readonly').pack(side='left', padx=4)
        for label, var in ((self.t('En az µs','Min µs'),self.minimum),(self.t('En çok µs','Max µs'),self.maximum)):
            ttk.Label(bar,text=label).pack(side='left')
            ttk.Entry(bar,textvariable=var,width=10).pack(side='left',padx=4)
        self.run = ttk.Button(bar,text=self.t('Ara','Search'),command=self.start)
        self.run.pack(side='left')
        ttk.Button(bar,text=self.t('İptal','Cancel'),command=self.stop.set).pack(side='left')
        self.info = ttk.Label(win, padding=8, wraplength=1000)
        self.info.pack(fill='x')
        self.tabs=ttk.Notebook(win);self.tabs.pack(fill='both',expand=True,padx=8)
        frame=ttk.Frame(self.tabs);self.tabs.add(frame,text=self.t('Darbeler','Pulses'))
        summary=ttk.Frame(self.tabs);self.tabs.add(summary,text=self.t('İstatistikler','Statistics'))
        self.stats=ttk.Treeview(summary,columns=('ch','level','count','min','max','mean'),show='headings',height=6,selectmode='browse')
        for key,label in zip(('ch','level','count','min','max','mean'),('CH',self.t('Seviye','Level'),self.t('Adet','Count'),self.t('En az µs','Min µs'),self.t('En çok µs','Max µs'),self.t('Ortalama µs','Mean µs'))):
            self.stats.heading(key,text=label);self.stats.column(key,width=130,anchor='center')
        statsbar=ttk.Scrollbar(summary,orient='vertical',command=self.stats.yview)
        self.stats.configure(yscrollcommand=statsbar.set)
        statsbar.pack(side='right',fill='y');self.stats.pack(fill='x',padx=4,pady=4)
        self.hist=tk.Canvas(summary,bg='#101827',height=190,highlightthickness=0)
        self.hist.pack(fill='both',expand=True,padx=4,pady=4)
        self.hist.bind('<Configure>',lambda e:self.draw_histogram())
        self.stats.bind('<<TreeviewSelect>>',lambda e:self.draw_histogram())
        pager=ttk.Frame(frame);pager.pack(fill='x',pady=4)
        self.page_text=tk.StringVar(win,'1')
        self.page_info=ttk.Label(pager,text='1 / 1')
        self.prev_page=ttk.Button(pager,text=self.t('Önceki','Previous'),command=lambda:self.open_result_page(self.result_page_no-1),state='disabled');self.prev_page.pack(side='left')
        self.next_page=ttk.Button(pager,text=self.t('Sonraki','Next'),command=lambda:self.open_result_page(self.result_page_no+1),state='disabled');self.next_page.pack(side='left')
        ttk.Label(pager,text=self.t('Sonuç sayfası','Result page')).pack(side='left',padx=4)
        self.page_entry=ttk.Entry(pager,textvariable=self.page_text,width=8,state='disabled');self.page_entry.pack(side='left')
        self.jump_page=ttk.Button(pager,text=self.t('Git','Go'),command=self.jump_result_page,state='disabled');self.jump_page.pack(side='left',padx=4)
        self.page_entry.bind('<Return>',lambda e:self.jump_result_page())
        self.page_info.pack(side='left',padx=8)
        columns=('ch','level','first','last','start','end','duration')
        self.table=ttk.Treeview(frame,columns=columns,show='headings',selectmode='browse')
        for key,label in zip(columns,('CH',self.t('Seviye','Level'),self.t('İlk sayfa','First page'),self.t('Son sayfa','Last page'),self.t('Başlangıç tick','Start tick'),self.t('Bitiş tick','End tick'),'µs')):
            self.table.heading(key,text=label);self.table.column(key,width=120,anchor='center')
        scroll=ttk.Scrollbar(frame,orient='vertical',command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');self.table.pack(fill='both',expand=True)
        actions=ttk.Frame(win,padding=8);actions.pack(fill='x')
        self.go=ttk.Button(actions,text=self.t('Başlangıca git','Go to start'),command=self.navigate,state='disabled');self.go.pack(side='left')
        self.end=ttk.Button(actions,text=self.t('Bitişe git','Go to end'),command=lambda:self.navigate(True),state='disabled');self.end.pack(side='left')
        self.save=ttk.Button(actions,text=self.t('İlk 1000 CSV','First 1000 CSV'),command=self.export,state='disabled');self.save.pack(side='left')
        self.save_summary=ttk.Button(actions,text=self.t('Özet CSV','Summary CSV'),command=lambda:self.export(True),state='disabled');self.save_summary.pack(side='left')
        self.save_all=ttk.Button(actions,text=self.t('Tüm eşleşmeler CSV','All matches CSV'),command=self.export_full,state='disabled');self.save_all.pack(side='left')
        self.table.bind('<Double-1>',lambda e:self.navigate())
        self.info.configure(text=self.t('Yalnız iki kenarı gözlenen darbeler. Her sayfada en çok 1000 eşleşme; tüm eşleşmeler sayılır. LA02 blokları ayrı, süre nominaldir.','Only pulses with both observed edges. Up to 1000 matches per page; all counted. LA02 blocks stay separate, timing is nominal.'))
        win.protocol('WM_DELETE_WINDOW',self.close)
        self.timer=win.after(100,self.poll)

    def start(self):
        if self.job is not None:return
        try:
            channels=range(1,9) if self.channel.get() in ('ALL',self.all_label) else (int(self.channel.get()),)
            args=(self.index,channels,self.level_labels.get(self.level.get(),self.level.get()),int(self.minimum.get()),int(self.maximum.get()))
        except ValueError as exc:
            messagebox.showerror('LA22',str(exc),parent=self.win);return
        self.stop.clear();self.result=None
        self.show_result_page(1,[])
        self.table.delete(*self.table.get_children())
        self.stats.delete(*self.stats.get_children());self.hist.delete('all')
        for b in (self.run,self.go,self.end,self.save,self.save_summary,self.save_all,self.prev_page,self.next_page,self.jump_page,self.page_entry):b.configure(state='disabled')
        self.info.configure(text=self.t('Kayıt taranıyor…','Scanning recording…'))
        # Collect discarded Tk windows on their owning thread before starting IO.
        gc.collect()
        results, cancelled = self.results, self.stop.is_set
        def worker():
            try:results.put(('ok',search(*args,cancelled=cancelled)))
            except ScanCancelled:results.put(('cancel',None))
            except Exception as exc:results.put(('error',str(exc)))
        self.job=threading.Thread(target=worker,daemon=True);self.job.start()

    def poll(self):
        try:status,value=self.results.get_nowait()
        except queue.Empty:pass
        else:
            if status in ('export_progress','page_progress'):
                # At most 101 progress messages per job; show latest available.
                while status in ('export_progress','page_progress'):
                    done,total,count=value
                    label=self.t('Tam CSV: sayfa','Full CSV: page') if status=='export_progress' else self.t('Sonuç doğrulama: kayıt sayfası','Verifying results: recording page')
                    self.info.configure(text=f"{label} {done}/{total} | {count} | "+self.t('Doğrulama bekleniyor','Awaiting verification'))
                    try:status,value=self.results.get_nowait()
                    except queue.Empty:
                        self.timer=self.win.after(100,self.poll);return
            self.job.join();self.job=None;self.run.configure(state='normal')
            if status=='ok':
                self.result=value
                self.show_result_page(1,value['hits'])
                note=f"{value['version']} | {self.t('Eşleşme','Matches')}: {value['matches']} | {self.t('Gösterilen','Shown')}: {len(value['hits'])} | {self.t('Sayfa','Pages')}: {value['pages']}"
                if value['version']=='LA02':note+=' | BLOCK GAP'
                elif value['terminal'] is None:note+=' | INCOMPLETE'
                else:note+=' | terminal='+str(value['terminal'])
                if value['observed_terminal']==5:note+=' | LOST'
                if value['error']:note+=' | '+self.t('Hatalı kayıt: doğrulanmış önek','Invalid record: validated prefix')
                if value['truncated']:note+=' | '+self.t('Tüm sonuçlar sayfalanabilir','All matches can be paged')
                note+=f" | {self.t('Nominal','Nominal')} {value['period_us']} µs | SHA256 {value['source_sha256'][:12]}…"
                self.info.configure(text=note);self.save.configure(state='normal');self.save_summary.configure(state='normal');self.save_all.configure(state='normal')
                for j,g in enumerate(value['statistics']):
                    fmt=lambda n:'—' if n is None else f'{n:.2f}'
                    self.stats.insert('', 'end',iid=str(j),values=(g['channel'],g['level'],g['count'],fmt(g['min_us']),fmt(g['max_us']),fmt(g['mean_us'])))
                if value['statistics']:
                    first=next((i for i,g in enumerate(value['statistics']) if g['count']),0)
                    self.stats.selection_set(str(first));self.stats.see(str(first));self.draw_histogram()
                if value['hits']:
                    self.go.configure(state='normal');self.end.configure(state='normal')
            else:
                if self.result is not None:
                    for b in (self.save,self.save_summary,self.save_all):b.configure(state='normal')
                    if self.visible_hits:
                        self.go.configure(state='normal');self.end.configure(state='normal')
                if status=='page_ok':
                    page,rows=value;self.show_result_page(page,rows)
                    self.info.configure(text=self.t('Son arama doğrulandı','Last search verified')+' | '+self.result['source_sha256'][:12]+'…')
                elif status=='export_ok':
                    self.info.configure(text=f"{self.t('Tam CSV kaydedildi','Full CSV saved')}: {value} | SHA256 {self.result['source_sha256'][:12]}…")
                else:
                    self.page_text.set(str(self.result_page_no))
                    self.info.configure(text=self.t('İptal edildi','Cancelled') if status=='cancel' else value)
        self.refresh_pager()
        self.timer=self.win.after(100,self.poll)

    def show_result_page(self,page,rows):
        self.result_page_no=page;self.visible_hits=rows
        self.page_text.set(str(page))
        self.table.delete(*self.table.get_children())
        for j,(ch,s,p,q,a,b,d) in enumerate(rows):self.table.insert('', 'end',iid=str(j),values=(ch,s,p+1,q+1,a,b,d))
        self.refresh_pager()

    def refresh_pager(self):
        pages=page_count(self.result) if self.result is not None else 1
        ready=self.result is not None and self.job is None
        total=self.result['matches'] if self.result is not None else 0
        first=(self.result_page_no-1)*self.result['limit']+1 if self.visible_hits else 0
        last=first+len(self.visible_hits)-1 if self.visible_hits else 0
        warning=''
        if self.result is not None:
            if self.result['version']=='LA02':warning+=' | BLOCK GAP'
            elif self.result['terminal'] is None:warning+=' | INCOMPLETE'
            if self.result['observed_terminal']==5:warning+=' | LOST'
            if self.result['error']:warning+=' | '+self.t('Doğrulanmış önek','Validated prefix')
        self.page_info.configure(text=f'{self.result_page_no} / {pages} | {first}–{last} / {total}'+warning)
        for button,enabled in ((self.prev_page,ready and self.result_page_no>1),(self.next_page,ready and self.result_page_no<pages),(self.jump_page,ready),(self.page_entry,ready)):
            button.configure(state='normal' if enabled else 'disabled')

    def jump_result_page(self):
        if self.job is not None or self.result is None:return
        try:page=int(self.page_text.get())
        except ValueError:page=0
        self.open_result_page(page)

    def open_result_page(self,page):
        if self.job is not None or self.result is None:return
        if not 1<=page<=page_count(self.result):
            self.info.configure(text=self.t('Geçersiz sonuç sayfası','Invalid result page'));self.page_text.set(str(self.result_page_no));return
        self.stop.clear()
        for b in (self.run,self.go,self.end,self.save,self.save_summary,self.save_all,self.prev_page,self.next_page,self.jump_page,self.page_entry):b.configure(state='disabled')
        self.info.configure(text=self.t('Son arama kaynağı doğrulanıyor…','Verifying last search source…'))
        gc.collect()
        results,cancelled=self.results,self.stop.is_set
        index,snapshot=self.index,self.result
        def worker():
            last=-1
            def progress(done,total,count):
                nonlocal last
                percent=100*done//max(1,total)
                if percent!=last:
                    last=percent;results.put(('page_progress',(done,total,count)))
            try:results.put(('page_ok',(page,result_page(index,snapshot,page,cancelled,progress))))
            except ScanCancelled:results.put(('cancel',None))
            except Exception as exc:results.put(('error',str(exc)))
        self.job=threading.Thread(target=worker,daemon=True);self.job.start()

    def draw_histogram(self):
        c=self.hist;c.delete('all')
        selected=self.stats.selection()
        if not self.result or not selected:return
        g=self.result['statistics'][int(selected[0])]
        w=max(200,c.winfo_width());h=max(120,c.winfo_height())
        c.create_text(8,12,anchor='w',fill='white',text=f"CH{g['channel']} / {g['level']} — "+self.t('Tüm filtre eşleşmeleri; süre µs','All filtered matches; duration µs'))
        step=(w-20)/len(BIN_LABELS);base=h-38;scale=max(1,max(g['bins']))
        for j,(label,count) in enumerate(zip(BIN_LABELS,g['bins'])):
            x=10+j*step;top=base-count*max(1,base-48)/scale
            c.create_rectangle(x+4,top,x+step-4,base,fill='#50e3a4',outline='')
            c.create_text(x+step/2,top-9,text=str(count),fill='white')
            c.create_text(x+step/2,base+4,text=label,fill='#cbd5e1',anchor='n',width=max(1,int(step-4)),font=('TkDefaultFont',8))

    def navigate(self, end=False):
        selection=self.table.selection()
        if self.job is not None or not self.result or not selection:return
        ch,_,first,last,a,b,_=self.visible_hits[int(selection[0])]
        page=last if end else first
        if self.wb.index is not self.index:return
        try:self.wb.page_no=page;self.wb.load_page()
        except (ValueError,OSError,KeyError,TypeError) as exc:
            messagebox.showerror('LA22',str(exc),parent=self.win);return
        self.wb.channel.set(ch)
        self.wb.cursors=[max(a,self.wb.segments[0][0]),min(b,self.wb.segments[-1][1])]
        self.wb.draw();self.close()

    def export(self, summary=False):
        if self.result is None or self.job is not None:return
        path=filedialog.asksaveasfilename(parent=self.win,defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if not path:return
        try:
            with open(path,'x',encoding='utf-8-sig',newline='') as f:(export_summary_csv if summary else export_csv)(f,self.result)
        except (ValueError,OSError) as exc:messagebox.showerror('LA22',str(exc),parent=self.win)

    def export_full(self):
        if self.result is None or self.job is not None:return
        path=filedialog.asksaveasfilename(parent=self.win,defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if not path:return
        self.stop.clear()
        for b in (self.run,self.go,self.end,self.save,self.save_summary,self.save_all,self.prev_page,self.next_page,self.jump_page,self.page_entry):b.configure(state='disabled')
        self.info.configure(text=self.t('Son arama filtreleriyle tam CSV hazırlanıyor…','Preparing full CSV from last search filters…'))
        gc.collect()
        results,cancelled=self.results,self.stop.is_set
        index,snapshot=self.index,self.result
        def worker():
            last=-1
            def progress(done,total,count):
                nonlocal last
                percent=100*done//max(1,total)
                if percent!=last:
                    last=percent;results.put(('export_progress',(done,total,count)))
            try:results.put(('export_ok',export_all(index,snapshot,path,cancelled,progress)))
            except ScanCancelled:results.put(('cancel',None))
            except Exception as exc:results.put(('error',str(exc)))
        self.job=threading.Thread(target=worker,daemon=True);self.job.start()

    def close(self):
        self.stop.set()
        if self.timer is not None:self.win.after_cancel(self.timer);self.timer=None
        if self.job is not None and self.job.is_alive():
            self.win.withdraw();self.timer=self.win.after(50,self.close);return
        if self.job is not None:self.job.join();self.job=None
        self.win.destroy()
