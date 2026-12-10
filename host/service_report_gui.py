"""Selected evidence basket and explicit report export in the owning LA05 workbench."""
import queue
import threading
import tkinter as tk
from tkinter import ttk,filedialog
from service_report import add,canonical,describe,export
from pulse_search import ScanCancelled
import service_review as review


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
        self.review_text='';self.selection_key=None;self.request=None;self.selection_epoch=0
        self.window=w=tk.Toplevel(parent);w.title(t('LA05 — Kayıt inceleme ve servis raporu','LA05 — Recording review and service report'));w.transient(parent)
        w.geometry(f'{min(760,w.winfo_screenwidth()-30)}x{min(550,w.winfo_screenheight()-40)}+10+10')
        w.protocol('WM_DELETE_WINDOW',self.close);w.bind('<Escape>',lambda e:self.close());w.bind('<Destroy>',lambda e:self.stop.set() if e.widget is w else None,add='+')
        ttk.Label(w,text=t('1. Kaynağı doğrula → 2. Bulguyu ve konumu seç → 3. Ana dalgada Konumu aç veya raporu dışa aktar.\nYalnız gözlenen veri; nominal zaman; arıza hükmü değil. Sepet bu oturuma ait.',
                            '1. Verify source → 2. Select finding and location → 3. Open location in main wave or export report.\nObserved data only; nominal time; not a fault verdict. Session-only basket.'),wraplength=710).pack(fill='x',padx=8,pady=4)
        header=ttk.Frame(w);header.pack(fill='x',padx=8)
        ttk.Label(header,text=t('Başlık','Title')).pack(side='left');self.title=tk.StringVar(w,value='LA05');ttk.Entry(header,textvariable=self.title).pack(side='left',fill='x',expand=True,padx=5)
        ttk.Label(w,text=t('Operatör notu (ölçüm kanıtı değildir)','Operator note (not measurement evidence)')).pack(anchor='w',padx=8)
        self.note=tk.Text(w,height=2,wrap='word');self.note.pack(fill='x',padx=8)
        frame=ttk.Frame(w);frame.pack(fill='both',expand=True,padx=8,pady=4)
        self.table=ttk.Treeview(frame,columns=('tool','finding','source'),show='headings',selectmode='browse',height=4)
        for key,label,width in (('tool',t('Araç','Tool'),60),('finding',t('Bulgu','Finding'),275),('source',t('Kaynak','Source'),310)):
            self.table.heading(key,text=label);self.table.column(key,width=width,minwidth=35)
        y=ttk.Scrollbar(frame,orient='vertical',command=self.table.yview);self.table.configure(yscrollcommand=y.set);self.table.pack(side='left',fill='both',expand=True);y.pack(side='right',fill='y')
        self.table.bind('<<TreeviewSelect>>',lambda e:self.detail())
        checks=ttk.Frame(w);checks.pack(fill='x',padx=8,pady=(0,3))
        self.current_button=ttk.Button(checks,text=t('Aktif kaydı doğrula','Verify active recording'),command=lambda:self.check_source(False));self.current_button.pack(side='left')
        self.source_button=ttk.Button(checks,text=t('Bulgu kaynağını doğrula','Verify finding source'),command=lambda:self.check_source(True));self.source_button.pack(side='left',padx=4)
        navigation=ttk.Frame(w);navigation.pack(fill='x',padx=8,pady=(0,3))
        self.point_choice=ttk.Combobox(navigation,state='disabled',width=34);self.point_choice.pack(side='left',fill='x',expand=True)
        self.stage_button=ttk.Button(navigation,text=t('Ana dalga için hazırla','Stage for main wave'),command=self.stage);self.stage_button.pack(side='right',padx=(4,0))
        self.point_choice.bind('<<ComboboxSelected>>',lambda e:self.detail())
        detail=ttk.Frame(w);detail.pack(fill='both',expand=True,padx=8);self.details=tk.Text(detail,height=4,wrap='char',state='disabled',font='TkDefaultFont')
        sy=ttk.Scrollbar(detail,orient='vertical',command=self.details.yview);self.details.configure(yscrollcommand=sy.set);sy.pack(side='right',fill='y');self.details.pack(fill='both',expand=True)
        self.status=ttk.Label(w,wraplength=710);self.status.pack(fill='x',padx=8,pady=3)
        footer=ttk.Frame(w);footer.pack(fill='x',padx=8,pady=4)
        self.remove_button=ttk.Button(footer,text=t('Seçiliyi çıkar','Remove selected'),command=self.remove);self.remove_button.pack(side='left')
        self.json_button=ttk.Button(footer,text='JSON',command=lambda:self.save('json'));self.json_button.pack(side='left',padx=4)
        self.html_button=ttk.Button(footer,text='HTML',command=lambda:self.save('html'));self.html_button.pack(side='left')
        self.cancel_button=ttk.Button(footer,text=t('İptal','Cancel'),command=self.stop.set,state='disabled');self.cancel_button.pack(side='left',padx=4)
        ttk.Button(footer,text=t('Kapat','Close'),command=self.close).pack(side='right')
        self.refresh();w.grab_set();self.timer=w.after(40,self.poll)

    def refresh(self):
        self.selection_key=None;self.review_text=''
        self.table.delete(*self.table.get_children())
        for i,item in enumerate(self.items):self.table.insert('','end',iid=str(i),values=(item['tool'],item['label'],item['source']['path']))
        self.status.configure(text=self.owner.t('Seçili bulgu: ','Selected findings: ')+str(len(self.items)))
        self.detail()

    def selection(self):
        rows=self.table.selection()
        return int(rows[0]) if rows else None

    def detail(self):
        ordinal=self.selection();item=self.items[ordinal] if ordinal is not None else None
        t=self.owner.t;tr=t(True,False)
        points=item['points'] if item is not None else []
        if ordinal!=self.selection_key:
            self.selection_key=ordinal;self.review_text='';self.selection_epoch+=1
            self.point_choice.configure(values=tuple(review.point_label(p,tr) for p in points))
            if points:self.point_choice.current(0)
            else:self.point_choice.set('')
        elif not points:self.point_choice.configure(values=());self.point_choice.set('')
        busy=self.job is not None
        self.point_choice.configure(state='readonly' if points and not busy else 'disabled')
        self.stage_button.configure(state='normal' if points and self.point_choice.current()>=0 and not busy else 'disabled')
        self.current_button.configure(state='normal' if self.owner.index is not None and not busy else 'disabled')
        self.source_button.configure(state='normal' if item is not None and not busy else 'disabled')
        text=describe(item,tr)+'\n\n'+canonical(item) if item is not None else t('Aktif kayıt varsa doğrulayın; tanılama araçlarından bulgu ekleyebilirsiniz.','Verify the active recording if available; add findings from the diagnostic tools.')
        if item is not None and not points:
            text=t('Bu bulgu bir kapsam özetidir; tekil gözlenen konum yok. Sahte konum oluşturulmaz.','This finding is a scope summary; no individual observed location. No point is invented.')+'\n\n'+text
        if self.review_text:text=self.review_text+'\n\n'+text
        self.details.configure(state='normal');self.details.delete('1.0','end');self.details.insert('1.0',text);self.details.configure(state='disabled')
        self.remove_button.configure(state='normal' if item is not None and not busy else 'disabled')
        for b in (self.json_button,self.html_button):b.configure(state='normal' if self.items and not busy else 'disabled')

    def review_job(self, kind, action, context):
        if self.job or self.owner.worker or self.owner.closing:return
        self.review_text='';self.request=(*context,self.selection_epoch);self.stop.clear();q=self.queue;stop=self.stop
        def work():
            try:q.put((kind,action(stop.is_set)))
            except ScanCancelled:q.put(('cancel',None))
            except Exception as exc:q.put(('error',str(exc)))
        self.job=threading.Thread(target=work,daemon=True);self.job.start();self.detail();self.cancel_button.configure(state='normal')
        self.status.configure(text=self.owner.t('Kaynak ve gözlem sınırı doğrulanıyor…','Verifying source and observed scope…'))

    def check_source(self, selected):
        if self.job:return
        ordinal=self.selection()
        if selected:
            if ordinal is None:return
            item=self.items[ordinal]
            self.review_job('review',lambda cancelled:review.selected(item,cancelled),(ordinal,item,None))
        else:
            index=self.owner.index
            if index is None:return
            self.review_job('review',lambda cancelled:review.current(index,cancelled),(ordinal,None,index))

    def stage(self):
        if self.job:return
        ordinal=self.selection();point=self.point_choice.current();t=self.owner.t
        if ordinal is None or point<0:return
        if self.owner.pending_jump is not None:
            self.status.configure(text=t('Önce ana dalgadaki bekleyen konumu uygulayın veya iptal edin.','Apply or discard the pending location in the main wave first.'));return
        item=self.items[ordinal]
        self.review_job('stage',lambda cancelled:review.ticket(item,point,ordinal+1,cancelled),(ordinal,item,None))

    def same_request(self):
        if self.request is None:return False
        ordinal,item,index,epoch=self.request
        return (self.selection_epoch==epoch and self.selection()==ordinal and (item is None or
                (ordinal is not None and ordinal<len(self.items) and self.items[ordinal] is item)) and
                (index is None or self.owner.index is index))

    def remove(self):
        if self.job or not self.table.selection():return
        del self.items[int(self.table.selection()[0])];self.refresh()

    def save(self,fmt):
        if self.job or not self.items:return
        path=filedialog.asksaveasfilename(parent=self.window,defaultextension='.'+fmt,filetypes=[(fmt.upper(),'*.'+fmt)])
        if not path:return
        self.request=None;items=self.items[:];title=self.title.get();note=self.note.get('1.0','end-1c');q=self.queue;stop=self.stop;stop.clear()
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
            self.cancel_button.configure(state='disabled');t=self.owner.t
            if key in ('review','stage'):
                if self.stop.is_set():
                    self.status.configure(text=t('İptal edildi','Cancelled'))
                elif not self.same_request() or self.owner.closing or self.owner.worker:
                    self.status.configure(text=t('Seçim veya çalışma bağlamı değişti; yeniden doğrulayın.','Selection or workbench context changed; verify again.'))
                elif key=='review':
                    self.review_text=review.describe(value,t(True,False))
                    self.status.configure(text=t('Kaynak SHA256 ve gözlenen kapsam doğrulandı.','Source SHA256 and observed scope verified.'))
                elif self.owner.pending_jump is not None or not self.owner.stage_jump(value):
                    self.status.configure(text=t('Ana dalga meşgul veya bekleyen konum var.','Main wave busy or a location is pending.'))
                else:
                    self.finish_close();return
            else:
                self.status.configure(text=('SHA256 '+value[1]+' | '+value[0]) if key=='ok' else t('İptal edildi','Cancelled') if key=='cancel' else str(value))
            self.request=None;self.detail()
        self.timer=self.window.after(40,self.poll)

    def close(self):
        self.closing=True;self.stop.set()
        if self.job:self.window.withdraw();return
        self.finish_close()

    def finish_close(self):
        if self.timer is not None:self.window.after_cancel(self.timer);self.timer=None
        self.window.destroy()
        if self.previous is not None and self.previous.winfo_exists():self.previous.grab_set()
