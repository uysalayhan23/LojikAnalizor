"""TR/EN observed-state diagnosis with verified waveform navigation."""
import gc
import queue
import threading
import tkinter as tk
from tkinter import ttk
from state_matrix import scan, locate, validate
from pulse_search import ScanCancelled
from event_core import LOST


def open_state_matrix(wb):
    if wb.worker or not wb.index:return
    win=tk.Toplevel(wb.window);win.transient(wb.window)
    StateMatrixPanel(win,wb)
    win.grab_set();wb.window.wait_window(win);wb.window.grab_set()


class StateMatrixPanel:
    LIMIT=1000

    def __init__(self,win,wb):
        self.win,self.wb,self.index,self.t=win,wb,wb.index,wb.t
        self.result=None;self.job=None;self.stop=threading.Event();self.messages=queue.Queue();self.timer=None
        win.title(self.t('Durum ve geçiş teşhisi','State and transition diagnosis'));win.geometry('1100x650')
        top=ttk.Frame(win,padding=8);top.pack(fill='x');self.channels=[tk.BooleanVar(win,True) for _ in range(8)]
        for i,v in enumerate(self.channels):ttk.Checkbutton(top,text=f'CH{i+1}',variable=v).pack(side='left')
        self.run=ttk.Button(top,text=self.t('İncele','Analyze'),command=self.start);self.run.pack(side='left',padx=8)
        ttk.Button(top,text=self.t('İptal','Cancel'),command=self.stop.set).pack(side='left')
        self.coverage=ttk.Label(win,wraplength=1050,padding=5);self.coverage.pack(fill='x')
        ttk.Label(win,text=self.t('Kod CH8…CH1; — seçilmedi. Sınır belirsiz süreler gözlenen alt sınırdır. Fiziksel nedensellik çıkarılmaz.','Code CH8…CH1; — ignored. Censored dwell is an observed lower bound. No physical causality inferred.'),wraplength=1050).pack(fill='x')
        self.tabs=ttk.Notebook(win);self.tabs.pack(fill='both',expand=True,padx=8)
        states=ttk.Frame(self.tabs);edges=ttk.Frame(self.tabs);self.tabs.add(states,text=self.t('Durum süreleri','State occupancy'));self.tabs.add(edges,text=self.t('Yönlü geçişler','Directed transitions'))
        self.states=self.table(states,('state','ticks','fraction','runs','censored','longest','first','last'),(self.t('Durum','State'),'Tick','%',self.t('Kalma sayısı','Runs'),self.t('Belirsiz','Censored'),self.t('En uzun tick','Longest ticks'),self.t('İlk','First'),self.t('Son','Last')))
        filters=ttk.Frame(edges);filters.pack(fill='x');self.source=tk.StringVar(win,'*');self.target=tk.StringVar(win,'*');self.filters=[]
        for name,var in ((self.t('Kaynak','From'),self.source),(self.t('Hedef','To'),self.target)):
            ttk.Label(filters,text=name).pack(side='left');box=ttk.Combobox(filters,textvariable=var,values=('*',),state='readonly',width=15);box.pack(side='left');box.bind('<<ComboboxSelected>>',lambda e:self.render_edges());self.filters.append(box)
        self.edge_info=ttk.Label(filters);self.edge_info.pack(side='left',padx=8)
        self.edges=self.table(edges,('source','target','count','first','last'),(self.t('Kaynak','From'),self.t('Hedef','To'),self.t('Sayı','Count'),self.t('İlk geçiş','First transition'),self.t('Son geçiş','Last transition')))
        bottom=ttk.Frame(win,padding=8);bottom.pack(fill='x');self.buttons={}
        for k,tr,en in (('first','İlke git','Go to first'),('last','Sona git','Go to last')):
            b=ttk.Button(bottom,text=self.t(tr,en),command=lambda w=k:self.navigate(w),state='disabled');b.pack(side='left');self.buttons[k]=b
        self.info=ttk.Label(bottom,wraplength=760);self.info.pack(side='left',padx=8)
        for table in (self.states,self.edges):table.bind('<<TreeviewSelect>>',lambda e:self.refresh())
        self.tabs.bind('<<NotebookTabChanged>>',lambda e:self.refresh());win.protocol('WM_DELETE_WINDOW',self.close);self.timer=win.after(50,self.poll)

    def table(self,parent,cols,labels):
        frame=ttk.Frame(parent);frame.pack(fill='both',expand=True)
        table=ttk.Treeview(frame,columns=cols,show='headings',selectmode='browse')
        for key,label in zip(cols,labels):table.heading(key,text=label);table.column(key,width=120,minwidth=50)
        scroll=ttk.Scrollbar(frame,orient='vertical',command=table.yview);scroll.pack(side='right',fill='y');table.configure(yscrollcommand=scroll.set);table.pack(fill='both',expand=True)
        return table

    def start(self):
        if self.job is not None:return
        try:mask=validate(sum(1<<i for i,v in enumerate(self.channels) if v.get()))
        except ValueError as exc:self.info.configure(text=str(exc));return
        index,q=self.index,self.messages;self.info.configure(text=self.t('İnceleniyor…','Scanning…'))
        def work(stop):
            last=-1
            def progress(done,total,n):
                nonlocal last
                p=100*done//max(1,total)
                if p!=last:last=p;q.put(('progress',f'{done}/{total} | {n}'))
            return 'result',scan(index,mask,stop,progress)
        self.launch(work)

    def launch(self,fn):
        if self.job is not None:return
        self.stop.clear();gc.collect();q,stop=self.messages,self.stop.is_set
        def worker():
            try:q.put(fn(stop))
            except ScanCancelled:q.put(('cancel',None))
            except Exception as exc:q.put(('error',str(exc)))
        self.job=threading.Thread(target=worker,daemon=True);self.job.start();self.refresh()

    def poll(self):
        self.timer=None
        while True:
            try:kind,value=self.messages.get_nowait()
            except queue.Empty:break
            if kind=='progress':self.info.configure(text=value);continue
            self.job.join();self.job=None
            if self.stop.is_set() or kind=='cancel':self.info.configure(text=self.t('İptal edildi','Cancelled'))
            elif kind=='result':self.result=value;self.render();self.info.configure(text=self.t('Tamamlandı','Completed'))
            elif kind=='location':
                if self.apply_location(value):return
            else:self.info.configure(text=value)
            self.refresh()
        self.timer=self.win.after(50,self.poll)

    def code(self,state):return ''.join(str((state>>i)&1) if self.result['mask']&(1<<i) else '—' for i in range(7,-1,-1))

    @staticmethod
    def loc(v):return f'{v[0]+1}:{v[1]}'

    def render(self):
        r=self.result;flags=(' | LA02 BLOCK GAP' if r['discontinuous'] else ' | INCOMPLETE' if r['terminal'] is None else '')+(' | LOST' if r['observed_terminal']==LOST else '')+(' | PREFIX' if r['prefix_error'] else '')
        self.coverage.configure(text=self.t('Gözlenen tick / durum / geçiş / blok','Observed ticks / states / transitions / blocks')+f": {r['observed_ticks']} / {len(r['states'])} / {r['transitions']} / {r['blocks']} | mask 0x{r['mask']:02X} | {r['version']} | SHA256 {r['source_sha256'][:16]}{flags}")
        self.states.delete(*self.states.get_children())
        for i,s in sorted(enumerate(r['states']),key=lambda x:(-x[1]['ticks'],x[1]['state'])):
            self.states.insert('','end',iid=str(i),values=(self.code(s['state']),s['ticks'],f"{100*s['fraction']:.2f}",s['runs'],s['censored_runs'],s['longest_ticks'],self.loc(s['first']),self.loc(s['last'])))
        values=('*',*(self.code(s['state']) for s in r['states']))
        for box in self.filters:box.configure(values=values)
        self.source.set('*');self.target.set('*');self.render_edges()

    def render_edges(self):
        if self.result is None:return
        self.edges.delete(*self.edges.get_children());src,dst=self.source.get(),self.target.get()
        rows=[(i,e) for i,e in enumerate(self.result['edges']) if src in ('*',self.code(e['source'])) and dst in ('*',self.code(e['target']))]
        rows.sort(key=lambda x:(-x[1]['count'],x[1]['source'],x[1]['target']))
        for i,e in rows[:self.LIMIT]:
            pair=lambda loc:' → '.join(self.loc(p) for p in loc)
            self.edges.insert('','end',iid=str(i),values=(self.code(e['source']),self.code(e['target']),e['count'],pair(e['first']),pair(e['last'])))
        self.edge_info.configure(text=f'{min(len(rows),self.LIMIT)}/{len(rows)} '+self.t('tür; tümü için filtrele','types; filter to see all'));self.refresh()

    def selection(self):
        if self.result is None:return None
        kind,table=('states',self.states) if self.tabs.index(self.tabs.select())==0 else ('edges',self.edges)
        sel=table.selection();return (kind,int(sel[0])) if sel else None

    def refresh(self):
        self.run.configure(state='disabled' if self.job is not None else 'normal')
        for b in self.buttons.values():b.configure(state='normal' if self.job is None and self.selection() is not None else 'disabled')

    def navigate(self,which):
        sel=self.selection()
        if self.job is not None or not sel or self.wb.index is not self.index:return
        index,result=self.index,self.result;self.info.configure(text=self.t('Konum doğrulanıyor…','Verifying location…'))
        self.launch(lambda stop:('location',(sel,locate(index,result,*sel,which,stop))))

    def apply_location(self,value):
        sel,(page,tick,ch)=value
        if self.wb.index is not self.index or sel!=self.selection():self.info.configure(text=self.t('Seçim değişti','Selection changed'));return False
        old=self.wb.page_no
        try:self.wb.page_no=page;self.wb.load_page()
        except (ValueError,OSError,KeyError,TypeError,IndexError) as exc:self.wb.page_no=old;self.info.configure(text=str(exc));return False
        self.wb.channel.set(ch);self.wb.cursors=[tick,tick];self.wb.draw();self.close();return True

    def close(self):
        self.stop.set()
        if self.timer is not None:self.win.after_cancel(self.timer);self.timer=None
        if self.job is not None and self.job.is_alive():self.win.withdraw();self.timer=self.win.after(50,self.close);return
        if self.job is not None:self.job.join();self.job=None
        self.win.destroy()
