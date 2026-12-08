"""Multi-record reference UI reuses the accepted single-record workflow."""
import hashlib
import tkinter as tk
from tkinter import ttk, filedialog
from pathlib import Path
from cycle_reference_gui import ReferenceApp
import multi_cycle_reference as multi
from session_index import SessionIndex
from cycle_step_timing_gui import StepTimingApp
from cycle_source_support_gui import SupportApp


def open_multi_cycle(wb):
    if wb.worker or wb.index is None:return
    parent=wb.window;previous=parent.grab_current();child=tk.Toplevel(parent);child.transient(parent)
    try:
        MultiReferenceApp(child,'TR' if wb.tr else 'EN',str(wb.index.path));child.grab_set();parent.wait_window(child)
    finally:
        if child.winfo_exists():child.destroy()
        if previous is not None and previous.winfo_exists():previous.grab_set()


class MultiReferenceApp(ReferenceApp):
    def __init__(self,root,language='TR',target=''):
        super().__init__(root,language,target);self.source_paths=();self.stats=[]
        root.title(self.t('Çoklu kayıt çevrim referansı','Multi-record cycle reference'))
        edit=self.model_info.master;self.min_sources=tk.StringVar(root,'2')
        for frame in edit.winfo_children():
            for w in frame.winfo_children():
                if isinstance(w,ttk.Entry) and str(w.cget('textvariable'))==str(self.reference):
                    w.configure(state='readonly');next(c for c in frame.winfo_children() if isinstance(c,ttk.Label)).configure(text=self.t('Referans kayıtları','Reference recordings'))
        bar=ttk.Frame(edit);bar.pack(fill='x',before=self.model_info)
        ttk.Label(bar,text=self.t('Asgari farklı kaynak','Min distinct sources')).pack(side='left');ttk.Entry(bar,textvariable=self.min_sources,width=5).pack(side='left')
        ttk.Label(bar,text=self.t('2–16 kayıt; her kayıtta tamamlanmış çevrim gerekir.','2–16 recordings; each needs a complete cycle.')).pack(side='left',padx=6)
        self.verify_button=ttk.Button(bar,text=self.t('Kaynakları doğrula','Verify sources'),command=self.verify_sources)
        self.verify_button.pack(side='right');self.controls.append(self.verify_button);self.refresh()
        tools=ttk.Frame(edit);tools.pack(fill='x',before=self.model_info)
        self.step_button=ttk.Button(tools,text=self.t('Adım süreleri','Step timing'),command=self.open_step_timing);self.step_button.pack(side='left')
        self.support_button=ttk.Button(tools,text=self.t('Kaynak aralığı','Source envelopes'),command=self.open_source_support);self.support_button.pack(side='left',padx=4)
        self.workflow=ttk.Label(edit,wraplength=1030,padding=4);self.workflow.pack(fill='x',before=self.model_info)
        self.target.trace_add('write',lambda *args:self.update_workflow());self.refresh()
        self.variants.heading('quality',text=self.t('Kaynak desteği / kanıt','Source support / evidence'));self.variants.column('quality',width=190)
        self.rows.heading('n',text=self.t('N / kaynak','N / sources'))
        proof=ttk.Frame(self.tabs,padding=8);self.tabs.add(proof,text=self.t('Kaynak kanıtı','Source evidence'))
        ttk.Label(proof,text=self.t('Farklı SHA256, bağımsız deney veya makine sağlığı garantisi değildir.','Distinct SHA256 does not establish independent experiments or machine health.'),wraplength=1030).pack(fill='x')
        self.sources=self.table(proof,('sha','coverage','ticks','n','excluded'),('SHA256',self.t('Kapsam','Coverage'),'Tick','N',self.t('Dışlanan','Excluded')),6);self.sources.column('sha',width=490)
        bar=ttk.Frame(proof);bar.pack(fill='x');ttk.Label(bar,text=self.t('Varyant','Variant')).pack(side='left');self.variant=tk.StringVar(root);self.variant_box=ttk.Combobox(bar,textvariable=self.variant,state='readonly',width=60);self.variant_box.pack(side='left',fill='x',expand=True);self.variant_box.bind('<<ComboboxSelected>>',lambda e:self.contributions())
        self.contribution=self.table(proof,('sha','n','min','max','mean'),('SHA256','N','Min tick','Max tick',self.t('Ort. tick','Mean ticks')),6);self.contribution.column('sha',width=490)

    def choose(self,var):
        if self.job:return
        if var is not self.reference:return super().choose(var)
        paths=filedialog.askopenfilenames(parent=self.root,filetypes=[('JSONL','*.jsonl'),('All','*')])
        if paths:
            self.source_paths=tuple(paths);self.reference.set(f'{len(paths)} | '+', '.join(Path(p).name for p in paths));self.update_workflow()

    def learn(self):
        if self.job:return
        try:
            paths=self.source_paths;name=self.name.get();mask=sum(1<<i for i,v in enumerate(self.channels) if v.get());anchor=int(self.anchor.get(),16);minimum=int(self.minimum.get());sources=int(self.min_sources.get())
            if not 2<=len(paths)<=multi.MAX_RECORDS:raise ValueError(self.t('2–16 kayıt seçin','Choose 2–16 recordings'))
        except ValueError as e:self.info.configure(text=str(e));return
        self.launch(lambda stop:('model',multi.learn([SessionIndex(p) for p in paths],name,mask,anchor,minimum,sources,stop)))

    def refresh(self):
        super().refresh()
        if hasattr(self,'verify_button'):
            self.verify_button.configure(state='normal' if not self.job and self.model is not None else 'disabled')

        if hasattr(self,'step_button'):self.step_button.configure(state='normal' if not self.job and self.model is not None else 'disabled')
        if hasattr(self,'support_button'):self.support_button.configure(state='disabled' if self.job else 'normal')
        if hasattr(self,'workflow'):self.update_workflow()

    def update_workflow(self):
        if self.job:msg=self.t('İşlem sürüyor; tamamlanmasını bekleyin.','Analysis in progress.')
        elif self.model is None:msg=self.t('1. En az iki referans kaydı seçip Öğren veya kayıtlı model Yükle.','1. Select at least two references and Learn, or Load a saved model.')
        elif len(self.source_paths)!=len(self.model['records']):msg=self.t('2. Modelin bütün özgün kaynaklarını seçin; Adım süreleri penceresinde de seçebilirsiniz.','2. Select all original model sources; you may also choose them in Step timing.')
        elif not self.target.get().strip():msg=self.t('3. Hedef kayıt seçin.','3. Choose a target recording.')
        else:msg=self.t('4. Adım süreleri: kaynaklar yeniden doğrulanıp hedef otomatik analiz edilir. Ardından Trend raporu → Gecikme yükü → Karşılaştırmalı matris → Kritik olaylar.','4. Step timing revalidates sources and analyzes the target automatically. Then Trend report → Delay burden → Comparative matrix → Critical events.')
        self.workflow.configure(text=msg)

    def _child(self,factory):
        parent=self.root;previous=parent.grab_current();child=tk.Toplevel(parent);child.transient(parent)
        try:
            factory(child);child.grab_set();parent.wait_window(child)
        finally:
            if child.winfo_exists():child.destroy()
            if previous is not None and previous.winfo_exists():previous.grab_set()

    def open_step_timing(self):
        if not self.job and self.model is not None:
            def start(child):
                app=StepTimingApp(child,'TR' if self.tr else 'EN',self.model,self.source_paths,self.target.get())
                if app.target.get().strip() and len(app.source_paths)==len(app.model['records']):app.analyze()
            self._child(start)

    def open_source_support(self):
        if not self.job:self._child(lambda child:SupportApp(child,'TR' if self.tr else 'EN'))

    def verify_sources(self):
        if self.job or self.model is None:return
        paths=self.source_paths;m=self.model
        if len(paths)!=len(m['records']):
            self.info.configure(text=self.t('Tüm özgün referans kayıtlarını seçin','Select all original reference recordings'));return
        self.launch(lambda stop:('model',multi.verify_sources([SessionIndex(p) for p in paths],m,stop)))

    def set_model(self,m,origin):
        self.model=m;self.result=self.path=None;self.name.set(m['name']);self.anchor.set(f"{m['anchor']:02X}");self.minimum.set(str(m['min_samples']));self.min_sources.set(str(m['min_sources']))
        if origin=='loaded':self.source_paths=();self.reference.set('')
        for i,v in enumerate(self.channels):v.set(bool(m['mask']&(1<<i)))
        self.stats=multi.aggregate(m);total=len(m['records']);self.variants.delete(*self.variants.get_children());self.sources.delete(*self.sources.get_children())
        for e in self.stats:
            quality=self.t('Yeterli','Enough') if e['sufficient'] else self.labels['insufficient']
            self.variants.insert('','end',values=(self.sequence(e['sequence']),e['n'],e['min'],e['max'],f"{e['sum']/e['n']:.2f}",f"{e['support']}/{total} | {quality}"))
        for rec in m['records']:
            self.sources.insert('','end',values=(rec['source_sha256'],rec['coverage'],rec['observed_ticks'],sum(e['n'] for e in rec['variants']),sum(v[0] for v in rec['excluded'].values())))
        self.variant_box.configure(values=[self.sequence(e['sequence']) for e in self.stats]);self.variant_box.current(0);self.contributions()
        self.model_info.configure(text=f"{m['name']} | mask {m['mask']:02X} | {total} "+self.t('kaynak','sources')+f" | SHA256 {hashlib.sha256(multi.encode(m)).hexdigest()[:16]}\n"+(self.t('Özgün kayıtlardan yeniden hesaplandı (anlık doğrulama)','Recomputed from original recordings (snapshot verification)') if origin=='built' else self.t('Yüklü model; özgün kayıtlar doğrulanmadı','Loaded model; original recordings not verified')))
        self.summary.configure(text='');self.render_rows()

    def contributions(self):
        self.contribution.delete(*self.contribution.get_children());i=self.variant_box.current()
        if i<0:return
        for e in self.stats[i]['sources']:
            self.contribution.insert('','end',values=(e['source_sha256'],e['n'],e['min'],e['max'],f"{e['sum']/e['n']:.2f}"))

    def load_model(self):
        if self.job:return
        p=filedialog.askopenfilename(parent=self.root,filetypes=[('JSON','*.json')])
        if p:
            try:self.set_model(multi.load(p),'loaded')
            except (OSError,ValueError) as e:self.info.configure(text=str(e))

    def save_model(self):
        if self.job or not self.model:return
        p=filedialog.asksaveasfilename(parent=self.root,defaultextension='.json')
        if p:
            try:self.info.configure(text='SHA256 '+multi.save(p,self.model))
            except (OSError,ValueError) as e:self.info.configure(text=str(e))

    def compare(self):
        if self.job or not self.model:return
        p=self.target.get();m=self.model
        if not p:self.info.configure(text=self.t('Hedef seçin','Choose target'));return
        self.clear_wave();self.launch(lambda stop:('result',(p,multi.diagnose(SessionIndex(p),m,cancelled=stop))))

    def render_rows(self):
        super().render_rows()
        if self.result:
            k=self.category();rs=self.result['unobserved'] if k=='unobserved' else self.result['rows'][k]
            for i,r in enumerate(rs):
                ref=r if k=='unobserved' else r['reference'];self.rows.set(str(i),'n',f"{ref['n']} / {ref['support']}" if ref else '0 / 0')


if __name__=='__main__':
    import sys
    root=tk.Tk();MultiReferenceApp(root,'EN' if '--en' in sys.argv else 'TR');root.mainloop()
