"""Standalone TR/EN read-only R42 model envelope inspector."""
import tkinter as tk
from tkinter import ttk, filedialog
from cycle_source_support import load, classify


class SupportApp:
    def __init__(self, root, language='TR'):
        self.root, self.tr, self.report = root, language=='TR', None
        root.title(self.t('Çevrim süre kaynak desteği','Cycle duration source support'))
        root.geometry('1100x650')
        self.labels=dict(zip(('gap','weak','supported','below','above'), (self.t('Kaynak aralığı yok','No source envelope'),self.t('Az kaynak desteği','Low source support'),self.t('Yeterli aralık desteği','Envelope support met'),self.t('Altında','Below'),self.t('Üstünde','Above'))))
        bar=ttk.Frame(root,padding=8);bar.pack(fill='x')
        ttk.Button(bar,text=self.t('R42 modeli aç','Open R42 model'),command=self.open).pack(side='left')
        self.info=ttk.Label(root,padding=8,wraplength=1050);self.info.pack(fill='x')
        ttk.Label(root,text=self.t('Salt okunur aralık incelemesi: özgün kayıt doğrulaması değildir. Farklı hash bağımsız deney kanıtı değildir. Aralık desteği, o sürenin gerçekten örneklendiği anlamına gelmez.','Read-only envelope inspection: not original recording verification. Distinct hashes do not prove independence. Envelope support does not prove a duration was sampled.'),wraplength=1050,padding=8).pack(fill='x')
        bar=ttk.Frame(root,padding=8);bar.pack(fill='x');ttk.Label(bar,text=self.t('Çevrim sırası','Cycle sequence')).pack(side='left')
        self.variant=ttk.Combobox(bar,state='readonly',width=45);self.variant.pack(side='left',fill='x',expand=True);self.variant.bind('<<ComboboxSelected>>',lambda e:self.render())
        ttk.Label(bar,text=self.t('Süre (tick)','Duration (ticks)')).pack(side='left',padx=4);self.tick=ttk.Entry(bar,width=12);self.tick.pack(side='left');ttk.Button(bar,text=self.t('İncele','Inspect'),command=self.inspect).pack(side='left')
        self.stats=ttk.Label(root,padding=8,wraplength=1050);self.stats.pack(fill='x')
        self.bands=self.table(root,('lo','hi','support','status'),('Min tick','Max tick',self.t('Kaynak','Sources'),self.t('Aralık kanıtı','Envelope evidence')),7)
        self.bands.bind('<<TreeviewSelect>>',lambda e:self.show_sources())
        self.sources=self.table(root,('sha','n','lo','hi'),('SHA256','N','Min tick','Max tick'),6);self.sources.column('sha',width=500)
        self.status=ttk.Label(root,padding=8,wraplength=1050);self.status.pack(fill='x')

    def t(self,tr,en):return tr if self.tr else en
    def table(self,parent,cols,labels,height):
        frame=ttk.Frame(parent);frame.pack(fill='both',expand=True,padx=8)
        tree=ttk.Treeview(frame,columns=cols,show='headings',height=height,selectmode='browse')
        for c,l in zip(cols,labels):tree.heading(c,text=l);tree.column(c,width=130)
        scroll=ttk.Scrollbar(frame,command=tree.yview);scroll.pack(side='right',fill='y');tree.configure(yscrollcommand=scroll.set);tree.pack(fill='both',expand=True);return tree
    def open(self):
        p=filedialog.askopenfilename(parent=self.root,filetypes=[('JSON','*.json')])
        if p:self.open_path(p)
    def open_path(self,path):
        try:r=load(path)
        except (OSError,ValueError) as exc:self.status.configure(text=str(exc));return False
        self.report=r;self.info.configure(text=f"{r['name']} | SHA256 {r['sha256']} | {r['record_count']} "+self.t('kaynak','sources')+f" | mask {r['mask']:02X} | 100 µs/tick")
        self.variant.configure(values=[' '.join(f'{s:02X}' for s in v['sequence']) for v in r['variants']]);self.variant.current(0);self.render();return True
    def current(self):
        i=self.variant.current();return self.report['variants'][i] if self.report and i>=0 else None
    def render(self):
        v=self.current();self.bands.delete(*self.bands.get_children());self.sources.delete(*self.sources.get_children());self.status.configure(text='')
        if not v:return
        r=self.report;self.stats.configure(text=f"N={v['n']} | {len(v['sources'])}/{r['record_count']} "+self.t('kaynak','sources')+f" | min/max {v['lo']}–{v['hi']} | "+self.t('Ort.','Mean')+f" {v['total']/v['n']:.2f} tick | "+(self.t('Varyant kanıtı yeterli','Variant threshold met') if v['sufficient'] else self.t('Varyant kanıtı yetersiz','Variant threshold not met')))
        for i,b in enumerate(v['bands']):self.bands.insert('','end',iid=str(i),values=(b['lo'],b['hi'],len(b['sources']),self.labels[b['status']]))
    def show_sources(self):
        self.sources.delete(*self.sources.get_children());v=self.current();sel=self.bands.selection()
        if not v or not sel:return
        ids=v['bands'][int(sel[0])]['sources']
        for e in v['sources']:
            if e['sha'] in ids:self.sources.insert('','end',values=(e['sha'],e['n'],e['lo'],e['hi']))
    def inspect(self):
        v=self.current()
        if not v:return
        try:tick=int(self.tick.get());r=classify(v,tick)
        except ValueError as exc:self.status.configure(text=str(exc));return
        self.status.configure(text=f"{tick} tick | {self.labels[r['status']]} | {len(r['sources'])} "+self.t('kaynak aralığı','source envelopes')+('' if r['sufficient'] else ' | '+self.t('Varyant kanıtı yetersiz','Variant threshold not met')))
        for b in self.bands.selection():self.bands.selection_remove(b)
        self.sources.delete(*self.sources.get_children())
        for i,b in enumerate(v['bands']):
            if b['lo']<=tick<=b['hi']:self.bands.selection_set(str(i));self.bands.see(str(i));self.show_sources();break


if __name__=='__main__':
    import sys
    root=tk.Tk();SupportApp(root,'EN' if '--en' in sys.argv else 'TR');root.mainloop()
