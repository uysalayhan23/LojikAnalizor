"""Reference-based observed transition diagnosis in the LA05 workbench."""
import gc
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog
from transition_reference import build, diagnose, load, save, locate_observed
from session_index import SessionIndex
from pulse_search import ScanCancelled


def open_reference(wb):
    if wb.worker or not wb.index:return
    win=tk.Toplevel(wb.window);win.transient(wb.window)
    ReferencePanel(win,wb)
    win.grab_set();wb.window.wait_window(win);wb.window.grab_set()


class ReferencePanel:
    PAGE=500
    def __init__(self,win,wb):
        self.win,self.wb,self.index,self.t=win,wb,wb.index,wb.t
        self.model=None;self.result=None;self.origin='';self.job=None;self.stop=threading.Event();self.messages=queue.Queue();self.timer=None;self.offset=0
        win.title(self.t('Referans geçiş teşhisi','Reference transition diagnosis'));win.geometry('1100x650')
        top=ttk.Frame(win,padding=8);top.pack(fill='x');self.name=tk.StringVar(win,self.t('Makine referansı','Machine reference'))
        ttk.Label(top,text=self.t('Referans adı','Reference name')).pack(side='left');ttk.Entry(top,textvariable=self.name,width=26).pack(side='left')
        self.channels=[tk.BooleanVar(win,True) for _ in range(8)]
        for i,v in enumerate(self.channels):ttk.Checkbutton(top,text=f'CH{i+1}',variable=v).pack(side='left')
        actions=ttk.Frame(win,padding=5);actions.pack(fill='x');self.controls=[]
        for attr,tr,en,cmd in [('create','Kayıttan oluştur','Build from recording',self.choose_reference),('load','Model yükle','Load model',self.load_model),('save','Model kaydet','Save model',self.save_model),('run','Mevcut kaydı karşılaştır','Compare current recording',self.start)]:
            b=ttk.Button(actions,text=self.t(tr,en),command=cmd);b.pack(side='left',padx=3);setattr(self,attr,b);self.controls.append(b)
        ttk.Button(actions,text=self.t('İptal','Cancel'),command=self.stop.set).pack(side='left')
        self.reference=ttk.Label(win,wraplength=1050,padding=5);self.reference.pack(fill='x')
        self.coverage=ttk.Label(win,wraplength=1050,padding=5);self.coverage.pack(fill='x')
        ttk.Label(win,text=self.t('Referansta olmayan geçiş kesin arıza değildir. Gözlenmeyen geçişe konum atanmaz. Kod CH8…CH1.','Novel transitions are not proof of faults. Unobserved transitions have no location. Code CH8…CH1.'),wraplength=1050).pack(fill='x')
        bar=ttk.Frame(win);bar.pack(fill='x');self.filter=tk.StringVar(win,'all')
        self.labels={'all':self.t('Tümü','All'),'shared':self.t('Ortak','Shared'),'novel_pair':self.t('Yeni geçiş','Novel pair'),'new_state':self.t('Yeni durum','New state'),'absent':self.t('Gözlenmedi','Not observed')}
        self.filter_label=tk.StringVar(win,self.labels['all']);box=ttk.Combobox(bar,textvariable=self.filter_label,values=tuple(self.labels.values()),state='readonly',width=18);box.pack(side='left');box.bind('<<ComboboxSelected>>',self.change_filter)
        ttk.Button(bar,text='◀',command=lambda:self.move(-1)).pack(side='left');ttk.Button(bar,text='▶',command=lambda:self.move(1)).pack(side='left');self.page=ttk.Label(bar);self.page.pack(side='left')
        frame=ttk.Frame(win);frame.pack(fill='both',expand=True,padx=8)
        cols=('status','source','target','reference','observed','first','last');self.table=ttk.Treeview(frame,columns=cols,show='headings',selectmode='browse')
        for key,label in zip(cols,(self.t('Sonuç','Status'),self.t('Kaynak','From'),self.t('Hedef','To'),self.t('Referans sayı','Reference count'),self.t('Gözlenen sayı','Observed count'),self.t('İlk hedef','First target'),self.t('Son hedef','Last target'))):self.table.heading(key,text=label);self.table.column(key,width=130,minwidth=55)
        scroll=ttk.Scrollbar(frame,orient='vertical',command=self.table.yview);scroll.pack(side='right',fill='y');self.table.configure(yscrollcommand=scroll.set);self.table.pack(fill='both',expand=True)
        self.table.bind('<<TreeviewSelect>>',lambda e:self.refresh())
        bottom=ttk.Frame(win,padding=8);bottom.pack(fill='x');self.nav={}
        for key,tr,en in [('first','İlk geçişe git','Go to first'),('last','Son geçişe git','Go to last')]:
            b=ttk.Button(bottom,text=self.t(tr,en),command=lambda k=key:self.navigate(k));b.pack(side='left');self.nav[key]=b
        self.info=ttk.Label(bottom,wraplength=750);self.info.pack(side='left',padx=8)
        self.refresh();win.protocol('WM_DELETE_WINDOW',self.close);self.timer=win.after(50,self.poll)

    def choose_reference(self):
        if self.job:return
        path=filedialog.askopenfilename(parent=self.win,filetypes=[('JSONL','*.jsonl'),('All','*')])
        if path:self.build_model(path)
    def build_model(self,path):
        mask=sum(1<<i for i,v in enumerate(self.channels) if v.get());name=self.name.get()
        if not mask:self.info.configure(text=self.t('Kanal seçin','Select channels'));return
        self.launch(lambda stop:('model',(build(SessionIndex(path),name,mask,stop),'built')))
    def load_model(self):
        if self.job:return
        path=filedialog.askopenfilename(parent=self.win,filetypes=[('JSON','*.json')])
        if path:
            try:self.set_model(load(path),'loaded')
            except (OSError,ValueError) as e:self.info.configure(text=str(e))
    def save_model(self):
        if self.job or self.model is None:return
        path=filedialog.asksaveasfilename(parent=self.win,defaultextension='.json',filetypes=[('JSON','*.json')])
        if path:
            try:self.info.configure(text='SHA256 '+save(path,self.model))
            except (OSError,ValueError) as e:self.info.configure(text=str(e))
    def set_model(self,model,origin):
        self.model=model;self.origin=origin;self.result=None;self.name.set(model['name']);self.coverage.configure(text='');self.offset=0
        for i,v in enumerate(self.channels):v.set(bool(model['mask']&(1<<i)))
        source=self.t('Kayıttan doğrulandı','Built from verified recording') if origin=='built' else self.t('Yüklü model; özgün kayıt doğrulanmadı','Loaded model; original recording not verified')
        self.reference.configure(text=f"{model['name']} | {source} | mask {model['mask']:02X} | {model['coverage']} | {model['observed_ticks']} tick | {len(model['edges'])} "+self.t('geçiş türü','transition types')+f" | SHA256 {model['source_sha256'][:16]}")
        self.render();self.refresh()
    def start(self):
        if self.job or self.model is None:return
        index,model=self.index,self.model
        self.launch(lambda stop:('result',diagnose(index,model,stop)))
    def launch(self,fn):
        if self.job:return
        self.stop.clear();gc.collect();q,stop=self.messages,self.stop.is_set
        self.info.configure(text=self.t('İşleniyor…','Working…'))
        def work():
            try:q.put(fn(stop))
            except ScanCancelled:q.put(('cancel',None))
            except Exception as e:q.put(('error',str(e)))
        self.job=threading.Thread(target=work,daemon=True);self.job.start();self.refresh()
    def poll(self):
        self.timer=None
        while True:
            try:k,v=self.messages.get_nowait()
            except queue.Empty:break
            self.job.join();self.job=None
            if self.stop.is_set() or k=='cancel':self.info.configure(text=self.t('İptal edildi','Cancelled'))
            elif k=='error':self.info.configure(text=v)
            elif k=='model':self.set_model(*v);self.info.configure(text=self.t('Model hazır','Model ready'))
            elif k=='result':self.result=v;self.offset=0;self.render();self.info.configure(text=self.t('Karşılaştırma hazır','Comparison ready'))
            elif k=='location':
                if self.apply_location(v):return
            self.refresh()
        self.timer=self.win.after(50,self.poll)
    def code(self,state):return ''.join(str((state>>i)&1) if self.model['mask']&(1<<i) else '—' for i in range(7,-1,-1))
    def change_filter(self,event=None):
        self.filter.set(next(k for k,v in self.labels.items() if v==self.filter_label.get()));self.offset=0;self.render()
    def items(self):
        if self.result is None:return []
        f=self.filter.get();r=self.result
        return [(f'o{i}',e) for i,e in enumerate(r['rows']) if f in ('all',e['status'])]+[(f'a{i}',dict(e,status='absent',observed_count=0)) for i,e in enumerate(r['absent']) if f in ('all','absent')]
    def move(self,step):
        n=len(self.items());self.offset=max(0,min(max(0,(n-1)//self.PAGE)*self.PAGE,self.offset+step*self.PAGE));self.render()
    def render(self):
        self.table.delete(*self.table.get_children());items=self.items();self.page.configure(text=f'{self.offset+1 if items else 0}–{min(len(items),self.offset+self.PAGE)} / {len(items)}')
        if self.result is not None:
            r=self.result;c=r['counts'];record=r['recording'];self.coverage.configure(text=f"{record['version']} | {r['coverage']} | {record['observed_ticks']} tick | "+self.t('Ortak / yeni geçiş / yeni durum','Shared / novel pair / new state')+f": {c['shared']} / {c['novel_pair']} / {c['new_state']} | "+self.t('Gözlenmeyen tür / yeni durum sayısı','Unobserved types / new states')+f": {len(r['absent'])} / {len(r['new_states'])} | SHA256 {record['source_sha256'][:16]} | model {r['model_sha256'][:16]}")
            for iid,e in items[self.offset:self.offset+self.PAGE]:
                loc=lambda p:f'{p[0]+1}:{p[1]}'
                edge=record['edges'][e['edge']] if iid.startswith('o') else None
                self.table.insert('','end',iid=iid,values=(self.labels[e['status']],self.code(e['source']),self.code(e['target']),e['reference_count'],e['observed_count'],loc(edge['first'][1]) if edge else '—',loc(edge['last'][1]) if edge else '—'))
        self.refresh()
    def selected(self):
        sel=self.table.selection();return int(sel[0][1:]) if self.result is not None and sel and sel[0].startswith('o') else None
    def refresh(self):
        busy=self.job is not None
        for b in self.controls:b.configure(state='disabled' if busy or (b in (self.run,self.save) and self.model is None) else 'normal')
        for b in self.nav.values():b.configure(state='normal' if not busy and self.selected() is not None else 'disabled')
    def navigate(self,which):
        row=self.selected()
        if self.job or row is None or self.wb.index is not self.index:return
        result,index=self.result,self.index
        self.launch(lambda stop:('location',(row,locate_observed(index,result,row,which,stop))))
    def apply_location(self,value):
        row,(page,tick,ch)=value
        if self.wb.index is not self.index or row!=self.selected():self.info.configure(text=self.t('Seçim değişti','Selection changed'));return False
        old=self.wb.page_no
        try:self.wb.page_no=page;self.wb.load_page()
        except (ValueError,OSError,KeyError,TypeError,IndexError) as e:self.wb.page_no=old;self.info.configure(text=str(e));return False
        self.wb.channel.set(ch);self.wb.cursors=[tick,tick];self.wb.draw();self.close();return True
    def close(self):
        self.stop.set()
        if self.timer is not None:self.win.after_cancel(self.timer);self.timer=None
        if self.job and self.job.is_alive():self.win.withdraw();self.timer=self.win.after(50,self.close);return
        if self.job:self.job.join();self.job=None
        self.win.destroy()
