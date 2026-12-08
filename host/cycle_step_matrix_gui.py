"""TR/EN common-scale heat map with real observed-location navigation."""
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog
from pathlib import Path
from cycle_reference_gui import ReferenceApp
from session_index import SessionIndex
import cycle_step_burden as burden
import cycle_step_matrix as matrix


class MatrixApp(ReferenceApp):
    def __init__(self,root,language,evidence,paths,snapshot):
        self.root=root;self.tr=language=='TR';self.evidence=evidence;self.path=tuple(paths);self.result=snapshot
        self.wave=self.job=self.timer=self.sel=None;self.stop=threading.Event();self.messages=queue.Queue();self.items={}
        root.title(self.t('Karşılaştırmalı adım matrisi','Comparative step matrix'));root.geometry('1180x760')
        bar=ttk.Frame(root,padding=6);bar.pack(fill='x')
        self.metric=ttk.Combobox(bar,state='readonly',width=24,values=(self.t('µs / eşleşen çevrim','µs / matched cycle'),self.t('Toplam fazla µs','Total excess µs'),self.t('Kayıt içi pay %','Within-record share %')));self.metric.current(0);self.metric.pack(side='left');self.metric.bind('<<ComboboxSelected>>',lambda e:self.plot())
        self.critical_button=ttk.Button(bar,text=self.t('En yüksek katkıya git','Go to highest contribution'),command=self.go_critical);self.critical_button.pack(side='left',padx=6)
        self.export_button=ttk.Button(bar,text=self.t('Özet CSV kaydet','Save summary CSV'),command=self.save);self.export_button.pack(side='left')
        ttk.Button(bar,text=self.t('İptal','Cancel'),command=self.stop.set).pack(side='right')
        self.legend=ttk.Label(root,wraplength=1110);self.legend.pack(fill='x',padx=6)
        frame=ttk.Frame(root);frame.pack(fill='both',expand=True)
        self.graph=tk.Canvas(frame,bg='white',height=300);self.graph.grid(row=0,column=0,sticky='nsew')
        xs=ttk.Scrollbar(frame,orient='horizontal',command=self.graph.xview);xs.grid(row=1,column=0,sticky='ew')
        ys=ttk.Scrollbar(frame,orient='vertical',command=self.graph.yview);ys.grid(row=0,column=1,sticky='ns')
        self.graph.configure(xscrollcommand=xs.set,yscrollcommand=ys.set);frame.rowconfigure(0,weight=1);frame.columnconfigure(0,weight=1)
        self.graph.bind('<Button-1>',self.click);self.graph.bind('<Configure>',lambda e:self.plot())
        nav=ttk.Frame(root,padding=6);nav.pack(fill='x')
        self.record_box=ttk.Combobox(nav,state='readonly',width=10,values=[str(i+1) for i in range(len(snapshot['reports']))]);self.record_box.pack(side='left');self.record_box.bind('<<ComboboxSelected>>',lambda e:self.pick_boxes())
        self.step_box=ttk.Combobox(nav,state='readonly',width=10,values=[str(i+1) for i in range(len(snapshot['sequence']))]);self.step_box.pack(side='left',padx=4);self.step_box.bind('<<ComboboxSelected>>',lambda e:self.pick_boxes())
        self.endpoint=ttk.Combobox(nav,state='readonly',width=14,values=(self.t('Başlangıç','First sample'),self.t('Son örnek','Last sample')));self.endpoint.current(0);self.endpoint.pack(side='left')
        self.nav={}
        for key,tr,en in [('first','İlk uzun','First long'),('peak','Tepe sapma','Peak deviation'),('last','Son uzun','Last long')]:
            b=ttk.Button(nav,text=self.t(tr,en),command=lambda k=key:self.navigate(k));b.pack(side='left',padx=3);self.nav[key]=b
        self.events_button=ttk.Button(nav,text=self.t('Kritik olaylar','Critical events'),command=self.open_events);self.events_button.pack(side='left',padx=5)
        self.detail=ttk.Label(root,wraplength=1120);self.detail.pack(fill='x',padx=6)
        self.info=ttk.Label(root,wraplength=1120);self.info.pack(fill='x',padx=6)
        self.canvas=tk.Canvas(root,bg='#101827',height=230);self.canvas.pack(fill='both',expand=True);self.canvas.bind('<Configure>',lambda e:self.draw())
        self.select(0,1);root.protocol('WM_DELETE_WINDOW',self.close);self.timer=root.after(40,self.poll)

    def mode(self):return matrix.METRICS[self.metric.current()]
    def selected(self):return self.sel
    def pick_boxes(self):
        if not self.job:self.select(self.record_box.current(),self.step_box.current()+1)

    def select(self,i,j):
        if not 0<=i<len(self.result['reports']) or not 1<=j<=len(self.result['sequence']):return
        if self.sel!=(i,j):self.sel=(i,j);self.clear_wave()
        self.record_box.current(i);self.step_box.current(j-1)
        r=self.result['reports'][i];s=r['steps'][j-1];p=self.result['period_us'];unc=sum(s['counts'].get(k,0) for k in matrix.STATUSES[3:])
        self.detail.configure(text=f"{i+1}: {Path(self.path[i]).name} | {self.t('Adım','Step')} {j} ({s['state']:02X}) | {self.t('Eşleşen','Matched')} {r['matched']}/{r['complete']} | {r['coverage']} | +{s['excess_ticks']*p} µs / −{s['deficit_ticks']*p} µs | {self.t('Belirsiz','Uncertain')} {unc}\nSHA256 {r['source_sha256']} | model {self.result['model_sha256']}")
        self.plot();self.refresh()

    def plot(self):
        c=self.graph;c.delete('all');self.items={};mode=self.mode();cells=matrix.cells(self.result,mode)
        high=max((v['value'] for v in cells if v['value'] is not None),default=0)
        fmt=lambda v:'—' if v is None else f'{float(v):.3g}'
        self.legend.configure(text=self.t('Ortak ölçek 0 → ','Common scale 0 → ')+fmt(high)+self.t(' | — tanımsız, * belirsiz gözlem var; sıfır arıza yok demek değildir. Gözlenen katkı, fiziksel kayıp/neden değildir.',' | — undefined, * uncertain observations; zero does not establish health. Observed contribution is not physical loss/cause.'))
        left,top,w,h=100,38,94,48
        for j,state in enumerate(self.result['sequence']):c.create_text(left+j*w+w/2,18,text=f'#{j+1} · {state:02X}',fill='#334155')
        for i,r in enumerate(self.result['reports']):c.create_text(8,top+i*h+h/2,text=f"{i+1} | N={r['matched']}",anchor='w',fill='#334155')
        for v in cells:
            i,j,val=v['record'],v['ordinal'],v['value'];x=left+(j-1)*w;y=top+i*h
            frac=float(val/high) if val is not None and high else 0
            color='#d1d5db' if val is None else '#e8eef4' if not val else '#%02x%02x%02x'%(int(255-68*frac),int(237-184*frac),int(210-179*frac))
            outline='#0369a1' if self.sel==(i,j) else '#64748b' if v['uncertain'] else '#ffffff'
            item=c.create_rectangle(x+1,y+1,x+w-1,y+h-1,fill=color,outline=outline,width=3 if self.sel==(i,j) else 1);self.items[item]=(i,j)
            text=c.create_text(x+w/2,y+h/2,text=fmt(val)+('*' if v['uncertain'] else ''),fill='#fff' if frac>.65 else '#172033',font=('TkDefaultFont',10,'bold'));self.items[text]=(i,j)
        c.configure(scrollregion=(0,0,left+len(self.result['sequence'])*w+4,top+len(self.result['reports'])*h+4))
        self.refresh()

    def click(self,event):
        if self.job:return
        x,y=self.graph.canvasx(event.x),self.graph.canvasy(event.y)
        hits=[item for item in self.graph.find_overlapping(x,y,x,y) if item in self.items]
        if hits:self.select(*self.items[hits[-1]])

    def go_critical(self):
        if self.job:return
        v=matrix.critical(self.result,self.mode())
        if v:
            self.select(v['record'],v['ordinal']);self.navigate('peak')

    def open_events(self):
        if self.job or self.sel is None:return
        i,j=self.sel
        from cycle_step_events_gui import open_events
        open_events(self.root,'TR' if self.tr else 'EN',self.evidence,self.path[i],self.result,i,j)

    def refresh(self):
        busy=bool(self.job);self.export_button.configure(state='disabled' if busy else 'normal')
        for widget in (self.metric,self.record_box,self.step_box,self.endpoint):widget.configure(state='disabled' if busy else 'readonly')
        self.critical_button.configure(state='normal' if not busy and matrix.critical(self.result,self.mode()) else 'disabled')
        self.events_button.configure(state='normal' if not busy and self.sel is not None and self.result['reports'][self.sel[0]]['matched'] else 'disabled')
        s=self.result['reports'][self.sel[0]]['steps'][self.sel[1]-1] if self.sel else {}
        for key,b in self.nav.items():b.configure(state='normal' if not busy and s.get(key) else 'disabled')

    def navigate(self,key):
        if self.job or self.sel is None:return
        sel=self.sel;i,j=sel;p=self.path[i];snapshot=self.result;endpoint='last' if self.endpoint.current()==1 else 'first'
        self.clear_wave();self.launch(lambda stop:('wave',(sel,burden.locate(SessionIndex(p),snapshot,i,j,key,endpoint,stop))))

    def save(self):
        if self.job:return
        dest=filedialog.asksaveasfilename(parent=self.root,defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if dest:
            paths=self.path;e=self.evidence;s=self.result
            self.launch(lambda stop:('export',matrix.export([SessionIndex(p) for p in paths],e,s,dest,stop)))

    def poll(self):
        self.timer=None
        while True:
            try:k,v=self.messages.get_nowait()
            except queue.Empty:break
            self.job.join();self.job=None
            if k=='export':self.info.configure(text=self.t('Özet CSV kaydedildi; adım satırı: ','Summary CSV saved; step rows: ')+str(v))
            elif self.stop.is_set() or k=='cancel':self.info.configure(text=self.t('İptal edildi','Cancelled'))
            elif k=='error':self.info.configure(text=v)
            elif k=='wave':
                selected,wave=v
                if selected==self.selected():self.wave=wave;self.draw();self.info.configure(text=self.t('Doğrulanmış kayıt görüntüsü','Verified recording snapshot'))
            self.refresh()
        self.timer=self.root.after(40,self.poll)


def open_matrix(parent,language,evidence,paths,snapshot):
    previous=parent.grab_current();child=tk.Toplevel(parent);child.transient(parent)
    try:
        MatrixApp(child,language,evidence,paths,snapshot);child.grab_set();parent.wait_window(child)
    finally:
        if child.winfo_exists():child.destroy()
        if previous is not None and previous.winfo_exists():previous.grab_set()
