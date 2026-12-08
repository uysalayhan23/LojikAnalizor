"""Standalone TR/EN dwell reference and observed waveform diagnosis."""
import gc
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog
from dwell_reference import build, diagnose, load, save, locate, STATUSES
from pulse_search import ScanCancelled
from session_index import SessionIndex


class DwellApp:
    def __init__(self,root,language='TR',target=''):
        self.root=root;self.tr=language=='TR';self.model=None;self.result=None;self.target_snapshot=None;self.wave=None
        self.job=None;self.stop=threading.Event();self.messages=queue.Queue();self.timer=None;self.selection=None
        root.title(self.t('Süre referansı ve sapma teşhisi','Dwell reference diagnosis'));root.geometry('1100x720')
        self.tabs=ttk.Notebook(root);self.tabs.pack(fill='both',expand=True)
        edit=ttk.Frame(self.tabs,padding=8);report=ttk.Frame(self.tabs,padding=8);self.report=report
        self.tabs.add(edit,text=self.t('Referans','Reference'));self.tabs.add(report,text=self.t('Teşhis','Diagnosis'))
        top=ttk.Frame(edit);top.pack(fill='x');self.name=tk.StringVar(root,self.t('Makine süreleri','Machine dwell'));self.minimum=tk.StringVar(root,'2')
        ttk.Label(top,text=self.t('Model adı','Model name')).pack(side='left');ttk.Entry(top,textvariable=self.name,width=24).pack(side='left')
        ttk.Label(top,text=self.t('Asgari örnek','Min samples')).pack(side='left');ttk.Entry(top,textvariable=self.minimum,width=5).pack(side='left')
        self.channels=[tk.BooleanVar(root,True) for _ in range(8)]
        for i,v in enumerate(self.channels):ttk.Checkbutton(top,text=f'CH{i+1}',variable=v).pack(side='left')
        self.refpath=tk.StringVar(root);self.target=tk.StringVar(root,target)
        for var,label in ((self.refpath,self.t('Referans kaydı','Reference recording')),(self.target,self.t('İncelenecek kayıt','Target recording'))):
            row=ttk.Frame(edit);row.pack(fill='x',pady=4);ttk.Label(row,text=label,width=22).pack(side='left');ttk.Entry(row,textvariable=var).pack(side='left',fill='x',expand=True)
            ttk.Button(row,text=self.t('Seç','Choose'),command=lambda v=var:self.choose(v)).pack(side='left')
        row=ttk.Frame(edit);row.pack(fill='x');self.controls=[]
        for attr,tr,en,cmd in [('create','Model oluştur','Build model',self.make),('open','Model yükle','Load model',self.load_model),('save','Model kaydet','Save model',self.save_model),('compare','Karşılaştır','Compare',self.start)]:
            b=ttk.Button(row,text=self.t(tr,en),command=cmd);b.pack(side='left',padx=3);setattr(self,attr,b);self.controls.append(b)
        self.ref_info=ttk.Label(edit,wraplength=1020,padding=4);self.ref_info.pack(fill='x')
        ttk.Label(edit,text=self.t('Tamamlanmış süreler: min / max / ortalama. Belirsiz süreler dağılıma katılmaz. Kod CH8…CH1.','Complete runs: min / max / mean. Censored runs excluded. Code CH8…CH1.'),wraplength=1020).pack(fill='x')
        self.reference=self.table(edit,('state','n','min','max','mean','censored','lower'),(self.t('Durum','State'),'N',self.t('Min tick','Min tick'),self.t('Max tick','Max tick'),self.t('Ort. tick','Mean ticks'),self.t('Belirsiz','Censored'),self.t('Alt sınır tick toplamı','Lower-bound ticks')))
        self.summary=ttk.Label(report,wraplength=1030,padding=5);self.summary.pack(fill='x')
        self.labels=dict(zip(STATUSES,[self.t('Kısa','Short'),self.t('Aralıkta','Within'),self.t('Uzun','Long'),self.t('Yeni durum','New state'),self.t('Yetersiz','Insufficient'),self.t('Belirsiz','Censored'),self.t('Belirsiz, üstü','Censored above')]))
        bar=ttk.Frame(report);bar.pack(fill='x');self.filter=tk.StringVar(root,self.labels['long']);box=ttk.Combobox(bar,textvariable=self.filter,values=tuple(self.labels.values()),state='readonly',width=22);box.pack(side='left');box.bind('<<ComboboxSelected>>',lambda e:self.render_rows())
        self.retained=ttk.Label(bar);self.retained.pack(side='left',padx=4)
        self.nav={}
        for k,tr,en in [('first','İlk örnek','First sample'),('last','Son örnek','Last sample')]:
            b=ttk.Button(bar,text=self.t(tr,en),command=lambda w=k:self.navigate(w));b.pack(side='left');self.nav[k]=b
        self.rows=self.table(report,('state','ticks','min','max','n','bounds','first','last','evidence'),(self.t('Durum','State'),'Tick','Min','Max','N',self.t('Belirsiz sınır','Unknown bound'),self.t('İlk','First'),self.t('Son','Last'),self.t('Referans kanıtı','Reference evidence')),height=6)
        self.rows.bind('<<TreeviewSelect>>',lambda e:self.changed())
        self.canvas=tk.Canvas(report,bg='#101827',height=215,highlightthickness=0);self.canvas.pack(fill='both',expand=True);self.canvas.bind('<Configure>',lambda e:self.draw())
        bottom=ttk.Frame(root,padding=6);bottom.pack(fill='x');ttk.Button(bottom,text=self.t('İptal','Cancel'),command=self.stop.set).pack(side='left');self.info=ttk.Label(bottom,wraplength=950);self.info.pack(side='left',padx=5)
        self.refresh();root.protocol('WM_DELETE_WINDOW',self.close);self.timer=root.after(40,self.poll)

    def t(self,tr,en):return tr if self.tr else en
    def table(self,parent,cols,labels,height=10):
        frame=ttk.Frame(parent);frame.pack(fill='both',expand=True)
        table=ttk.Treeview(frame,columns=cols,show='headings',height=height,selectmode='browse')
        for k,v in zip(cols,labels):table.heading(k,text=v);table.column(k,width=110,minwidth=55)
        scroll=ttk.Scrollbar(frame,orient='vertical',command=table.yview);scroll.pack(side='right',fill='y');table.configure(yscrollcommand=scroll.set);table.pack(fill='both',expand=True)
        return table
    def choose(self,var):
        path=filedialog.askopenfilename(parent=self.root,filetypes=[('JSONL','*.jsonl'),('All','*')])
        if path:var.set(path)
    def make(self):
        if self.job:return
        try:path=self.refpath.get();name=self.name.get();mask=sum(1<<i for i,v in enumerate(self.channels) if v.get());minimum=int(self.minimum.get())
        except ValueError as exc:self.info.configure(text=str(exc));return
        if not path or not mask:self.info.configure(text=self.t('Kayıt ve kanal seçin','Choose recording and channels'));return
        self.launch(lambda stop:('model',build(SessionIndex(path),name,mask,minimum,stop)))
    def set_model(self,m,origin):
        self.model=m;self.result=None;self.target_snapshot=None;self.name.set(m['name']);self.minimum.set(str(m['min_samples']))
        for i,v in enumerate(self.channels):v.set(bool(m['mask']&(1<<i)))
        self.reference.delete(*self.reference.get_children())
        for e in m['states']:
            self.reference.insert('','end',values=(self.code(e['state']),e['n'],self.fmt(e['min']),self.fmt(e['max']),f"{e['sum']/e['n']:.2f}" if e['n'] else '—',e['censored'],e['censored_ticks']))
        self.ref_info.configure(text=f"{m['name']} | {m['coverage']} | {m['observed_ticks']} tick | mask {m['mask']:02X} | SHA256 {m['source_sha256'][:16]} | "+(self.t('Kayıttan oluşturuldu','Built from recording') if origin=='built' else self.t('Yüklü model; özgün kayıt doğrulanmadı','Loaded model; original recording not verified')))
        self.summary.configure(text='');self.render_rows();self.refresh()
    def load_model(self):
        if self.job:return
        path=filedialog.askopenfilename(parent=self.root,filetypes=[('JSON','*.json')])
        if path:
            try:self.set_model(load(path),'loaded')
            except (OSError,ValueError) as exc:self.info.configure(text=str(exc))
    def save_model(self):
        if self.job or self.model is None:return
        path=filedialog.asksaveasfilename(parent=self.root,defaultextension='.json',filetypes=[('JSON','*.json')])
        if path:
            try:self.info.configure(text='SHA256 '+save(path,self.model))
            except (OSError,ValueError) as exc:self.info.configure(text=str(exc))
    def start(self):
        if self.job or self.model is None:return
        path=self.target.get();m=self.model
        if not path:self.info.configure(text=self.t('İncelenecek kaydı seçin','Choose target recording'));return
        self.clear_wave();self.launch(lambda stop:('result',(path,diagnose(SessionIndex(path),m,cancelled=stop))))
    def launch(self,fn):
        if self.job:return
        self.stop.clear();gc.collect();q,stop=self.messages,self.stop.is_set
        def work():
            try:q.put(fn(stop))
            except ScanCancelled:q.put(('cancel',None))
            except Exception as exc:q.put(('error',str(exc)))
        self.info.configure(text=self.t('İşleniyor…','Working…'));self.job=threading.Thread(target=work,daemon=True);self.job.start();self.refresh()
    def poll(self):
        self.timer=None
        while True:
            try:k,v=self.messages.get_nowait()
            except queue.Empty:break
            self.job.join();self.job=None
            if self.stop.is_set() or k=='cancel':self.info.configure(text=self.t('İptal edildi','Cancelled'))
            elif k=='error':self.info.configure(text=v)
            elif k=='model':self.set_model(v,'built');self.info.configure(text=self.t('Model hazır','Model ready'))
            elif k=='result':self.target_snapshot,self.result=v;self.render_result();self.info.configure(text=self.t('Karşılaştırma hazır','Comparison ready'))
            elif k=='wave':
                selection,wave=v
                if selection==self.selected():self.wave=wave;self.draw();self.info.configure(text=self.t('Doğrulanan kayıt görüntüsü','Verified recording snapshot'))
                else:self.info.configure(text=self.t('Seçim değişti','Selection changed'))
            self.refresh()
        self.timer=self.root.after(40,self.poll)
    def code(self,state):return ''.join(str((state>>i)&1) if self.model['mask']&(1<<i) else '—' for i in range(7,-1,-1))
    @staticmethod
    def fmt(value):return '—' if value is None else str(value)
    @staticmethod
    def pos(p):return f'{p[0]+1}:{p[1]}'
    def category(self):return next(k for k,v in self.labels.items() if v==self.filter.get())
    def render_result(self):
        r=self.result;self.summary.configure(text=f"{r['version']} | {r['coverage']} | {r['observed_ticks']} tick (100 µs) | SHA256 {r['source_sha256'][:16]} | model {r['model_sha256'][:16]}\n"+' | '.join(f'{self.labels[k]}: {r["counts"][k]}' for k in STATUSES)+'\n'+self.t('Süre aralığı gözlenen referanstır; fiziksel tolerans değildir. L/R: sol/sağ sınır bilinmiyor.','Observed reference, not a physical tolerance. L/R: unknown left/right bound.'))
        self.render_rows();self.tabs.select(self.report)
    def render_rows(self):
        self.clear_wave();self.rows.delete(*self.rows.get_children());k=self.category();self.selection=None
        if self.result is not None:
            rows=self.result['rows'][k]
            self.retained.configure(text=f'{len(rows)}/{self.result["counts"][k]}')
            for i,r in enumerate(rows):
                bounds=('L' if r['left'] else '')+('R' if r['right'] else '')
                self.rows.insert('','end',iid=str(i),values=(self.code(r['state']),('≥' if bounds else '')+str(r['ticks']),self.fmt(r['ref_min']),self.fmt(r['ref_max']),r['ref_n'],bounds or '—',self.pos(r['first']),self.pos(r['last']),self.labels.get(r['evidence'],self.t('Referans','Reference'))))
        else:self.retained.configure(text='')
        self.refresh()
    def selected(self):
        sel=self.rows.selection();return (self.category(),int(sel[0])) if self.result is not None and sel else None
    def changed(self):
        s=self.selected()
        if s!=self.selection:self.selection=s;self.clear_wave()
        self.refresh()
    def refresh(self):
        for b in self.controls:b.configure(state='disabled' if self.job or (b in (self.save,self.compare) and self.model is None) else 'normal')
        for b in self.nav.values():b.configure(state='normal' if not self.job and self.selected() is not None else 'disabled')
    def navigate(self,which):
        selection=self.selected()
        if self.job or selection is None:return
        self.clear_wave();path=self.target_snapshot;r=self.result
        self.launch(lambda stop:('wave',(selection,locate(SessionIndex(path),r,*selection,which,stop))))
    def clear_wave(self):self.wave=None;self.draw()
    def draw(self):
        c=self.canvas;c.delete('all')
        if self.wave is None:return
        page,tick,segments=self.wave;lo,hi=segments[0][0],segments[-1][1];width=max(1,c.winfo_width()-75);height=max(8,c.winfo_height()-25);row=height/8
        x=lambda t:60+(t-lo)*width/(hi-lo)
        for i in range(8):
            y=20+i*row;c.create_text(5,y+row/2,text=f'CH{i+1}',anchor='w',fill='white');pts=[]
            for a,b,state in segments:
                yy=y+row*(.2 if state&(1<<i) else .8)
                if pts:pts.extend((x(a),pts[-1]))
                pts.extend((x(a),yy,x(b),yy))
            c.create_line(*pts,fill='#fbbf24' if self.result['model']['mask']&(1<<i) else '#94a3b8',width=2)
        c.create_line(x(tick),16,x(tick),20+height,fill='#f87171',dash=(3,3));c.create_text(5,8,text=f'P{page+1} | tick {tick}',anchor='w',fill='white')
    def close(self):
        self.stop.set()
        if self.timer is not None:self.root.after_cancel(self.timer);self.timer=None
        if self.job and self.job.is_alive():self.root.withdraw();self.timer=self.root.after(40,self.close);return
        if self.job:self.job.join();self.job=None
        self.root.destroy()


if __name__=='__main__':
    import sys
    root=tk.Tk();DwellApp(root,'EN' if '--en' in sys.argv else 'TR');root.mainloop()
