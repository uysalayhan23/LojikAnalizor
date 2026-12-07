"""Standalone TR/EN profile editor and verified A/B recording viewer."""
import gc
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog
from rule_profile import profile, load, save, compare_files
from multi_rule import locate
from session_index import SessionIndex
from pulse_search import ScanCancelled, fingerprint


def open_profile_tool(wb):
    if wb.worker or not wb.index:return
    win=tk.Toplevel(wb.window);win.transient(wb.window)
    panel=ProfileApp(win,'TR' if wb.tr else 'EN')
    panel.files[0].set(str(wb.index.path))
    win.grab_set();wb.window.wait_window(win);wb.window.grab_set()


class ProfileApp:
    def __init__(self, root, language='TR'):
        self.root=root;self.tr=language=='TR';self.job=None;self.result=None;self.paths=None;self.detail_key=None
        self.stop=threading.Event();self.messages=queue.Queue();self.timer=None;self.closing=False
        root.title(self.t('Makine teşhis profilleri','Machine diagnosis profiles'));root.geometry('1100x720')
        self.tabs=ttk.Notebook(root);self.tabs.pack(fill='both',expand=True)
        edit=ttk.Frame(self.tabs,padding=8);report=ttk.Frame(self.tabs,padding=8);self.report=report
        self.tabs.add(edit,text=self.t('Profil','Profile'));self.tabs.add(report,text=self.t('Karşılaştırma','Comparison'))
        bar=ttk.Frame(edit);bar.pack(fill='x');self.name=tk.StringVar(root,'Makine' if self.tr else 'Machine');self.count=tk.StringVar(root,'2')
        ttk.Label(bar,text=self.t('Profil adı','Profile name')).pack(side='left');ttk.Entry(bar,textvariable=self.name,width=32).pack(side='left')
        count=ttk.Combobox(bar,textvariable=self.count,values=tuple(range(1,17)),state='readonly',width=4);count.pack(side='left');count.bind('<<ComboboxSelected>>',lambda e:self.resize())
        self.open=ttk.Button(bar,text=self.t('Profil yükle','Load profile'),command=self.open_profile);self.open.pack(side='left')
        self.save=ttk.Button(bar,text=self.t('Profil kaydet','Save profile'),command=self.save_profile);self.save.pack(side='left')
        ttk.Label(edit,text=self.t('Sekiz karakter: CH1–8 için 0, 1 veya - (önemsiz). Süre nominal tick (100 µs).','Eight characters: 0, 1 or - (ignore) for CH1–8. Duration in nominal ticks (100 µs).')).pack(fill='x',pady=5)
        holder=ttk.Frame(edit);holder.pack(fill='both',expand=True)
        self.rule_canvas=tk.Canvas(holder,height=250,highlightthickness=0);self.rule_canvas.pack(side='left',fill='both',expand=True)
        scroll=ttk.Scrollbar(holder,orient='vertical',command=self.rule_canvas.yview);scroll.pack(side='right',fill='y');self.rule_canvas.configure(yscrollcommand=scroll.set)
        grid=ttk.Frame(self.rule_canvas);self.rule_canvas.create_window((0,0),window=grid,anchor='nw')
        grid.bind('<Configure>',lambda e:self.rule_canvas.configure(scrollregion=self.rule_canvas.bbox('all')))
        self.vars=[];self.widgets=[]
        for j,label in enumerate((self.t('Kural adı','Rule name'),'CH1–8',self.t('Asgari tick','Min ticks'))):ttk.Label(grid,text=label).grid(row=0,column=j)
        for i in range(16):
            v=(tk.StringVar(root,f'R{i+1}'),tk.StringVar(root,'11------' if i==0 else '-10-----'),tk.StringVar(root,'3'))
            self.vars.append(v);row=[ttk.Entry(grid,textvariable=x,width=w) for x,w in zip(v,(36,18,12))];self.widgets.append(row)
            for j,w in enumerate(row):w.grid(row=i+1,column=j,padx=3,pady=1)
        self.resize();self.files=[tk.StringVar(root),tk.StringVar(root)]
        for i,var in enumerate(self.files):
            bar=ttk.Frame(edit);bar.pack(fill='x',pady=3);ttk.Label(bar,text='AB'[i]).pack(side='left');ttk.Entry(bar,textvariable=var).pack(side='left',fill='x',expand=True)
            ttk.Button(bar,text=self.t('Kayıt seç','Choose recording'),command=lambda n=i:self.choose(n)).pack(side='left')
        self.coverage=ttk.Label(report,wraplength=1050);self.coverage.pack(fill='x')
        summary_frame=ttk.Frame(report);summary_frame.pack(fill='x')
        self.table=ttk.Treeview(summary_frame,columns=('rule','a','b','ca','cb','fa','fb','delta'),show='headings',height=5,selectmode='browse')
        for key,label in zip(self.table['columns'],(self.t('Kural','Rule'),self.t('A sonucu','A outcome'),self.t('B sonucu','B outcome'),'A Q/S/C','B Q/S/C','A %','B %','B−A pp')):self.table.heading(key,text=label);self.table.column(key,width=120)
        self.table.pack(side='left',fill='both',expand=True);self.table.bind('<<TreeviewSelect>>',lambda e:self.details())
        scrollbar=ttk.Scrollbar(summary_frame,orient='vertical',command=self.table.yview);scrollbar.pack(side='right',fill='y');self.table.configure(yscrollcommand=scrollbar.set)
        controls=ttk.Frame(report);controls.pack(fill='x');self.side=tk.StringVar(root,'A');s=ttk.Combobox(controls,textvariable=self.side,values=('A','B'),state='readonly',width=4);s.pack(side='left');s.bind('<<ComboboxSelected>>',lambda e:self.details())
        detail_frame=ttk.Frame(report);detail_frame.pack(fill='x')
        self.rows=ttk.Treeview(detail_frame,columns=('status','first','proof','last','exit','ticks'),show='headings',height=5,selectmode='browse')
        for key,label in zip(self.rows['columns'],(self.t('Durum','Status'),self.t('İlk','First'),self.t('Eşik','Threshold'),self.t('Son','Last'),self.t('Çıkış','Exit'),'Tick')):self.rows.heading(key,text=label);self.rows.column(key,width=145)
        self.rows.pack(side='left',fill='both',expand=True);self.rows.bind('<<TreeviewSelect>>',lambda e:self.refresh())
        scrollbar=ttk.Scrollbar(detail_frame,orient='vertical',command=self.rows.yview);scrollbar.pack(side='right',fill='y');self.rows.configure(yscrollcommand=scrollbar.set)
        self.buttons={}
        for key,tr,en in [('first','İlk','First'),('proof','Eşik','Threshold'),('last','Son','Last'),('exit','Çıkış','Exit')]:
            b=ttk.Button(controls,text=self.t(tr,en),command=lambda k=key:self.navigate(k),state='disabled');b.pack(side='left');self.buttons[key]=b
        ttk.Label(report,text=self.t('Q/S/C: eşik gözlendi / kısa / sınırı belirsiz. Dalga biçimi yalnız doğrulanan kayıt anlık görüntüsüdür.','Q/S/C: threshold observed / short / censored. Waveform is a verified recording snapshot only.')).pack(fill='x')
        self.canvas=tk.Canvas(report,bg='#101827',height=210,highlightthickness=0);self.canvas.pack(fill='both',expand=True);self.wave=None;self.canvas.bind('<Configure>',lambda e:self.draw())
        bar=ttk.Frame(root,padding=8);bar.pack(fill='x');self.run=ttk.Button(bar,text=self.t('A/B karşılaştır','Compare A/B'),command=self.start);self.run.pack(side='left');ttk.Button(bar,text=self.t('İptal','Cancel'),command=self.stop.set).pack(side='left');self.info=ttk.Label(bar,wraplength=800);self.info.pack(side='left',padx=8)
        root.protocol('WM_DELETE_WINDOW',self.close);self.timer=root.after(50,self.poll)

    def t(self,tr,en):return tr if self.tr else en
    def resize(self):
        for i,row in enumerate(self.widgets):
            for w in row:
                if i<int(self.count.get()):w.grid()
                else:w.grid_remove()
    def value(self):
        rules=[]
        for name,levels,minimum in self.vars[:int(self.count.get())]:
            rules.append((name.get(),tuple({'-':None,'0':0,'1':1}[c] for c in levels.get()),int(minimum.get())))
        return profile(self.name.get(),rules)
    def apply(self,value):
        name,rules=profile(*value);self.name.set(name);self.count.set(str(len(rules)))
        for v,(n,lv,m) in zip(self.vars,rules):v[0].set(n);v[1].set(''.join('-' if x is None else str(x) for x in lv));v[2].set(str(m))
        self.resize()
    def open_profile(self):
        if self.job:return
        p=filedialog.askopenfilename(parent=self.root,filetypes=[('JSON','*.json')])
        if p:
            try:self.apply(load(p));self.info.configure(text=self.t('Profil yüklendi','Profile loaded'))
            except (ValueError,OSError) as e:self.info.configure(text=str(e))
    def save_profile(self):
        if self.job:return
        try:value=self.value()
        except (ValueError,KeyError) as e:self.info.configure(text=str(e));return
        p=filedialog.asksaveasfilename(parent=self.root,defaultextension='.json',filetypes=[('JSON','*.json')])
        if p:
            try:self.info.configure(text='SHA256 '+save(p,value))
            except (ValueError,OSError) as e:self.info.configure(text=str(e))
    def choose(self,n):
        p=filedialog.askopenfilename(parent=self.root,filetypes=[('JSONL','*.jsonl'),('All','*')])
        if p:self.files[n].set(p)
    def launch(self,fn):
        if self.job:return
        self.stop.clear();gc.collect();q,stop=self.messages,self.stop.is_set
        def work():
            try:q.put(fn(stop))
            except ScanCancelled:q.put(('cancel',None))
            except Exception as e:q.put(('error',str(e)))
        self.job=threading.Thread(target=work,daemon=True);self.job.start();self.refresh()
    def start(self):
        if self.job:return
        try:value=self.value();paths=tuple(v.get() for v in self.files)
        except (ValueError,KeyError) as e:self.info.configure(text=str(e));return
        if not all(paths):self.info.configure(text=self.t('İki kayıt seçin','Choose two recordings'));return
        self.wave=None;self.draw();self.info.configure(text=self.t('İnceleniyor…','Scanning…'));q=self.messages
        def work(stop):
            last=None
            def progress(side,done,total,count):
                nonlocal last
                p=(side,100*done//max(1,total))
                if p!=last:last=p;q.put(('progress',f'{side} {done}/{total}'))
            return 'result',(paths,compare_files(*paths,value,stop,progress))
        self.launch(work)
    def poll(self):
        self.timer=None
        while True:
            try:k,v=self.messages.get_nowait()
            except queue.Empty:break
            if k=='progress':self.info.configure(text=v);continue
            self.job.join();self.job=None
            if self.stop.is_set() or k=='cancel':self.info.configure(text=self.t('İptal edildi','Cancelled'))
            elif k=='error':self.info.configure(text=v)
            elif k=='result':self.paths,self.result=v;self.render();self.info.configure(text=self.t('Tamamlandı','Completed'))
            elif k=='wave':
                request,wave=v
                if request==(self.side.get(),self.selected()):
                    self.wave=wave;self.draw();self.info.configure(text=self.t('Konum doğrulandı','Location verified'))
                else:self.info.configure(text=self.t('Seçim değişti','Selection changed'))
            self.refresh()
        self.timer=self.root.after(50,self.poll)
    def render(self):
        r=self.result;self.detail_key=None;self.wave=None;self.draw();self.table.delete(*self.table.get_children())
        def coverage(s):
            a=r[s];flags=(' LA02 BLOCK GAP' if a['discontinuous'] else ' INCOMPLETE' if a['terminal'] is None else '')+(' LOST' if a['observed_terminal']==5 else '')+(' PREFIX' if a['prefix_error'] else '')
            return f'{s}: {a["observed_ticks"]}/{a["union_ticks"]}/{a["overlap_ticks"]} tick | {a["version"]}{flags} | SHA256 {a["source_sha256"][:16]}'
        self.coverage.configure(text=f'{r["profile"][0]} | SHA256 {r["profile_sha256"][:16]}\n'+self.t('Gözlenen/birleşim/örtüşme (ham seviyeler)','Observed/union/overlap (raw levels)')+'\n'+coverage('a')+'\n'+coverage('b'))
        fmt=lambda v:'—' if v is None else f'{100*v:.2f}'
        counts=lambda v:'/'.join(str(v[k]) for k in ('qualified','short','censored'))
        names={'observed_threshold':self.t('Eşik gözlendi','Threshold observed'),'uncertain':self.t('Belirsiz','Uncertain'),'below_threshold':self.t('Eşik altı','Below threshold'),'not_observed':self.t('Gözlenmedi','Not observed'),'no_observation':self.t('Gözlem yok','No observation')}
        for i,x in enumerate(r['rules']):self.table.insert('','end',iid=str(i),values=(x['name'],names[x['a_outcome']],names[x['b_outcome']],counts(x['a_counts']),counts(x['b_counts']),fmt(x['a_fraction']),fmt(x['b_fraction']),fmt(x['delta_fraction'])))
        self.table.selection_set('0');self.details();self.tabs.select(self.report)
    def details(self):
        sel=self.table.selection();key=(self.side.get(),int(sel[0])) if self.result and sel else None
        if key==self.detail_key:self.refresh();return
        self.wave=None;self.draw();self.detail_key=key;self.rows.delete(*self.rows.get_children())
        if key is not None:
            e=self.result[self.side.get().lower()]['rules'][int(sel[0])]
            loc=lambda v:'—' if v is None else f'{v[0]+1}:{v[1]}'
            names={'qualified':self.t('Eşik gözlendi','Threshold observed'),'short':self.t('Kısa','Short'),'censored':self.t('Belirsiz','Censored')}
            for i,r in enumerate(e['rows']):self.rows.insert('','end',iid=str(i),values=(names[r['status']],*(loc(r[k]) for k in ('first','proof','last','exit')),r['ticks']))
        self.refresh()
    def selected(self):
        a,b=self.table.selection(),self.rows.selection()
        return (int(a[0]),int(b[0])) if self.result and a and b and self.detail_key==(self.side.get(),int(a[0])) else None
    def refresh(self):
        sel=self.selected();r=self.result[self.side.get().lower()]['rules'][sel[0]]['rows'][sel[1]] if sel else None
        for k,b in self.buttons.items():b.configure(state='normal' if self.job is None and r and r[k] is not None else 'disabled')
        for b in (self.run,self.open,self.save):b.configure(state='disabled' if self.job else 'normal')
    def navigate(self,key):
        sel=self.selected()
        if self.job or not sel:return
        self.wave=None;self.draw();side=self.side.get();snapshot=self.result[side.lower()];path=self.paths['AB'.index(side)];self.info.configure(text=self.t('Konum doğrulanıyor…','Verifying location…'))
        def work(stop):
            idx=SessionIndex(path);p,t,ch=locate(idx,snapshot,*sel,key,stop);segments=idx.page(p)
            if fingerprint(idx,stop)!=snapshot['source_sha256']:raise ValueError('Recording differs from snapshot')
            return 'wave',((side,sel),(side,p,t,ch,segments))
        self.launch(work)
    def draw(self):
        c=self.canvas;c.delete('all')
        if not self.wave:return
        side,p,t,ch,segments=self.wave;lo,hi=segments[0][0],segments[-1][1];w=max(1,c.winfo_width()-75);h=max(1,c.winfo_height()-25);row=h/8
        x=lambda tick:60+(tick-lo)*w/(hi-lo)
        for i in range(8):
            y=20+i*row;c.create_text(5,y+row/2,text=f'CH{i+1}',anchor='w',fill='white');pts=[]
            for a,b,state in segments:
                yy=y+row*(.2 if state&(1<<i) else .8)
                if pts:pts.extend((x(a),pts[-1]))
                pts.extend((x(a),yy,x(b),yy))
            c.create_line(*pts,fill='#fbbf24' if i+1==ch else '#60a5fa',width=2)
        c.create_line(x(t),16,x(t),20+h,fill='#f87171',dash=(3,3));c.create_text(5,8,text=f'{side} | P{p+1} | tick {t}',anchor='w',fill='white')
    def close(self):
        self.stop.set()
        if self.timer is not None:self.root.after_cancel(self.timer);self.timer=None
        if self.job and self.job.is_alive():self.root.withdraw();self.timer=self.root.after(50,self.close);return
        if self.job:self.job.join();self.job=None
        self.root.destroy()


if __name__=='__main__':
    import sys
    root=tk.Tk();ProfileApp(root,'EN' if '--en' in sys.argv else 'TR');root.mainloop()
