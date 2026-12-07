"""TR/EN multi-rule diagnosis; immutable completed snapshot and async navigation."""
import gc
import queue
import threading
import tkinter as tk
from tkinter import ttk
from multi_rule import scan, locate, ruleset, MAX_RULES
from pulse_search import ScanCancelled


def open_multi_rule(wb):
    if wb.worker or not wb.index:return
    win=tk.Toplevel(wb.window);win.transient(wb.window)
    MultiRulePanel(win,wb)
    win.grab_set();wb.window.wait_window(win);wb.window.grab_set()


class MultiRulePanel:
    def __init__(self,win,wb):
        self.win,self.wb,self.index=win,wb,wb.index
        self.t=wb.t;self.result=None;self.job=None;self.stop=threading.Event();self.queue=queue.Queue();self.timer=None;self.selected_rule=None
        win.title(self.t('Çoklu kural teşhisi','Multi-rule diagnosis'));win.geometry('1120x720')
        ttk.Label(win,text=self.t('Her kural bağımsızdır. Yalnız gözlenen kayıt değerlendirilir; emniyet garantisi değildir.','Each rule is independent. Observed recording only; not a safety guarantee.'),padding=8,wraplength=1050).pack(fill='x')
        self.tabs=ttk.Notebook(win);self.tabs.pack(fill='both',expand=True,padx=8)
        self.editor=ttk.Frame(self.tabs,padding=5);self.report=ttk.Frame(self.tabs,padding=5)
        self.tabs.add(self.editor,text=self.t('Kurallar','Rules'));self.tabs.add(self.report,text=self.t('Teşhis','Diagnosis'))
        top=ttk.Frame(self.editor);top.pack(fill='x')
        ttk.Label(top,text=self.t('Kural sayısı','Rule count')).pack(side='left')
        self.count=tk.StringVar(win,'2');count=ttk.Combobox(top,textvariable=self.count,values=tuple(range(1,MAX_RULES+1)),width=4,state='readonly');count.pack(side='left');count.bind('<<ComboboxSelected>>',lambda e:self.resize())
        self.levels={self.t('Önemsiz','Ignore'):None,'0':0,'1':1};ignore=next(iter(self.levels))
        grid=ttk.Frame(self.editor);grid.pack(fill='x',pady=5)
        for c,label in enumerate((self.t('Kural adı','Rule name'),*(f'CH{i+1}' for i in range(8)),self.t('Asgari tick','Min ticks'))):ttk.Label(grid,text=label).grid(row=0,column=c)
        self.vars=[];self.widgets=[]
        for n in range(MAX_RULES):
            name=tk.StringVar(win,f'R{n+1}');minimum=tk.StringVar(win,'3' if n==0 else '2')
            levels=[tk.StringVar(win,'1' if (n==0 and i<2) or (n==1 and i==1) else '0' if n==1 and i==2 else ignore) for i in range(8)]
            if n>=2:levels[n%8].set('1')
            self.vars.append((name,levels,minimum))
            row=[ttk.Entry(grid,textvariable=name,width=18),*(ttk.Combobox(grid,textvariable=v,values=tuple(self.levels),width=8,state='readonly') for v in levels),ttk.Entry(grid,textvariable=minimum,width=10)]
            for c,w in enumerate(row):w.grid(row=n+1,column=c,padx=2,pady=1)
            self.widgets.append(row)
        self.resize()
        self.coverage=ttk.Label(self.report,wraplength=1060,padding=5);self.coverage.pack(fill='x')
        self.summary=self.table(self.report,('rule','outcome','qualified','short','censored','matching','longest','retained'),(self.t('Kural','Rule'),self.t('Sonuç','Outcome'),self.t('Eşik','Threshold'),self.t('Kısa','Short'),self.t('Belirsiz','Censored'),self.t('Eşleşen tick','Matching ticks'),self.t('En uzun','Longest'),self.t('Ayrıntı','Details')),5)
        self.detail=self.table(self.report,('status','first','proof','last','exit','ticks','bounds'),(self.t('Durum','Status'),self.t('İlk','First'),self.t('Eşik','Threshold'),self.t('Son','Last'),self.t('Çıkış','Exit'),'Tick',self.t('Sınır','Boundary')),7)
        self.rule_info=ttk.Label(self.report,wraplength=1060);self.rule_info.pack(fill='x')
        self.summary.bind('<<TreeviewSelect>>',lambda e:self.select_rule());self.detail.bind('<<TreeviewSelect>>',lambda e:self.refresh())
        actions=ttk.Frame(self.report);actions.pack(fill='x');self.buttons={}
        for key,tr,en in (('first','İlke git','Go to first'),('proof','Eşiğe git','Go to threshold'),('last','Sona git','Go to last'),('exit','Çıkışa git','Go to exit')):
            b=ttk.Button(actions,text=self.t(tr,en),command=lambda k=key:self.navigate(k),state='disabled');b.pack(side='left');self.buttons[key]=b
        bottom=ttk.Frame(win,padding=8);bottom.pack(fill='x')
        self.run=ttk.Button(bottom,text=self.t('Tümünü incele','Analyze all'),command=self.start);self.run.pack(side='left')
        ttk.Button(bottom,text=self.t('İptal','Cancel'),command=self.stop.set).pack(side='left')
        self.info=ttk.Label(bottom,wraplength=850);self.info.pack(side='left',padx=8)
        win.protocol('WM_DELETE_WINDOW',self.close);self.timer=win.after(50,self.poll)

    def table(self,parent,cols,labels,height):
        frame=ttk.Frame(parent);frame.pack(fill='both',expand=True)
        t=ttk.Treeview(frame,columns=cols,show='headings',height=height,selectmode='browse')
        for col,label in zip(cols,labels):t.heading(col,text=label);t.column(col,width=125,minwidth=55)
        s=ttk.Scrollbar(frame,orient='vertical',command=t.yview);t.configure(yscrollcommand=s.set);s.pack(side='right',fill='y');t.pack(fill='both',expand=True)
        return t

    def resize(self):
        for n,row in enumerate(self.widgets):
            for w in row:
                if n<int(self.count.get()):w.grid()
                else:w.grid_remove()

    def launch(self,fn):
        if self.job is not None:return
        self.stop.clear();self.run.configure(state='disabled');gc.collect()
        out,cancelled=self.queue,self.stop.is_set
        def worker():
            try:out.put(fn(cancelled))
            except ScanCancelled:out.put(('cancel',None))
            except Exception as exc:out.put(('error',str(exc)))
        self.job=threading.Thread(target=worker,daemon=True);self.job.start();self.refresh()

    def start(self):
        if self.job is not None:return
        try:rules=ruleset(tuple((name.get(),tuple(self.levels[v.get()] for v in lv),int(m.get())) for name,lv,m in self.vars[:int(self.count.get())]))
        except (ValueError,KeyError) as exc:self.info.configure(text=str(exc));return
        index,out=self.index,self.queue;self.info.configure(text=self.t('İnceleniyor…','Scanning…'))
        def work(cancelled):
            last=-1
            def progress(done,total,count):
                nonlocal last
                p=100*done//max(1,total)
                if p!=last:last=p;out.put(('progress',(done,total,count)))
            return 'result',scan(index,rules,cancelled=cancelled,progress=progress)
        self.launch(work)

    def poll(self):
        self.timer=None
        while True:
            try:kind,value=self.queue.get_nowait()
            except queue.Empty:break
            if kind=='progress':self.info.configure(text=f'{value[0]}/{value[1]} | {value[2]}');continue
            self.job.join();self.job=None;self.run.configure(state='normal')
            if self.stop.is_set() or kind=='cancel':self.info.configure(text=self.t('İptal edildi','Cancelled'))
            elif kind=='result':self.result=value;self.render();self.info.configure(text=self.t('Tamamlandı','Completed'))
            elif kind=='location':
                if self.apply_location(value):return
            else:self.info.configure(text=value)
            self.refresh()
        self.timer=self.win.after(50,self.poll)

    def render(self):
        r=self.result;self.selected_rule=None;self.summary.delete(*self.summary.get_children());self.detail.delete(*self.detail.get_children())
        warn=(' | LA02 BLOCK GAP' if r['discontinuous'] else ' | INCOMPLETE' if r['terminal'] is None else '')+(' | LOST' if r['observed_terminal']==5 else '')+(' | PREFIX' if r['prefix_error'] else '')
        self.coverage.configure(text=self.t('Gözlenen / Birleşim / Örtüşme / Eşleşmeyen tick','Observed / Union / Overlap / Unmatched ticks')+f": {r['observed_ticks']} / {r['union_ticks']} / {r['overlap_ticks']} / {r['unmatched_ticks']} | "+self.t('Seviye eşleşmesi (süre eşiği değil)','Raw level matches (not dwell-qualified)')+f" | blocks {r['blocks']} | {r['version']} | SHA256 {r['source_sha256'][:16]}{warn}")
        names={'observed_threshold':self.t('Eşik gözlendi','Threshold observed'),'uncertain':self.t('Belirsiz','Uncertain'),'below_threshold':self.t('Eşik altı','Below threshold'),'not_observed':self.t('Gözlenmedi','Not observed'),'no_observation':self.t('Gözlem yok','No observation')}
        for i,e in enumerate(r['rules']):
            c=e['counts'];self.summary.insert('','end',iid=str(i),values=(e['name'],names[e['outcome']],c['qualified'],c['short'],c['censored'],e['matching_ticks'],e['longest_ticks'],f"{len(e['rows'])}/{sum(c.values())}"))
        self.summary.selection_set('0');self.select_rule();self.tabs.select(self.report)

    def select_rule(self):
        sel=self.summary.selection();selected=int(sel[0]) if self.result is not None and sel else None
        if selected==self.selected_rule:self.refresh();return
        self.selected_rule=selected;self.detail.delete(*self.detail.get_children())
        if selected is not None:
            e=self.result['rules'][selected];self.rule_info.configure(text=e['name']+' | '+' AND '.join(f'CH{i+1}={v}' for i,v in enumerate(e['levels']) if v is not None)+f" | min {e['minimum_ticks']} tick")
            names={'qualified':self.t('Eşik gözlendi','Threshold observed'),'short':self.t('Kısa','Short'),'censored':self.t('Belirsiz','Censored')}
            def loc(v):return '—' if v is None else f'{v[0]+1}:{v[1]}'
            for i,row in enumerate(e['rows']):
                bounds=('L' if row['left_censored'] else '')+('R' if row['right_censored'] else '')
                self.detail.insert('','end',iid=str(i),values=(names[row['status']],*(loc(row[k]) for k in ('first','proof','last','exit')),row['ticks'],bounds or '—'))
        self.refresh()

    def selection(self):
        a,b=self.summary.selection(),self.detail.selection()
        return (int(a[0]),int(b[0])) if self.result is not None and a and b and int(a[0])==self.selected_rule else None

    def refresh(self):
        sel=self.selection();row=self.result['rules'][sel[0]]['rows'][sel[1]] if sel else None
        for k,b in self.buttons.items():b.configure(state='normal' if self.job is None and row and row[k] is not None else 'disabled')

    def navigate(self,key):
        sel=self.selection()
        if self.job is not None or not sel or self.wb.index is not self.index:return
        index,result=self.index,self.result;self.info.configure(text=self.t('Konum doğrulanıyor…','Verifying location…'))
        self.launch(lambda cancelled:('location',locate(index,result,*sel,key,cancelled)))

    def apply_location(self,value):
        if self.wb.index is not self.index:return False
        page,tick,ch=value;old=self.wb.page_no
        try:self.wb.page_no=page;self.wb.load_page()
        except (ValueError,OSError,KeyError,TypeError,IndexError) as exc:self.wb.page_no=old;self.info.configure(text=str(exc));return False
        self.wb.channel.set(ch);self.wb.cursors=[tick,tick];self.wb.draw();self.close();return True

    def close(self):
        self.stop.set()
        if self.timer is not None:self.win.after_cancel(self.timer);self.timer=None
        if self.job is not None and self.job.is_alive():self.win.withdraw();self.timer=self.win.after(50,self.close);return
        if self.job is not None:self.job.join();self.job=None
        self.win.destroy()
