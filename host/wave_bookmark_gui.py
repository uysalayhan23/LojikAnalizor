"""Inline verified measurement memory for the existing LA05 Workbench."""
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
import threading
import queue
from pulse_search import ScanCancelled
import wave_bookmarks as memory
import wave_service as service


class BookmarkWorkbench:
    def init_bookmarks(self):
        self.bookmarks=[];self.bookmark_worker=None;self.bookmark_results=queue.Queue()
        bar=ttk.Frame(self.window,padding=3);bar.pack(fill='x',before=self.canvas)
        self.bookmark_choice=ttk.Combobox(bar,state='disabled',width=32);self.bookmark_choice.pack(side='left',fill='x',expand=True)
        self.bookmark_buttons={}
        for key,tr,en,fn in (('add','Ölçümü sakla','Keep pair',self.keep_pair),('restore','Geri aç','Restore',self.restore_pair),('import','İçe al','Import',self.import_pairs),('export','Dışa aktar','Export',self.export_pairs)):
            b=ttk.Button(bar,text=self.t(tr,en),command=fn);b.pack(side='left',padx=2);self.bookmark_buttons[key]=b
        notes=ttk.Frame(self.window,padding=3);notes.pack(fill='x',before=self.canvas)
        ttk.Label(notes,text=self.t('Etiket','Label')).pack(side='left')
        self.bookmark_label=ttk.Entry(notes,width=16);self.bookmark_label.pack(side='left',padx=2)
        ttk.Label(notes,text=self.t('Not','Note')).pack(side='left')
        self.bookmark_note=ttk.Entry(notes,width=22);self.bookmark_note.pack(side='left',fill='x',expand=True,padx=2)
        for key,tr,en,fn in (('annotate','Notu kaydet','Save note',self.annotate_pair),('relocate','Kaynağı eşleştir','Relink source',self.relocate_pair),('import_moved','Taşınmış JSON','Moved JSON',self.import_moved_pairs),('report','Servis CSV','Service CSV',self.report_pairs)):
            b=ttk.Button(notes,text=self.t(tr,en),command=fn);b.pack(side='left',padx=2);self.bookmark_buttons[key]=b
        self.bookmark_choice.bind('<<ComboboxSelected>>',lambda e:self.load_annotation());self.load_annotation()

    def load_annotation(self):
        row=self.bookmark_selection() or {}
        for w,key in ((self.bookmark_label,'label'),(self.bookmark_note,'note')):
            w.configure(state='normal');w.delete(0,'end');w.insert(0,row.get(key,''))
        self.refresh_bookmarks()

    def annotate_pair(self):
        if self.worker or self.closing:return
        row=self.bookmark_selection()
        if row is None:return
        i=self.bookmark_choice.current()
        try:updated=service.annotate(row,self.bookmark_label.get(),self.bookmark_note.get())
        except ValueError as exc:self.status.configure(text=str(exc));return
        rows=list(self.bookmarks);rows[i]=updated;self.show_bookmarks(rows,i)
        self.status.configure(text=self.t('Kullanıcı notu saklandı','User note saved'))

    def relocate_pair(self):
        row=self.bookmark_selection()
        if self.worker or not row:return
        path=filedialog.askopenfilename(parent=self.window,title=self.t('Birebir kaynak dosyayı seç','Select exact source recording'))
        if path:
            rows=list(self.bookmarks);i=self.bookmark_choice.current()
            def work(stop):
                rows[i]=service.relocate(row,path,stop)
                return service.merge([],rows)
            self.bookmark_start('relocate',work)

    def import_moved_pairs(self):
        if self.worker:return
        path=filedialog.askopenfilename(parent=self.window,filetypes=[('LA05 JSON','*.json')])
        if not path:return
        replacement=filedialog.askopenfilename(parent=self.window,title=self.t('Aynı SHA256 kaynak dosyasını seç','Select source with identical SHA256'))
        if replacement:
            existing=tuple(self.bookmarks)
            self.bookmark_start('import',lambda stop:service.merge(existing,service.read(path,stop,replacement)))

    def report_pairs(self):
        if self.worker or not self.bookmarks:return
        path=filedialog.asksaveasfilename(parent=self.window,defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if path:
            rows=tuple(self.bookmarks)
            self.bookmark_start('export',lambda stop:service.report(rows,path,stop))

    def bookmark_selection(self):
        i=self.bookmark_choice.current()
        return self.bookmarks[i] if 0<=i<len(self.bookmarks) else None

    def bookmark_pair(self):
        if not self.index or not self.independent_pair() or not self.current_view():return None
        a,b=self.cursors;ca,cb=(self.edge_channel(i) for i in (0,1));pa,pb=(self.edge_filter(i) for i in (0,1))
        try:self.edge_index.pair(a,b,ca,cb,pa,pb)
        except ValueError:return None
        return self.index,self.page_no,tuple(self.segments),a,b,ca,cb,pa,pb

    def refresh_bookmarks(self):
        if not hasattr(self,'bookmark_buttons'):return
        ready=not self.worker and not self.closing
        self.bookmark_choice.configure(state='readonly' if ready and self.bookmarks else 'disabled')
        enabled={'add':ready and len(self.bookmarks)<memory.LIMIT and self.bookmark_pair() is not None,'restore':ready and self.bookmark_selection() is not None,'import':ready,'export':ready and bool(self.bookmarks)}
        selected=ready and self.bookmark_selection() is not None
        enabled.update(annotate=selected,relocate=selected,import_moved=ready,report=ready and bool(self.bookmarks))
        for w in (self.bookmark_label,self.bookmark_note):w.configure(state='normal' if selected else 'disabled')
        for k,b in self.bookmark_buttons.items():b.configure(state='normal' if enabled[k] else 'disabled')

    def show_bookmarks(self,rows,selected=None):
        self.bookmarks=rows
        arrow=lambda p:'↑' if p else '↓'
        self.bookmark_choice.configure(values=[f"{i+1}. {r.get('label','') or Path(r['path']).name} P{r['page']+1} CH{r['ca']+1}{arrow(r['pa'])}→CH{r['cb']+1}{arrow(r['pb'])} {r['us']:+d}µs" for i,r in enumerate(rows)])
        if rows:self.bookmark_choice.current(len(rows)-1 if selected is None else selected)
        self.load_annotation()

    def bookmark_start(self,kind,fn):
        if self.worker or self.closing or self.window.grab_current() not in (None,self.window):return
        self.stop.clear()
        def work():
            try:self.bookmark_results.put((kind,'ok',fn(self.stop.is_set)))
            except ScanCancelled:self.bookmark_results.put((kind,'cancel',None))
            except Exception as exc:self.bookmark_results.put((kind,'error',str(exc)))
        self.bookmark_worker=self.worker=threading.Thread(target=work,daemon=True)
        for b in self.controls:b.configure(state='disabled')
        self.refresh_bookmarks();self.status.configure(text=self.t('Ölçüm kaynağı doğrulanıyor…','Verifying measurement source…'));self.worker.start()

    def keep_pair(self):
        if self.worker or len(self.bookmarks)>=memory.LIMIT:return
        args=self.bookmark_pair()
        if args:self.bookmark_start('add',lambda stop:memory.capture(*args,stop))

    def restore_pair(self):
        row=self.bookmark_selection()
        if self.worker or not row:return
        if self.index is None or Path(self.index.path).resolve()!=Path(row['path']):
            if not messagebox.askyesno('LA05',self.t('Farklı kaydı aç?\n','Open a different recording?\n')+row['path'],parent=self.window):return
        self.bookmark_start('restore',lambda stop:(row,service.restore(row,stop)))

    def import_pairs(self):
        if self.worker:return
        path=filedialog.askopenfilename(parent=self.window,filetypes=[('LA05 JSON','*.json')])
        if path:
            existing=tuple(self.bookmarks)
            self.bookmark_start('import',lambda stop:service.merge(existing,service.read(path,stop)))

    def export_pairs(self):
        if self.worker or not self.bookmarks:return
        path=filedialog.asksaveasfilename(parent=self.window,defaultextension='.json',filetypes=[('LA05 JSON','*.json')])
        if path:
            rows=tuple(self.bookmarks)
            self.bookmark_start('export',lambda stop:service.export(rows,path,stop))

    def install_pair(self,row,index,segments):
        memory.live(index)
        j=self.active_jump
        if j and (j.path!=row['path'] or j.sha256!=row['sha256'] or j.page!=row['page']):self.active_jump=None
        self.index=index;self.page_no=row['page'];self.segments=segments;self.cursors=[row['a'],row['b']]
        self.pair_mode.current(1);self.edge_mode.current(1)
        for i,key in enumerate(('a','b')):
            self.pair_channels[i].current(row['c'+key]);self.pair_polarities[i].current(1 if row['p'+key] else 2)
        self.draw();self.status.configure(text=self.t('Doğrulanmış ölçüm','Verified measurement')+f" | P{row['page']+1} | SHA256 {row['sha256']}")

    def poll(self):
        if getattr(self,'bookmark_worker',None) is not None and not self.bookmark_worker.is_alive():
            self.bookmark_worker.join();self.bookmark_worker=self.worker=None
            kind,key,value=self.bookmark_results.get_nowait()
            if not self.closing:
                try:
                    if key=='ok' and (kind=='export' or not self.stop.is_set()):
                        if kind=='restore':self.install_pair(value[0],*value[1])
                        elif kind=='add':self.show_bookmarks(service.merge(self.bookmarks,[value]));self.status.configure(text=self.t('Ölçüm saklandı','Pair kept'))
                        elif kind in ('import','relocate'):self.show_bookmarks(value);self.status.configure(text=self.t('Ölçümler doğrulandı','Bookmarks verified'))
                        else:self.status.configure(text=self.t('Dışa aktarıldı','Exported')+f' | {value}')
                    elif key=='cancel' or self.stop.is_set():self.status.configure(text=self.t('İptal edildi','Cancelled'))
                    else:self.status.configure(text=value)
                except (ValueError,OSError) as exc:self.status.configure(text=str(exc))
                for b in self.controls:b.configure(state='normal')
        if not self.closing:self.refresh_bookmarks()
        super().poll()
