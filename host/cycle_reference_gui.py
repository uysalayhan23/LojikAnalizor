"""TR/EN reference-cycle learning and recorded waveform evidence."""
import gc
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog
from cycle_reference import learn, diagnose, load, save, locate, CATEGORIES
from session_index import SessionIndex
from pulse_search import ScanCancelled


def open_cycle_reference(wb):
    if wb.worker or wb.index is None:return
    parent=wb.window;previous=parent.grab_current();child=tk.Toplevel(parent);child.transient(parent)
    try:
        ReferenceApp(child,'TR' if wb.tr else 'EN',str(wb.index.path));child.grab_set();parent.wait_window(child)
    finally:
        if child.winfo_exists():child.destroy()
        if previous is not None and previous.winfo_exists():previous.grab_set()


class ReferenceApp:
    def __init__(self,root,language='TR',target=''):
        self.root=root;self.tr=language=='TR';self.model=self.result=self.path=self.wave=self.job=None
        self.stop=threading.Event();self.messages=queue.Queue();self.timer=None;self.selected_id=None
        root.title(self.t('Referans çevrim öğrenme','Cycle reference learning'));root.geometry('1100x720')
        self.tabs=ttk.Notebook(root);self.tabs.pack(fill='both',expand=True);edit=ttk.Frame(self.tabs,padding=8);report=ttk.Frame(self.tabs,padding=8);self.report=report
        self.tabs.add(edit,text=self.t('Referans','Reference'));self.tabs.add(report,text=self.t('Teşhis','Diagnosis'))
        bar=ttk.Frame(edit);bar.pack(fill='x');self.name=tk.StringVar(root,'Cycle');self.anchor=tk.StringVar(root,'00');self.minimum=tk.StringVar(root,'2')
        for label,var,width in ((self.t('Model adı','Model name'),self.name,22),(self.t('Başlangıç hex','Anchor hex'),self.anchor,5),(self.t('Asgari örnek','Min samples'),self.minimum,5)):
            ttk.Label(bar,text=label).pack(side='left');ttk.Entry(bar,textvariable=var,width=width).pack(side='left')
        self.channels=[tk.BooleanVar(root,i<2) for i in range(8)]
        bar=ttk.Frame(edit);bar.pack(fill='x')
        for i,v in enumerate(self.channels):ttk.Checkbutton(bar,text=f'CH{i+1}',variable=v).pack(side='left')
        self.reference=tk.StringVar(root);self.target=tk.StringVar(root,target)
        for label,var in ((self.t('Referans kaydı','Reference recording'),self.reference),(self.t('Hedef kayıt','Target recording'),self.target)):
            bar=ttk.Frame(edit);bar.pack(fill='x',pady=3);ttk.Label(bar,text=label,width=20).pack(side='left');ttk.Entry(bar,textvariable=var).pack(side='left',fill='x',expand=True);ttk.Button(bar,text=self.t('Seç','Choose'),command=lambda v=var:self.choose(v)).pack(side='left')
        bar=ttk.Frame(edit);bar.pack(fill='x');self.controls=[]
        for key,tr,en,fn in [('learn','Öğren','Learn',self.learn),('load','Yükle','Load',self.load_model),('save','Kaydet','Save',self.save_model),('compare','Karşılaştır','Compare',self.compare)]:
            b=ttk.Button(bar,text=self.t(tr,en),command=fn);b.pack(side='left',padx=3);setattr(self,key+'_button',b);self.controls.append(b)
        self.model_info=ttk.Label(edit,wraplength=1030,padding=5);self.model_info.pack(fill='x')
        self.variants=self.table(edit,('sequence','n','min','max','mean','quality'),(self.t('Sıra (hex)','Sequence (hex)'),'N','Min tick','Max tick',self.t('Ort. tick','Mean ticks'),self.t('Kanıt','Evidence')),8)
        self.summary=ttk.Label(report,wraplength=1030,padding=5);self.summary.pack(fill='x')
        self.labels=dict(zip(CATEGORIES+('unobserved',),[self.t('Aralıkta','Within'),self.t('Kısa','Short'),self.t('Uzun','Long'),self.t('Yetersiz','Insufficient'),self.t('Yeni sıra','Novel sequence'),self.t('Adım sınırı','Step limit'),self.t('Başlangıç belirsiz','Unknown start'),self.t('Açık çevrim','Open cycle'),self.t('Gözlenmedi','Not observed')]))
        bar=ttk.Frame(report);bar.pack(fill='x');self.filter=tk.StringVar(root,self.labels['long']);box=ttk.Combobox(bar,textvariable=self.filter,values=tuple(self.labels.values()),state='readonly');box.pack(side='left');box.bind('<<ComboboxSelected>>',lambda e:self.render_rows())
        self.retained=ttk.Label(bar);self.retained.pack(side='left',padx=6);self.nav={}
        for key,tr,en in [('first','İlk örnek','First sample'),('last','Son örnek','Last sample'),('closing','Kapanış','Closing entry')]:
            b=ttk.Button(bar,text=self.t(tr,en),command=lambda k=key:self.navigate(k));b.pack(side='left');self.nav[key]=b
        self.rows=self.table(report,('sequence','ticks','n','range','first','last','closing'),(self.t('Sıra (hex)','Sequence (hex)'),'Tick','N',self.t('Referans tick','Reference ticks'),self.t('İlk','First'),self.t('Son','Last'),self.t('Kapanış','Closing')),5)
        self.rows.bind('<<TreeviewSelect>>',lambda e:self.selection_changed());self.canvas=tk.Canvas(report,bg='#101827',height=230);self.canvas.pack(fill='both',expand=True);self.canvas.bind('<Configure>',lambda e:self.draw())
        bottom=ttk.Frame(root);bottom.pack(fill='x');ttk.Button(bottom,text=self.t('İptal','Cancel'),command=self.stop.set).pack(side='left');self.info=ttk.Label(bottom,wraplength=960);self.info.pack(side='left',padx=5)
        self.refresh();root.protocol('WM_DELETE_WINDOW',self.close);self.timer=root.after(40,self.poll)

    def t(self,tr,en):return tr if self.tr else en
    def table(self,parent,cols,labels,height):
        frame=ttk.Frame(parent);frame.pack(fill='both',expand=True)
        table=ttk.Treeview(frame,columns=cols,show='headings',height=height,selectmode='browse')
        for k,label in zip(cols,labels):table.heading(k,text=label);table.column(k,width=270 if k=='sequence' else 110,minwidth=45)
        scroll=ttk.Scrollbar(frame,orient='vertical',command=table.yview);scroll.pack(side='right',fill='y');table.configure(yscrollcommand=scroll.set);table.pack(fill='both',expand=True);return table
    def choose(self,var):
        p=filedialog.askopenfilename(parent=self.root,filetypes=[('JSONL','*.jsonl'),('All','*')])
        if p:var.set(p)
    def learn(self):
        if self.job:return
        try:
            path=self.reference.get();name=self.name.get();mask=sum(1<<i for i,v in enumerate(self.channels) if v.get());anchor=int(self.anchor.get(),16);minimum=int(self.minimum.get())
            if not path:raise ValueError(self.t('Referans seçin','Choose reference'))
        except ValueError as e:self.info.configure(text=str(e));return
        self.launch(lambda stop:('model',learn(SessionIndex(path),name,mask,anchor,minimum,stop)))
    def set_model(self,m,origin):
        self.model=m;self.result=self.path=None;self.name.set(m['name']);self.anchor.set(f"{m['anchor']:02X}");self.minimum.set(str(m['min_samples']))
        for i,v in enumerate(self.channels):v.set(bool(m['mask']&(1<<i)))
        self.variants.delete(*self.variants.get_children())
        for e in m['variants']:self.variants.insert('','end',values=(self.sequence(e['sequence']),e['n'],e['min'],e['max'],f"{e['sum']/e['n']:.2f}",self.t('Yeterli','Enough') if e['n']>=m['min_samples'] else self.labels['insufficient']))
        excluded=' | '.join(f'{self.labels[k]}: {v[0]}' for k,v in m['excluded'].items());self.model_info.configure(text=f"{m['name']} | mask {m['mask']:02X} | {m['coverage']} | SHA256 {m['source_sha256'][:16]} | {excluded}\n"+(self.t('Kayıttan öğrenildi','Learned from recording') if origin=='built' else self.t('Yüklü model; özgün kayıt doğrulanmadı','Loaded model; original recording not verified')))
        self.summary.configure(text='');self.render_rows()
    def load_model(self):
        if self.job:return
        p=filedialog.askopenfilename(parent=self.root,filetypes=[('JSON','*.json')])
        if p:
            try:self.set_model(load(p),'loaded')
            except (OSError,ValueError) as e:self.info.configure(text=str(e))
    def save_model(self):
        if self.job or not self.model:return
        p=filedialog.asksaveasfilename(parent=self.root,defaultextension='.json')
        if p:
            try:self.info.configure(text='SHA256 '+save(p,self.model))
            except (OSError,ValueError) as e:self.info.configure(text=str(e))
    def compare(self):
        if self.job or not self.model:return
        p=self.target.get();m=self.model
        if not p:self.info.configure(text=self.t('Hedef seçin','Choose target'));return
        self.clear_wave();self.launch(lambda stop:('result',(p,diagnose(SessionIndex(p),m,cancelled=stop))))
    def launch(self,fn):
        if self.job:return
        self.stop.clear();gc.collect();q,stop=self.messages,self.stop.is_set
        def work():
            try:q.put(fn(stop))
            except ScanCancelled:q.put(('cancel',None))
            except Exception as e:q.put(('error',str(e)))
        self.job=threading.Thread(target=work,daemon=True);self.job.start();self.info.configure(text=self.t('İşleniyor…','Working…'));self.refresh()
    def poll(self):
        self.timer=None
        while True:
            try:k,v=self.messages.get_nowait()
            except queue.Empty:break
            self.job.join();self.job=None
            if self.stop.is_set() or k=='cancel':self.info.configure(text=self.t('İptal edildi','Cancelled'))
            elif k=='error':self.info.configure(text=v)
            elif k=='model':self.set_model(v,'built');self.info.configure(text=self.t('Model hazır','Model ready'))
            elif k=='result':self.path,self.result=v;self.render();self.info.configure(text=self.t('Teşhis hazır','Diagnosis ready'))
            elif k=='wave':
                request,wave=v
                if request==self.selected():self.wave=wave;self.draw();self.info.configure(text=self.t('Doğrulanan kayıt görüntüsü','Verified recording snapshot'))
                else:self.info.configure(text=self.t('Seçim değişti','Selection changed'))
            self.refresh()
        self.timer=self.root.after(40,self.poll)
    @staticmethod
    def sequence(seq):return ' '.join(f'{s:02X}' for s in seq)
    @staticmethod
    def pos(p):return '—' if p is None else f'{p[0]+1}:{p[1]}'
    def category(self):return next(k for k,v in self.labels.items() if v==self.filter.get())
    def render(self):
        r=self.result;self.summary.configure(text=f"{r['coverage']} | {r['observed_ticks']} tick (100 µs) | SHA256 {r['source_sha256'][:16]} | model {r['model_sha256'][:16]}\n"+' | '.join(f'{self.labels[k]}: {r["counts"][k]}' for k in CATEGORIES)+f" | {self.labels['unobserved']}: {len(r['unobserved'])}\n"+self.t('Gözlenen referans, fiziksel tolerans değildir.','Observed reference, not a physical tolerance.'));self.render_rows();self.tabs.select(self.report)
    def render_rows(self):
        self.clear_wave();self.selected_id=None;self.rows.delete(*self.rows.get_children());self.retained.configure(text='')
        if self.result:
            k=self.category();rs=self.result['unobserved'] if k=='unobserved' else self.result['rows'][k];n=len(rs) if k=='unobserved' else self.result['counts'][k];self.retained.configure(text=f'{len(rs)}/{n}')
            for i,r in enumerate(rs):
                ref=r if k=='unobserved' else r['reference'];duration='—' if k=='unobserved' else ('≥' if r['kind']!='complete' else '')+str(r['ticks']);seq=self.sequence(r['sequence'])+(' …' if r.get('steps',0)>len(r['sequence']) else '')
                self.rows.insert('','end',iid=str(i),values=(seq,duration,ref['n'] if ref else 0,f"{ref['min']}–{ref['max']}" if ref else '—',self.pos(r.get('first')),self.pos(r.get('last')),self.pos(r.get('closing'))))
        self.refresh()
    def selected(self):
        sel=self.rows.selection();return (self.category(),int(sel[0])) if self.result and sel and self.category()!='unobserved' else None
    def selection_changed(self):
        s=self.selected()
        if s!=self.selected_id:self.selected_id=s;self.clear_wave()
        self.refresh()
    def refresh(self):
        for b in self.controls:b.configure(state='disabled' if self.job or (b in (self.save_button,self.compare_button) and self.model is None) else 'normal')
        s=self.selected();r=self.result['rows'][s[0]][s[1]] if s else None
        for k,b in self.nav.items():b.configure(state='normal' if not self.job and r and r[k] is not None else 'disabled')
    def navigate(self,which):
        s=self.selected()
        if self.job or s is None:return
        self.clear_wave();p,r=self.path,self.result;self.launch(lambda stop:('wave',(s,locate(SessionIndex(p),r,*s,which,stop))))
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
    root=tk.Tk();ReferenceApp(root,'EN' if '--en' in sys.argv else 'TR');root.mainloop()
