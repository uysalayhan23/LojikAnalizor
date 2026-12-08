"""TR/EN same-cycle context with proportional durations and actual sample navigation."""
import queue
import threading
import tkinter as tk
from tkinter import ttk
from cycle_reference_gui import ReferenceApp
from session_index import SessionIndex
from diagnostic_jump import receiver,ticket
import cycle_step_event_detail as detail

COLORS={'long':'#b45309','short':'#0369a1','within':'#15803d','gap':'#64748b','weak':'#64748b','insufficient':'#64748b'}


class ContextApp(ReferenceApp):
    def __init__(self,root,language,evidence,path,matrix,event_result,rank):
        self.root=root;self.tr=language=='TR';self.evidence=evidence;self.path=path;self.matrix=matrix;self.event_result=event_result;self.rank=rank
        self.result=self.wave=self.job=self.timer=self.selected_id=None;self.messages=queue.Queue();self.stop=threading.Event();self.items={}
        root.title(self.t('Olay çevrimi ve komşu adımlar','Event cycle and neighboring steps'));root.geometry('1180x820')
        self.summary=ttk.Label(root,wraplength=1120,padding=6);self.summary.pack(fill='x')
        ttk.Label(root,text=self.t('Yalnız aynı tamamlanmış çevrim. Zaman ekseni nominal gözlenen süre; çevrim dışına geçilmez. Nedensellik kanıtı değildir.','Only the same complete cycle. Axis is nominal observed duration; no crossing cycle boundaries. Not causal evidence.'),wraplength=1120,padding=4).pack(fill='x')
        self.rows=self.table(root,('step','state','status','ref','duration','delta','first','last'),(self.t('Adım','Step'),self.t('Durum','State'),self.t('Sınıf','Class'),self.t('Referans µs','Reference µs'),self.t('Süre µs','Duration µs'),self.t('Sapma µs','Deviation µs'),self.t('İlk','First'),self.t('Son','Last')),7)
        self.rows.bind('<<TreeviewSelect>>',lambda e:self.selection_changed());self.rows.bind('<Double-1>',lambda e:self.navigate())
        self.graph=tk.Canvas(root,bg='white',height=180);self.graph.pack(fill='both',expand=True);self.graph.bind('<Configure>',lambda e:self.plot());self.graph.bind('<Button-1>',self.click)
        nav=ttk.Frame(root,padding=6);nav.pack(fill='x');self.endpoint=ttk.Combobox(nav,state='readonly',values=(self.t('Başlangıç','First sample'),self.t('Son örnek','Last sample')),width=17);self.endpoint.current(0);self.endpoint.pack(side='left')
        self.go=ttk.Button(nav,text=self.t('Adıma git','Go to step'),command=self.navigate);self.go.pack(side='left',padx=6)
        ttk.Button(nav,text=self.t('İptal','Cancel'),command=self.stop.set).pack(side='right')
        self.jump_receiver=receiver(root)
        self.jump_button=ttk.Button(nav,text=self.t('Ana ekrana aktar','Stage in Workbench'),command=self.stage_jump)
        if self.jump_receiver:self.jump_button.pack(side='left',padx=4)
        self.info=ttk.Label(root,wraplength=1120);self.info.pack(fill='x')
        self.canvas=tk.Canvas(root,bg='#101827',height=230);self.canvas.pack(fill='both',expand=True);self.canvas.bind('<Configure>',lambda e:self.draw())
        self.refresh();root.protocol('WM_DELETE_WINDOW',self.close);self.timer=root.after(40,self.poll)

    def analyze(self):
        if self.job:return
        p=self.path;e=self.evidence;m=self.matrix;s=self.event_result;r=self.rank
        self.launch(lambda stop:('result',(p,dict(detail.context(SessionIndex(p),e,m,s,r,stop),model=e['model']))))

    def selected(self):
        s=self.rows.selection();return int(s[0]) if self.result and s else None

    def selection_changed(self):
        s=self.selected()
        if s!=self.selected_id:self.selected_id=s;self.clear_wave();self.plot()
        self.refresh()

    def refresh(self):
        self.go.configure(state='normal' if not self.job and self.selected() is not None else 'disabled');self.endpoint.configure(state='disabled' if self.job else 'readonly')
        self.jump_button.configure(state='normal' if self.jump_receiver and not self.job and self.selected() is not None else 'disabled')

    def render(self):
        r=self.result;p=r['period_us'];self.rows.delete(*self.rows.get_children())
        self.summary.configure(text=f"{self.t('Çevrim','Cycle')} {r['cycle']} | {self.t('Eşleşme','Occurrence')} {r['occurrence']} | {self.t('Olay adımı','Event step')} #{r['ordinal']} | {r['total_ticks']*p} µs | {r['coverage']}\nSHA256 {r['source_sha256']} | model {r['model_sha256']}")
        labels={'long':self.t('Uzun','Long'),'short':self.t('Kısa','Short'),'within':self.t('Aralıkta','Within'),'gap':self.t('Aralık boşluğu','Gap'),'weak':self.t('Zayıf','Weak'),'insufficient':self.t('Yetersiz','Insufficient')}
        for s in r['rows']:
            delta=s['delta_ticks'];self.rows.insert('','end',iid=str(s['ordinal']),values=(('* ' if s['ordinal']==r['ordinal'] else '')+str(s['ordinal']),f"{s['state']:02X}",labels[s['status']],f"{s['reference_min']*p}–{s['reference_max']*p}",s['ticks']*p,'—' if delta is None else f'{delta*p:+d}',self.pos(s['first']),self.pos(s['last'])))
        self.rows.selection_set(str(r['ordinal']));self.selection_changed();self.plot()

    def plot(self):
        c=self.graph;c.delete('all');self.items={}
        if not self.result:return
        r=self.result;p=r['period_us'];w=max(250,c.winfo_width());h=max(100,c.winfo_height());left=32;right=w-32;total=r['total_ticks'];scale=(right-left)/total
        c.create_text(left,12,anchor='w',text=self.t('Çevrim içi nominal süre (µs) — * olay adımı','Nominal within-cycle duration (µs) — * event step'),fill='#334155')
        for s in r['rows']:
            a=left+s['offset_ticks']*scale;b=a+s['ticks']*scale;sel=s['ordinal']==self.selected()
            item=c.create_rectangle(a,35,b,75,fill=COLORS[s['status']],outline='#0f172a' if sel else '#fff',width=3 if sel else 1);self.items[item]=s['ordinal']
            if b-a>=30:
                item=c.create_text((a+b)/2,55,text=('*' if s['ordinal']==r['ordinal'] else '')+str(s['ordinal']),fill='white');self.items[item]=s['ordinal']
        for i in range(5):
            x=left+(right-left)*i/4;c.create_line(x,78,x,84,fill='#475569');c.create_text(x,96,text=f'{total*p*i/4:g}',fill='#334155')
        c.create_text(left,min(h-8,122),anchor='w',text=self.t('Uzun: turuncu | Kısa: mavi | Aralıkta: yeşil | Belirsiz: gri','Long: orange | Short: blue | Within: green | Uncertain: gray'),fill='#334155')

    def click(self,event):
        if self.job:return
        hits=[i for i in self.graph.find_overlapping(event.x,event.y,event.x,event.y) if i in self.items]
        if hits:
            row=str(self.items[hits[-1]]);self.rows.selection_set(row);self.rows.see(row);self.selection_changed()

    def stage_jump(self):
        selected=self.selected()
        if self.job or selected is None or not self.jump_receiver:return
        row=self.result['rows'][selected-1];occurrence=self.result['occurrence']
        endpoint='last' if self.endpoint.current()==1 else 'first'
        j=ticket(self.path,self.result,row,endpoint,occurrence)
        if self.jump_receiver(j):self.info.configure(text=self.t('Konum hazırlandı. Ana ekrana dönüp Konumu aç düğmesini kullanın.','Location staged. Return to Workbench and choose Open location.'))

    def navigate(self):
        j=self.selected()
        if self.job or j is None:return
        p=self.path;s=self.result;endpoint='last' if self.endpoint.current()==1 else 'first';self.clear_wave()
        self.launch(lambda stop:('wave',(j,detail.locate(SessionIndex(p),s,j,endpoint,stop))))


def open_context(parent,language,evidence,path,matrix,event_result,rank):
    previous=parent.grab_current();child=tk.Toplevel(parent);child.transient(parent)
    try:
        app=ContextApp(child,language,evidence,path,matrix,event_result,rank);child.grab_set();app.analyze();parent.wait_window(child)
    finally:
        if child.winfo_exists():child.destroy()
        if previous is not None and previous.winfo_exists():previous.grab_set()
