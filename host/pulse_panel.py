"""TR/EN pulse search in the existing LA05 recording workbench."""
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pulse_search import search, export_csv, ScanCancelled


class PulsePanel:
    def __init__(self, win, workbench):
        self.win, self.wb, self.index = win, workbench, workbench.index
        self.t = workbench.t
        self.result = None
        self.stop = threading.Event()
        self.results = queue.Queue()
        self.job = None
        self.timer = None
        win.title(self.t('Darbe arama', 'Pulse search'))
        win.geometry('1050x600')
        bar = ttk.Frame(win, padding=8)
        bar.pack(fill='x')
        self.channel = tk.StringVar(win, 'ALL')
        self.level = tk.StringVar(win, 'both')
        self.minimum = tk.StringVar(win, '100')
        self.maximum = tk.StringVar(win, '1000')
        for label, var, values in ((self.t('Kanal','Channel'), self.channel, ('ALL', *map(str, range(1,9)))), (self.t('Seviye (1/0)','Level (1/0)'), self.level, ('both','high','low'))):
            ttk.Label(bar, text=label).pack(side='left')
            ttk.Combobox(bar, textvariable=var, values=values, width=6, state='readonly').pack(side='left', padx=4)
        for label, var in ((self.t('En az µs','Min µs'),self.minimum),(self.t('En çok µs','Max µs'),self.maximum)):
            ttk.Label(bar,text=label).pack(side='left')
            ttk.Entry(bar,textvariable=var,width=10).pack(side='left',padx=4)
        self.run = ttk.Button(bar,text=self.t('Ara','Search'),command=self.start)
        self.run.pack(side='left')
        ttk.Button(bar,text=self.t('İptal','Cancel'),command=self.stop.set).pack(side='left')
        self.info = ttk.Label(win, padding=8, wraplength=1000)
        self.info.pack(fill='x')
        frame=ttk.Frame(win);frame.pack(fill='both',expand=True,padx=8)
        columns=('ch','level','first','last','start','end','duration')
        self.table=ttk.Treeview(frame,columns=columns,show='headings',selectmode='browse')
        for key,label in zip(columns,('CH',self.t('Seviye','Level'),self.t('İlk sayfa','First page'),self.t('Son sayfa','Last page'),self.t('Başlangıç tick','Start tick'),self.t('Bitiş tick','End tick'),'µs')):
            self.table.heading(key,text=label);self.table.column(key,width=120,anchor='center')
        scroll=ttk.Scrollbar(frame,orient='vertical',command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');self.table.pack(fill='both',expand=True)
        actions=ttk.Frame(win,padding=8);actions.pack(fill='x')
        self.go=ttk.Button(actions,text=self.t('Başlangıca git','Go to start'),command=self.navigate,state='disabled');self.go.pack(side='left')
        self.save=ttk.Button(actions,text=self.t('CSV kaydet','Save CSV'),command=self.export,state='disabled');self.save.pack(side='left')
        self.table.bind('<Double-1>',lambda e:self.navigate())
        self.info.configure(text=self.t('Yalnız iki kenarı gözlenen darbeler. İlk 1000 eşleşme gösterilir; tüm eşleşmeler sayılır. LA02 blokları ayrı, süre nominaldir.','Only pulses with both observed edges. First 1000 matches shown; all counted. LA02 blocks stay separate, timing is nominal.'))
        win.protocol('WM_DELETE_WINDOW',self.close)
        self.timer=win.after(100,self.poll)

    def start(self):
        if self.job is not None:return
        try:
            channels=range(1,9) if self.channel.get()=='ALL' else (int(self.channel.get()),)
            args=(self.index,channels,self.level.get(),int(self.minimum.get()),int(self.maximum.get()))
        except ValueError as exc:
            messagebox.showerror('LA22',str(exc),parent=self.win);return
        self.stop.clear();self.result=None
        self.table.delete(*self.table.get_children())
        for b in (self.run,self.go,self.save):b.configure(state='disabled')
        self.info.configure(text=self.t('Kayıt taranıyor…','Scanning recording…'))
        def worker():
            try:self.results.put(('ok',search(*args,cancelled=self.stop.is_set)))
            except ScanCancelled:self.results.put(('cancel',None))
            except Exception as exc:self.results.put(('error',str(exc)))
        self.job=threading.Thread(target=worker,daemon=True);self.job.start()

    def poll(self):
        try:status,value=self.results.get_nowait()
        except queue.Empty:pass
        else:
            self.job=None;self.run.configure(state='normal')
            if status=='ok':
                self.result=value
                for j,(ch,s,p,q,a,b,d) in enumerate(value['hits']):self.table.insert('', 'end',iid=str(j),values=(ch,s,p+1,q+1,a,b,d))
                note=f"{value['version']} | {self.t('Eşleşme','Matches')}: {value['matches']} | {self.t('Gösterilen','Shown')}: {len(value['hits'])} | {self.t('Sayfa','Pages')}: {value['pages']}"
                if value['version']=='LA02':note+=' | BLOCK GAP'
                elif value['terminal'] is None:note+=' | INCOMPLETE'
                else:note+=' | terminal='+str(value['terminal'])
                if value['observed_terminal']==5:note+=' | LOST'
                if value['error']:note+=' | '+self.t('Hatalı kayıt: doğrulanmış önek','Invalid record: validated prefix')
                if value['truncated']:note+=' | '+self.t('İlk 1000 sonuç','First 1000 results')
                self.info.configure(text=note);self.save.configure(state='normal')
                if value['hits']:self.go.configure(state='normal')
            else:self.info.configure(text=self.t('İptal edildi','Cancelled') if status=='cancel' else value)
        self.timer=self.win.after(100,self.poll)

    def navigate(self):
        selection=self.table.selection()
        if not self.result or not selection:return
        ch,_,page,_,a,b,_=self.result['hits'][int(selection[0])]
        if self.wb.index is not self.index:return
        try:self.wb.page_no=page;self.wb.load_page()
        except (ValueError,OSError,KeyError,TypeError) as exc:
            messagebox.showerror('LA22',str(exc),parent=self.win);return
        self.wb.channel.set(ch)
        self.wb.cursors=[a,min(b,self.wb.segments[-1][1])]
        self.wb.draw();self.close()

    def export(self):
        if self.result is None:return
        path=filedialog.asksaveasfilename(parent=self.win,defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if not path:return
        try:
            with open(path,'x',encoding='utf-8-sig',newline='') as f:export_csv(f,self.result)
        except (ValueError,OSError) as exc:messagebox.showerror('LA22',str(exc),parent=self.win)

    def close(self):
        self.stop.set()
        if self.timer is not None:self.win.after_cancel(self.timer)
        self.win.destroy()
