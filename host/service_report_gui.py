"""Selected evidence basket and explicit report export in the owning LA05 workbench."""
import queue
import threading
import tkinter as tk
from tkinter import ttk,filedialog
from service_report import add,canonical,describe,export
from pulse_search import ScanCancelled


def collect(owner,item):
    if not hasattr(owner,'service_findings'):owner.service_findings=[]
    return add(owner.service_findings,item)


def result_text(owner,added):
    return owner.t('Rapora eklendi.','Added to report.') if added else owner.t('Zaten raporda.','Already in report.')


def open_report(owner):
    if owner.worker or owner.closing or owner.window.grab_current() not in (None,owner.window):return
    return ReportPanel(owner)


class ReportPanel:
    def __init__(self,owner):
        self.owner=owner;t=owner.t;parent=owner.window;self.previous=parent.grab_current()
        if not hasattr(owner,'service_findings'):owner.service_findings=[]
        self.items=owner.service_findings;self.job=None;self.stop=threading.Event();self.queue=queue.Queue();self.timer=None;self.closing=False
        self.window=w=tk.Toplevel(parent);w.title(t('LA05 — Servis raporu','LA05 — Service report'));w.transient(parent)
        w.geometry(f'{min(760,w.winfo_screenwidth()-30)}x{min(550,w.winfo_screenheight()-40)}+10+10')
        w.protocol('WM_DELETE_WINDOW',self.close);w.bind('<Escape>',lambda e:self.close());w.bind('<Destroy>',lambda e:self.stop.set() if e.widget is w else None,add='+')
        ttk.Label(w,text=t('Yalnız seçili bulgular • Nominal zaman • Fiziksel arıza hükmü değil • Sepet bu çalışma oturumuna ait',
                            'Selected findings only • Nominal time • Not a fault verdict • Basket lasts this workbench session'),wraplength=710).pack(fill='x',padx=8,pady=4)
        header=ttk.Frame(w);header.pack(fill='x',padx=8)
        ttk.Label(header,text=t('Başlık','Title')).pack(side='left');self.title=tk.StringVar(w,value='LA05');ttk.Entry(header,textvariable=self.title).pack(side='left',fill='x',expand=True,padx=5)
        ttk.Label(w,text=t('Operatör notu (ölçüm kanıtı değildir)','Operator note (not measurement evidence)')).pack(anchor='w',padx=8)
        self.note=tk.Text(w,height=2,wrap='word');self.note.pack(fill='x',padx=8)
        frame=ttk.Frame(w);frame.pack(fill='both',expand=True,padx=8,pady=4)
        self.table=ttk.Treeview(frame,columns=('tool','finding','source'),show='headings',selectmode='browse',height=7)
        for key,label,width in (('tool',t('Araç','Tool'),60),('finding',t('Bulgu','Finding'),275),('source',t('Kaynak','Source'),310)):
            self.table.heading(key,text=label);self.table.column(key,width=width,minwidth=35)
        y=ttk.Scrollbar(frame,orient='vertical',command=self.table.yview);self.table.configure(yscrollcommand=y.set);self.table.pack(side='left',fill='both',expand=True);y.pack(side='right',fill='y')
        self.table.bind('<<TreeviewSelect>>',lambda e:self.detail())
        detail=ttk.Frame(w);detail.pack(fill='both',expand=True,padx=8);self.details=tk.Text(detail,height=6,wrap='char',state='disabled',font='TkDefaultFont')
        sy=ttk.Scrollbar(detail,orient='vertical',command=self.details.yview);self.details.configure(yscrollcommand=sy.set);sy.pack(side='right',fill='y');self.details.pack(fill='both',expand=True)
        self.status=ttk.Label(w,wraplength=710);self.status.pack(fill='x',padx=8,pady=3)
        footer=ttk.Frame(w);footer.pack(fill='x',padx=8,pady=4)
        self.remove_button=ttk.Button(footer,text=t('Seçiliyi çıkar','Remove selected'),command=self.remove);self.remove_button.pack(side='left')
        self.json_button=ttk.Button(footer,text='JSON',command=lambda:self.save('json'));self.json_button.pack(side='left',padx=4)
        self.html_button=ttk.Button(footer,text='HTML',command=lambda:self.save('html'));self.html_button.pack(side='left')
        self.cancel_button=ttk.Button(footer,text=t('İptal','Cancel export'),command=self.stop.set,state='disabled');self.cancel_button.pack(side='left',padx=4)
        ttk.Button(footer,text=t('Kapat','Close'),command=self.close).pack(side='right')
        self.refresh();w.grab_set();self.timer=w.after(40,self.poll)

    def refresh(self):
        self.table.delete(*self.table.get_children())
        for i,item in enumerate(self.items):self.table.insert('','end',iid=str(i),values=(item['tool'],item['label'],item['source']['path']))
        self.status.configure(text=self.owner.t('Seçili bulgu: ','Selected findings: ')+str(len(self.items)))
        self.detail()

    def detail(self):
        selected=self.table.selection();item=self.items[int(selected[0])] if selected else None
        text=describe(item,self.owner.t(True,False))+'\n\n'+canonical(item) if item else ''
        self.details.configure(state='normal');self.details.delete('1.0','end');self.details.insert('1.0',text);self.details.configure(state='disabled')
        self.remove_button.configure(state='normal' if selected and not self.job else 'disabled')
        for b in (self.json_button,self.html_button):b.configure(state='normal' if self.items and not self.job else 'disabled')

    def remove(self):
        if self.job or not self.table.selection():return
        del self.items[int(self.table.selection()[0])];self.refresh()

    def save(self,fmt):
        if self.job or not self.items:return
        path=filedialog.asksaveasfilename(parent=self.window,defaultextension='.'+fmt,filetypes=[(fmt.upper(),'*.'+fmt)])
        if not path:return
        items=self.items[:];title=self.title.get();note=self.note.get('1.0','end-1c');q=self.queue;stop=self.stop;stop.clear()
        def work():
            try:q.put(('ok',export(items,path,fmt,title,note,stop.is_set)))
            except ScanCancelled:q.put(('cancel',None))
            except Exception as exc:q.put(('error',str(exc)))
        self.job=threading.Thread(target=work,daemon=True);self.job.start();self.detail();self.cancel_button.configure(state='normal')
        self.status.configure(text=self.owner.t('Kaynaklar doğrulanıyor…','Verifying sources…'))

    def poll(self):
        try:key,value=self.queue.get_nowait()
        except queue.Empty:pass
        else:
            self.job.join();self.job=None
            if self.closing:self.finish_close();return
            self.cancel_button.configure(state='disabled');self.detail()
            self.status.configure(text=('SHA256 '+value[1]+' | '+value[0]) if key=='ok' else self.owner.t('İptal edildi','Cancelled') if key=='cancel' else str(value))
        self.timer=self.window.after(40,self.poll)

    def close(self):
        self.closing=True;self.stop.set()
        if self.job:self.window.withdraw();return
        self.finish_close()

    def finish_close(self):
        if self.timer is not None:self.window.after_cancel(self.timer);self.timer=None
        self.window.destroy()
        if self.previous is not None and self.previous.winfo_exists():self.previous.grab_set()
