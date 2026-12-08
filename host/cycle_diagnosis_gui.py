"""TR/EN machine cycle diagnosis; independent entry and modal-ready UI."""
import gc
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog
from cycle_diagnosis import config, scan, locate, GROUPS, TIMING
from session_index import SessionIndex
from pulse_search import ScanCancelled


class CycleApp:
    def __init__(self,root,language='TR',target=''):
        self.root=root;self.tr=language=='TR';self.result=None;self.source=None;self.wave=None;self.selected_id=None
        self.job=None;self.stop=threading.Event();self.messages=queue.Queue();self.timer=None
        root.title(self.t('Makine çevrim teşhisi','Machine cycle diagnosis'));root.geometry('1120x740')
        top=ttk.Frame(root,padding=8);top.pack(fill='x');self.target=tk.StringVar(root,target)
        ttk.Label(top,text=self.t('Kayıt','Recording')).pack(side='left');ttk.Entry(top,textvariable=self.target).pack(side='left',fill='x',expand=True)
        ttk.Button(top,text=self.t('Seç','Choose'),command=self.choose).pack(side='left')
        bar=ttk.Frame(root,padding=5);bar.pack(fill='x');self.channels=[tk.BooleanVar(root,i<2) for i in range(8)]
        for i,v in enumerate(self.channels):ttk.Checkbutton(bar,text=f'CH{i+1}',variable=v).pack(side='left')
        row=ttk.Frame(root,padding=5);row.pack(fill='x');self.sequence=tk.StringVar(root,'00 01 03');self.minimum=tk.StringVar(root,'4');self.maximum=tk.StringVar(root,'6')
        ttk.Label(row,text=self.t('Beklenen sıra (hex)','Expected sequence (hex)')).pack(side='left');ttk.Entry(row,textvariable=self.sequence,width=32).pack(side='left',fill='x',expand=True)
        for label,var in ((self.t('Min tick','Min ticks'),self.minimum),(self.t('Max tick','Max ticks'),self.maximum)):
            ttk.Label(row,text=label).pack(side='left');ttk.Entry(row,textvariable=var,width=8).pack(side='left')
        self.run=ttk.Button(row,text=self.t('İncele','Analyze'),command=self.start);self.run.pack(side='left',padx=5)
        ttk.Button(row,text=self.t('İptal','Cancel'),command=self.stop.set).pack(side='left')
        ttk.Label(root,text=self.t('İlk kod çevrim başlangıcıdır. Bir sonraki gözlenen giriş çevrimi kapatır. 1 tick = nominal 100 µs.','First code is the anchor. Next observed entry closes the cycle. 1 tick = nominal 100 µs.'),wraplength=1070).pack(fill='x',padx=8)
        self.summary=ttk.Label(root,wraplength=1070,padding=6);self.summary.pack(fill='x')
        self.groups=dict(zip(GROUPS,[self.t('Sıra uyumlu','Order match'),self.t('Sıra farklı','Order differs'),self.t('Başlangıç belirsiz','Unknown start'),self.t('Çevrim açık','Open cycle')]))
        self.timing=dict(zip(TIMING,[self.t('Kısa','Short'),self.t('Aralıkta','Within'),self.t('Uzun','Long'),self.t('Belirsiz','Unknown'),self.t('Açık, üstü','Open above')]))
        filterbar=ttk.Frame(root,padding=4);filterbar.pack(fill='x');self.group=tk.StringVar(root,self.groups['different'])
        combo=ttk.Combobox(filterbar,textvariable=self.group,values=tuple(self.groups.values()),state='readonly',width=22);combo.pack(side='left');combo.bind('<<ComboboxSelected>>',lambda e:self.render_rows())
        self.retained=ttk.Label(filterbar);self.retained.pack(side='left',padx=6)
        self.nav={}
        for key,tr,en in [('first','İlk örnek','First sample'),('last','Son örnek','Last sample'),('closing','Kapanış','Closing entry'),('mismatch','İlk sapma','First deviation')]:
            b=ttk.Button(filterbar,text=self.t(tr,en),command=lambda k=key:self.navigate(k));b.pack(side='left');self.nav[key]=b
        self.rows=self.table(root,('ticks','time','steps','first','last','closing','mismatch'),('Tick',self.t('Süre','Timing'),self.t('Adım','Steps'),self.t('İlk','First'),self.t('Son','Last'),self.t('Kapanış','Closing'),self.t('İlk sapma','First deviation')),5)
        self.rows.bind('<<TreeviewSelect>>',lambda e:self.changed())
        self.tabs=ttk.Notebook(root);self.tabs.pack(fill='both',expand=True,padx=8,pady=4)
        detail=ttk.Frame(self.tabs);wave=ttk.Frame(self.tabs);self.tabs.add(detail,text=self.t('Gözlenen adımlar','Observed steps'));self.tabs.add(wave,text=self.t('Dalga biçimi','Waveform'));self.wave_tab=wave
        self.detail=ttk.Label(detail,wraplength=1040);self.detail.pack(fill='x')
        self.steps=self.table(detail,('number','state','ticks','expected'),(self.t('Adım','Step'),self.t('Gözlenen hex','Observed hex'),'Tick',self.t('Beklenen hex','Expected hex')),5)
        self.canvas=tk.Canvas(wave,bg='#101827',height=225,highlightthickness=0);self.canvas.pack(fill='both',expand=True);self.canvas.bind('<Configure>',lambda e:self.draw())
        self.info=ttk.Label(root,wraplength=1070,padding=6);self.info.pack(fill='x');self.refresh()
        root.protocol('WM_DELETE_WINDOW',self.close);self.timer=root.after(40,self.poll)

    def t(self,tr,en):return tr if self.tr else en
    def table(self,parent,cols,labels,height):
        frame=ttk.Frame(parent);frame.pack(fill='both',expand=True,padx=4)
        table=ttk.Treeview(frame,columns=cols,show='headings',height=height,selectmode='browse')
        for k,v in zip(cols,labels):table.heading(k,text=v);table.column(k,width=145,minwidth=55)
        scroll=ttk.Scrollbar(frame,orient='vertical',command=table.yview);scroll.pack(side='right',fill='y');table.configure(yscrollcommand=scroll.set);table.pack(fill='both',expand=True)
        return table
    def choose(self):
        path=filedialog.askopenfilename(parent=self.root,filetypes=[('JSONL','*.jsonl'),('All','*')])
        if path:self.target.set(path)
    def start(self):
        if self.job:return
        try:
            settings=config(sum(1<<i for i,v in enumerate(self.channels) if v.get()),tuple(int(v,16) for v in self.sequence.get().split()),int(self.minimum.get()),int(self.maximum.get()))
            path=self.target.get()
            if not path:raise ValueError(self.t('Kayıt seçin','Choose recording'))
        except ValueError as exc:self.info.configure(text=str(exc));return
        self.clear_wave();self.launch(lambda stop:('result',(path,scan(SessionIndex(path),settings,cancelled=stop))))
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
            elif k=='result':self.source,self.result=v;self.render();self.info.configure(text=self.t('Tamamlandı','Completed'))
            elif k=='wave':
                request,wave=v
                if request==self.selected():self.wave=wave;self.tabs.select(self.wave_tab);self.draw();self.info.configure(text=self.t('Doğrulanan kayıt görüntüsü','Verified recording snapshot'))
                else:self.info.configure(text=self.t('Seçim değişti','Selection changed'))
            self.refresh()
        self.timer=self.root.after(40,self.poll)
    def category(self):return next(k for k,v in self.groups.items() if v==self.group.get())
    def selected(self):
        sel=self.rows.selection();return (self.category(),int(sel[0])) if self.result is not None and sel else None
    def selected_row(self):
        s=self.selected();return self.result['rows'][s[0]][s[1]] if s else None
    @staticmethod
    def pos(p):return '—' if p is None else f'{p[0]+1}:{p[1]}'
    def render(self):
        r=self.result;c=r['complete'];mask,seq,lo,hi=r['settings'];mean=c['sum']/c['n'] if c['n'] else None
        stats=f"{c['n']} | {c['min']} / {c['max']} / {mean:.2f}" if mean is not None else '0 | —'
        self.summary.configure(text=f"{r['version']} | {r['coverage']} | {r['observed_ticks']} tick | mask {mask:02X} | SHA256 {r['source_sha256'][:16]}\n"+self.t('Tam çevrim sayısı | min/max/ort. tick: ','Complete cycles | min/max/mean ticks: ')+stats+' | '+self.t('Süre sınırı','Timing bounds')+f' {lo}–{hi} tick\n'+' | '.join(f'{self.groups[k]}: {r["counts"][k]}' for k in GROUPS)+'\n'+' | '.join(f'{self.timing[k]}: {r["timing"][k]}' for k in TIMING))
        self.render_rows()
    def render_rows(self):
        self.clear_wave();self.selected_id=None;self.rows.delete(*self.rows.get_children());self.steps.delete(*self.steps.get_children());self.detail.configure(text='')
        if self.result is not None:
            k=self.category();rows=self.result['rows'][k];self.retained.configure(text=f'{len(rows)}/{self.result["counts"][k]}')
            for i,r in enumerate(rows):
                m=r['mismatch'];self.rows.insert('','end',iid=str(i),values=(('≥' if k in ('open','prefix') else '')+str(r['ticks']),self.timing[r['timing']],r['steps'],self.pos(r['first']),self.pos(r['last']),self.pos(r['closing']),self.pos(m['location'] if m else None)))
        self.refresh()
    def changed(self):
        s=self.selected()
        if s==self.selected_id:self.refresh();return
        self.selected_id=s;self.clear_wave();self.steps.delete(*self.steps.get_children());r=self.selected_row()
        if r:
            seq=self.result['settings'][1]
            for i,(state,ticks) in enumerate(r['preview']):
                expected=f'{seq[i]:02X}' if r['start_known'] and i<len(seq) else '—'
                self.steps.insert('','end',values=(i+1,f'{state:02X}',ticks,expected))
            m=r['mismatch'];text=self.t('Gözlenen adım sayısı','Observed step count')+f": {r['steps']} | "+self.t('Gösterilen','Shown')+f": {len(r['preview'])}"
            if m:text+=' | '+self.t('İlk sapma','First deviation')+f": {m['step']} ({m['expected']:02X} → {m['actual']:02X}) @ {self.pos(m['location'])}"
            self.detail.configure(text=text);self.tabs.select(0)
        else:self.detail.configure(text='')
        self.refresh()
    def refresh(self):
        self.run.configure(state='disabled' if self.job else 'normal');r=self.selected_row()
        for k,b in self.nav.items():b.configure(state='normal' if not self.job and r and r[k] is not None else 'disabled')
    def navigate(self,which):
        s=self.selected()
        if self.job or s is None:return
        self.clear_wave();path=self.source;r=self.result
        self.launch(lambda stop:('wave',(s,locate(SessionIndex(path),r,*s,which,stop))))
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
            c.create_line(*pts,fill='#fbbf24' if self.result['settings'][0]&(1<<i) else '#94a3b8',width=2)
        c.create_line(x(tick),16,x(tick),20+height,fill='#f87171',dash=(3,3));c.create_text(5,8,text=f'P{page+1} | tick {tick}',anchor='w',fill='white')
    def close(self):
        self.stop.set()
        if self.timer is not None:self.root.after_cancel(self.timer);self.timer=None
        if self.job and self.job.is_alive():self.root.withdraw();self.timer=self.root.after(40,self.close);return
        if self.job:self.job.join();self.job=None
        self.root.destroy()


if __name__=='__main__':
    import sys
    root=tk.Tk();CycleApp(root,'EN' if '--en' in sys.argv else 'TR');root.mainloop()
