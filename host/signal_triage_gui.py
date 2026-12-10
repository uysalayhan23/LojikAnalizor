"""Eight-channel triage, short pulse and software pattern search in LA05."""
import tkinter as tk
from tkinter import ttk
from pathlib import Path
from signal_triage import inspect
from wave_bookmarks import live
from event_core import PERIOD_US


def open_triage(owner):
    if owner.worker or owner.closing or owner.window.grab_current() not in (None,owner.window):return
    view=owner.current_view()
    if view is None or owner.index is None:return
    try:
        live(owner.index)
        if tuple(owner.index.page(owner.page_no))!=tuple(owner.segments):raise ValueError('Displayed page differs from source')
    except (ValueError,OSError):
        owner.status.configure(text=owner.t('Kaynak değişti; kaydı yeniden açın.','Source changed; reopen recording.'));return
    return TriagePanel(owner,view)


class TriagePanel:
    def __init__(self,owner,view):
        self.owner=owner;self.view=view;self.index=owner.index;self.segments=owner.segments;self.page=owner.page_no
        t=owner.t;parent=owner.window;self.previous=parent.grab_current()
        self.window=w=tk.Toplevel(parent);w.title(t('LA05 — Hızlı sinyal analizi','LA05 — Signal triage'));w.transient(parent)
        w.geometry(f'{min(760,w.winfo_screenwidth()-30)}x{min(540,w.winfo_screenheight()-40)}')
        w.protocol('WM_DELETE_WINDOW',self.close);w.bind('<Escape>',lambda e:self.close())
        ttk.Label(w,text=t('Gözlenen veri • Nominal zaman • Donanım tetikleme veya arıza hükmü değil','Observed data • Nominal time • Not a hardware trigger or fault verdict'),wraplength=700).pack(fill='x',padx=8,pady=4)
        bar=ttk.Frame(w);bar.pack(fill='x',padx=8)
        self.scope=ttk.Combobox(bar,values=(t('Tüm sayfa','Whole page'),t('Görünür aralık','Visible interval')),state='readonly',width=20);self.scope.current(0)
        self.scope.pack(side='left')
        self.short=tk.StringVar(w,value='2');self.mask=tk.StringVar(w,value='01');self.value=tk.StringVar(w,value='01');self.dwell=tk.StringVar(w,value='1')
        ttk.Label(bar,text=t('Kısa ≤ tick','Short ≤ tick')).pack(side='left',padx=(8,2));ttk.Entry(bar,textvariable=self.short,width=5).pack(side='left')
        self.run_button=ttk.Button(bar,text=t('Analiz et','Analyze'),command=self.run);self.run_button.pack(side='right')
        pattern=ttk.Frame(w);pattern.pack(fill='x',padx=8,pady=2)
        for label,var,width in ((t('Maske HEX','Mask HEX'),self.mask,4),(t('Değer HEX','Value HEX'),self.value,4),(t('Desen ≥ tick','Pattern ≥ tick'),self.dwell,5)):
            ttk.Label(pattern,text=label).pack(side='left',padx=(8,2));ttk.Entry(pattern,textvariable=var,width=width).pack(side='left')
        self.note=ttk.Label(w,wraplength=700);self.note.pack(fill='x',padx=8,pady=4)
        self.tabs=tabs=ttk.Notebook(w);tabs.pack(fill='both',expand=True,padx=8)
        self.table=self.tree(tabs,t('8 kanal','8 channels'),('CH',t('Durum','State'),t('Kenar','Edges'),'H/L min–max µs',t('Çevrim','Cycles'),'T min–max µs','Hz','HIGH/T %'),(42,70,48,116,54,105,85,85))
        self.hits=self.tree(tabs,t('Kısa darbeler / desen','Short pulses / pattern'),(t('Tür','Type'),'CH',t('Başlangıç tick','Start tick'),t('Gözlenen bitiş*','Observed end*')),(175,50,150,150))
        self.hits.bind('<<TreeviewSelect>>',lambda e:self.refresh_focus())
        footer=ttk.Frame(w);footer.pack(fill='x',padx=8,pady=5)
        self.focus_button=ttk.Button(footer,text=t('Seçili bulguya odaklan','Focus selected finding'),command=self.focus,state='disabled');self.focus_button.pack(side='left')
        self.fit_button=ttk.Button(footer,text=t('Bulgu aralığına sığdır','Fit finding interval'),command=lambda:self.focus(True),state='disabled');self.fit_button.pack(side='left',padx=4)
        self.report_button=ttk.Button(footer,text=t('Rapora ekle','Add to report'),command=self.add_report);self.report_button.pack(side='left',padx=4)
        ttk.Button(footer,text=t('Kapat','Close'),command=self.close).pack(side='right')
        w.grab_set();self.run()

    def tree(self,tabs,title,columns,widths):
        frame=ttk.Frame(tabs);tabs.add(frame,text=title)
        tree=ttk.Treeview(frame,columns=tuple(range(len(columns))),show='headings',selectmode='browse',height=8)
        for i,(label,width) in enumerate(zip(columns,widths)):
            tree.heading(i,text=label);tree.column(i,width=width,minwidth=35,stretch=True)
        y=ttk.Scrollbar(frame,orient='vertical',command=tree.yview);x=ttk.Scrollbar(frame,orient='horizontal',command=tree.xview)
        tree.configure(yscrollcommand=y.set,xscrollcommand=x.set);tree.grid(row=0,column=0,sticky='nsew');y.grid(row=0,column=1,sticky='ns');x.grid(row=1,column=0,sticky='ew')
        frame.rowconfigure(0,weight=1);frame.columnconfigure(0,weight=1);return tree

    def valid(self):
        o=self.owner
        if o.closing or o.worker or o.index is not self.index or o.segments is not self.segments or o.page_no!=self.page or o.current_view() is not self.view:return False
        try:live(self.index)
        except (OSError,ValueError):return False
        return True

    def refresh_focus(self):
        for button in (self.focus_button,self.fit_button):button.configure(state='normal' if self.hits.selection() else 'disabled')

    def run(self):
        t=self.owner.t
        for tree in (self.table,self.hits):tree.delete(*tree.get_children())
        self.locations={};self.evidence={};self.args=None;self.refresh_focus()
        try:
            if not self.valid():raise ValueError(t('Kaynak/bağlam değişti','Source/context changed'))
            left,right=(self.view.start,self.view.end) if self.scope.current()==0 else (self.view.lo,self.view.hi)
            args=(left,right,int(self.short.get()),int(self.mask.get(),16),int(self.value.get(),16),int(self.dwell.get()))
            result=inspect(self.segments,*args);self.args=args
        except (ValueError,OSError) as exc:self.note.configure(text=str(exc));return
        self.note.configure(text=f'{Path(self.index.path).name} | P{self.page+1} | [{left}, {right}) | '+t('Gözlenen','Observed')+f' {result["observed"]} tick | '+t('Gözlenmeyen','Unobserved')+f' {result["unobserved"]} tick | '+t('* Bitiş hariç; sınırda kesilebilir.','* End exclusive; may be clipped.'))
        def limits(seq):return '—' if seq is None else f'{seq[0]*PERIOD_US}–{seq[1]*PERIOD_US}'
        def fmt(n):return '—' if n is None else f'{n:.3f}'
        states={'low':t('Sabit 0','Static 0'),'high':t('Sabit 1','Static 1'),'mixed':t('Değişken','Mixed'),'unknown':'UNKNOWN'}
        for row in result['rows']:
            item=self.table.insert('', 'end',values=(row['channel'],states[row['state']],row['edges'],limits(row['high_limits'])+' / '+limits(row['low_limits']),row['cycles'],limits(row['period_limits']),fmt(row['frequency']),fmt(row['duty'])))
            self.evidence[item]=('channel',row)
        labels={'short_high':t('Kısa HIGH','Short HIGH'),'short_low':t('Kısa LOW','Short LOW'),'pattern':t('Desene giriş','Pattern entry')}
        for a,b,ch,kind in sorted(result['findings']+result['patterns']):
            item=self.hits.insert('', 'end',values=(labels[kind],ch or '—',a,b));self.locations[item]=(a,b);self.evidence[('hit',item)]=('finding',(a,b,ch,kind))

    def add_report(self):
        from service_report import triage_item
        from service_report_gui import collect,result_text
        tree=self.table if self.tabs.index(self.tabs.select())==0 else self.hits
        selected=tree.selection()
        if not selected or self.args is None:return
        try:
            if not self.valid():raise ValueError('Source/context changed')
            key=selected[0] if tree is self.table else ('hit',selected[0])
            kind,item=self.evidence[key]
            self.note.configure(text=result_text(self.owner,collect(self.owner,triage_item(self.index,self.page,self.args,kind,item))))
        except (ValueError,OSError,KeyError) as exc:self.note.configure(text=str(exc))

    def focus(self,fit=False):
        selected=self.hits.selection()
        if not selected:return
        if not self.valid():
            self.run();return
        bounds=self.locations.get(selected[0])
        if bounds is None or self.view.sample(bounds[0]) is None:return
        a,b=bounds
        self.close();self.owner.wave_action(lambda v:v.position(a,b-a) if fit else v.focus(a))

    def close(self):
        self.window.destroy()
        if self.previous is not None and self.previous.winfo_exists():self.previous.grab_set()
