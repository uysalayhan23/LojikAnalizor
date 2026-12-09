"""Inline verified measurement memory for the existing LA05 Workbench."""
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
import threading
import queue
from pulse_search import ScanCancelled
import wave_bookmarks as memory
import wave_service as service
import wave_review as review
import wave_policy as policy
import wave_group_review as group_review
import wave_group_evidence as evidence
import wave_record_review as records
from wave_pair_compare_gui import PairComparisonPanel
from wave_pair_report_review_gui import PairReportReviewPanel


class BookmarkWorkbench:
    def init_bookmarks(self):
        self.bookmarks=[];self.bookmark_worker=None;self.bookmark_results=queue.Queue()
        bar=self.section_row('memory',padding=3)
        self.bookmark_choice=ttk.Combobox(bar,state='disabled',width=32);self.bookmark_choice.pack(side='left',fill='x',expand=True)
        self.bookmark_buttons={}
        for key,tr,en,fn in (('add','Ölçümü sakla','Keep pair',self.keep_pair),('restore','Geri aç','Restore',self.restore_pair),('import','İçe al','Import',self.import_pairs),('export','Dışa aktar','Export',self.export_pairs)):
            b=ttk.Button(bar,text=self.t(tr,en),command=fn);b.pack(side='left',padx=2);self.bookmark_buttons[key]=b
        notes=self.section_row('memory',padding=3)
        ttk.Label(notes,text=self.t('Etiket','Label')).pack(side='left')
        self.bookmark_label=ttk.Entry(notes,width=16);self.bookmark_label.pack(side='left',padx=2)
        ttk.Label(notes,text=self.t('Not','Note')).pack(side='left')
        self.bookmark_note=ttk.Entry(notes,width=22);self.bookmark_note.pack(side='left',fill='x',expand=True,padx=2)
        for key,tr,en,fn in (('annotate','Notu kaydet','Save note',self.annotate_pair),('relocate','Kaynağı eşleştir','Relink source',self.relocate_pair),('import_moved','Taşınmış JSON','Moved JSON',self.import_moved_pairs),('report','Servis CSV','Service CSV',self.report_pairs)):
            b=ttk.Button(notes,text=self.t(tr,en),command=fn);b.pack(side='left',padx=2);self.bookmark_buttons[key]=b
        self.review_policies={};self.review_results=[]
        rb=self.section_row('review',padding=3)
        self.review_group=ttk.Label(rb,width=24);self.review_group.pack(side='left')
        ttk.Label(rb,text='min/max µs').pack(side='left')
        self.review_min=ttk.Entry(rb,width=8);self.review_min.pack(side='left',padx=2)
        self.review_max=ttk.Entry(rb,width=8);self.review_max.pack(side='left',padx=2)
        for key,tr,en,fn in (('limits','Sınırı kaydet','Set limits',self.set_review_limits),('clear_limits','Kaldır','Clear',self.clear_review_limits),('review','Değerlendir','Review',self.review_pairs),('review_csv','Kabul CSV','Review CSV',self.export_review)):
            b=ttk.Button(rb,text=self.t(tr,en),command=fn);b.pack(side='left',padx=2);self.bookmark_buttons[key]=b
        pb=self.section_row('review',padding=3)
        self.policy_info=ttk.Label(pb);self.policy_info.pack(side='left',fill='x',expand=True)
        for key,tr,en,fn in (('policy_import','Profil aç','Load profile',self.import_policy),('policy_export','Profil kaydet','Save profile',self.export_policy),('policy_clear','Tüm sınırları kaldır','Clear all limits',self.clear_policy)):
            b=ttk.Button(pb,text=self.t(tr,en),command=fn);b.pack(side='left',padx=2);self.bookmark_buttons[key]=b
        gb=self.section_row('evidence',padding=3)
        self.group_rows=[];self.group_choice=ttk.Combobox(gb,state='disabled',width=30);self.group_choice.pack(side='left',fill='x',expand=True)
        self.group_choice.bind('<<ComboboxSelected>>',lambda e:self.refresh_bookmarks())
        self.group_detail=ttk.Label(gb);self.group_detail.pack(side='left',padx=3)
        b=ttk.Button(gb,text=self.t('En büyük sapmayı aç','Open worst deviation'),command=self.open_worst);b.pack(side='left');self.bookmark_buttons['worst']=b
        eb=self.section_row('evidence',padding=3)
        self.outside_rows=[];self.outside_choice=ttk.Combobox(eb,state='disabled',width=42);self.outside_choice.pack(side='left',fill='x',expand=True)
        self.outside_choice.bind('<<ComboboxSelected>>',lambda e:self.refresh_bookmarks())
        for key,tr,en,fn in (('ranked','Seçili sapmayı aç','Open selected deviation',self.open_ranked),('group_csv','Grup CSV','Group CSV',self.export_group)):
            b=ttk.Button(eb,text=self.t(tr,en),command=fn);b.pack(side='left',padx=2);self.bookmark_buttons[key]=b
        self.record_bar=ttk.Frame(self.section_frames['evidence'],padding=3)
        self.record_rows=[];self.record_items=[];self.record_snapshot=None;self.record_group=None
        self.record_choice=ttk.Combobox(self.record_bar,state='disabled',width=28);self.record_choice.grid(row=0,column=0,sticky='ew',padx=2)
        self.record_pair=ttk.Combobox(self.record_bar,state='disabled',width=28);self.record_pair.grid(row=0,column=1,sticky='ew',padx=2)
        self.record_choice.bind('<<ComboboxSelected>>',lambda e:self.refresh_bookmarks())
        self.record_pair.bind('<<ComboboxSelected>>',lambda e:self.refresh_bookmarks())
        for col,key,tr,en,fn in ((2,'record_open','Kayıt ölçümünü aç','Open record pair',self.open_record_pair),(3,'record_csv','Kayıt CSV','Record CSV',self.export_records)):
            b=ttk.Button(self.record_bar,text=self.t(tr,en),command=fn);b.grid(row=0,column=col,padx=2);self.bookmark_buttons[key]=b
        self.record_detail=ttk.Label(self.record_bar);self.record_detail.grid(row=1,column=0,columnspan=2,sticky='w',padx=2)
        self.record_identity=ttk.Entry(self.record_bar,state='readonly',width=28);self.record_identity.grid(row=1,column=2,columnspan=2,sticky='ew',padx=2)
        self.record_bar.columnconfigure(0,weight=1);self.record_bar.columnconfigure(1,weight=1)
        self.review_info=ttk.Label(self.section_frames['review'],padding=3,wraplength=1000);self.review_info.pack(fill='x')
        self.bookmark_choice.bind('<<ComboboxSelected>>',lambda e:self.load_annotation());self.load_annotation()
        self.pair_report_review=PairReportReviewPanel(self)
        self.pair_compare=PairComparisonPanel(self)
        self.section_resize()

    def import_policy(self):
        if self.worker or self.closing:return
        path=filedialog.askopenfilename(parent=self.window,filetypes=[('LA05 profile','*.json')])
        if path:
            existing=dict(self.review_policies)
            self.bookmark_start('policy_import',lambda stop:policy.merge(existing,policy.read(path,stop)))

    def export_policy(self):
        if self.worker or self.closing or not self.review_policies:return
        path=filedialog.asksaveasfilename(parent=self.window,defaultextension='.json',filetypes=[('LA05 profile','*.json')])
        if path:
            policies=dict(self.review_policies)
            self.bookmark_start('export',lambda stop:policy.export(policies,path,stop))

    def clear_policy(self):
        if self.worker or self.closing or not self.review_policies:return
        if not messagebox.askyesno('LA05',self.t('Tüm oturum tolerans sınırları kaldırılsın mı?','Clear all session tolerance limits?'),parent=self.window):return
        self.review_policies={};self.invalidate_review();self.load_review_group();self.refresh_bookmarks()

    def load_review_group(self):
        row=self.bookmark_selection();key=review.group(row) if row else None
        text=self.t('Etiketli grup seç','Select labeled group')
        if key and key[0].strip():
            label,ca,pa,cb,pb=key;text=f'{label[:16]} CH{ca+1}{"↑" if pa else "↓"}→CH{cb+1}{"↑" if pb else "↓"}'
        self.review_group.configure(text=text)
        bounds=self.review_policies.get(key,('',''))
        for w,val in zip((self.review_min,self.review_max),bounds):
            w.configure(state='normal');w.delete(0,'end');w.insert(0,str(val))
        self.update_review_info()

    def selected_group(self):
        i=self.group_choice.current()
        return self.group_rows[i] if 0<=i<len(self.group_rows) else None

    def rebuild_groups(self):
        previous=self.selected_group();key=previous['key'] if previous else None
        # Empty snapshot is NOT an observation of zero pairs.
        self.group_rows=group_review.summarize(self.review_results,self.review_policies) if self.review_results else []
        def label(g):
            name,ca,pa,cb,pb=g['key']
            return f'{name or self.t("Etiketsiz","Unlabeled")} | CH{ca+1}{"↑" if pa else "↓"}→CH{cb+1}{"↑" if pb else "↓"}'
        self.group_choice.configure(values=[label(g) for g in self.group_rows])
        if self.group_rows:self.group_choice.current(next((i for i,g in enumerate(self.group_rows) if g['key']==key),0))
        else:self.group_choice.set('')

    def open_worst(self):
        g=self.selected_group()
        if self.worker or self.closing or not g or g['worst'] is None:return
        self.open_group_pair(g['worst'],'worst')

    def selected_outside(self):
        i=self.outside_choice.current()
        return self.outside_rows[i] if 0<=i<len(self.outside_rows) else None

    def refresh_outside(self,g,ready):
        previous=self.selected_outside()
        ranked=evidence.rank(self.review_results,self.review_policies,g['key']) if g else []
        if ranked!=self.outside_rows:
            self.outside_rows=ranked
            self.outside_choice.configure(values=[f"#{r['rank']} Δ={r['deviation']:+d} µs | {Path(r['row']['path']).name} P{r['row']['page']+1} A{r['row']['a']}/B{r['row']['b']}" for r in ranked])
            if ranked:self.outside_choice.current(next((i for i,r in enumerate(ranked) if previous and r['row']==previous['row']),0))
            else:self.outside_choice.set('')
        self.outside_choice.configure(state='readonly' if ready and ranked else 'disabled')

    def open_ranked(self):
        item=self.selected_outside()
        if item:self.open_group_pair(item['row'],'ranked')

    def open_group_pair(self,row,kind):
        if self.worker or self.closing or row not in self.bookmarks:return
        if not self.confirm_pair_record(row):return
        self.bookmark_start(kind,lambda stop:(row,service.restore(row,stop)))

    def confirm_pair_record(self,row):
        if self.index is not None and Path(self.index.path).resolve()==Path(row['path']):return True
        return messagebox.askyesno('LA05',self.t('Farklı kaydı aç?\n','Open a different recording?\n')+row['path'],parent=self.window)

    def export_group(self):
        g=self.selected_group()
        if self.worker or self.closing or not g:return
        path=filedialog.asksaveasfilename(parent=self.window,defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if path:
            rows=tuple(self.bookmarks);policies=dict(self.review_policies);key=g['key']
            self.bookmark_start('group_export',lambda stop:evidence.report(rows,policies,key,path,stop))

    def selected_record(self):
        i=self.record_choice.current()
        return self.record_rows[i] if 0<=i<len(self.record_rows) else None

    def selected_record_pair(self):
        i=self.record_pair.current()
        return self.record_items[i] if 0<=i<len(self.record_items) else None

    def refresh_record_review(self,g,ready):
        key=g['key'] if g else None
        if self.record_snapshot is not self.review_results or self.record_group!=key:
            old=self.selected_record();identity=old['identity'] if old and self.record_group==key else None
            self.record_rows=records.compare(self.review_results,self.review_policies,key) if g else []
            self.record_snapshot=self.review_results;self.record_group=key
            self.record_choice.configure(values=[f"{i+1}. {Path(r['identity'][0]).name} [{r['identity'][1][:10]}]" for i,r in enumerate(self.record_rows)])
            if self.record_rows:self.record_choice.current(next((i for i,r in enumerate(self.record_rows) if r['identity']==identity),0))
            else:self.record_choice.set('')
        record=self.selected_record();items=record['items'] if record else []
        if items!=self.record_items:
            previous=self.selected_record_pair();self.record_items=items
            self.record_pair.configure(values=[f"P{r['row']['page']+1} A{r['row']['a']}/B{r['row']['b']} {r['row']['us']:+d} µs {r['status']}" for r in items])
            if items:self.record_pair.current(next((i for i,r in enumerate(items) if r==previous),next((i for i,r in enumerate(items) if r['row']==record['worst']),0)))
            else:self.record_pair.set('')
        if self.record_rows and not self.record_bar.winfo_manager():
            self.record_bar.pack(fill='x');self.window.after_idle(self.section_resize)
        elif not self.record_rows and self.record_bar.winfo_manager():
            self.record_bar.pack_forget();self.window.after_idle(self.section_resize)
        detail='';identity=''
        if record:
            detail=f"n={record['count']} | P/O/N={record['PASS']}/{record['OUTSIDE']}/{record['NOT_CONFIGURED']} | min/max={record['min']:+d}/{record['max']:+d} µs"
            if record['deviation'] is not None:detail+=f" | Δ={record['deviation']:+d} µs"
            identity=record['identity'][0]+' | SHA256 '+record['identity'][1]
        self.record_detail.configure(text=detail)
        if self.record_identity.get()!=identity:
            self.record_identity.configure(state='normal');self.record_identity.delete(0,'end');self.record_identity.insert(0,identity);self.record_identity.configure(state='readonly')
        for w,values in ((self.record_choice,self.record_rows),(self.record_pair,self.record_items)):w.configure(state='readonly' if ready and values else 'disabled')

    def open_record_pair(self):
        item=self.selected_record_pair()
        if item:self.open_group_pair(item['row'],'record_pair')

    def export_records(self):
        g=self.selected_group()
        if self.worker or self.closing or not g or not self.record_rows:return
        path=filedialog.asksaveasfilename(parent=self.window,defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if path:
            rows=tuple(self.bookmarks);policies=dict(self.review_policies);key=g['key']
            self.bookmark_start('record_export',lambda stop:records.report(rows,policies,key,path,stop))

    def update_review_info(self):
        self.rebuild_groups()
        if not self.review_results:
            self.review_info.configure(text=self.t('Nominal kabul: doğrulama gerekli','Nominal review: verification required'));return
        counts={k:sum(r['status']==k for r in self.review_results) for k in ('PASS','OUTSIDE','NOT_CONFIGURED')}
        row=self.bookmark_selection();result=next((r for r in self.review_results if r['row']==row),None)
        info=self.t('Doğrulanmış anlık sonuç','Verified snapshot')+' | '+' / '.join(f'{k}: {v}' for k,v in counts.items())
        if result:info+=f" | {row['us']:+d} µs: {result['status']}"
        self.review_info.configure(text=info)

    def invalidate_review(self):
        self.review_results=[];self.update_review_info()

    def set_review_limits(self):
        row=self.bookmark_selection()
        if self.worker or self.closing or not row or not row.get('label','').strip():return
        try:bounds=review.limits(int(self.review_min.get()),int(self.review_max.get()))
        except ValueError as exc:self.status.configure(text=str(exc));return
        key=review.group(row)
        try:
            updated=dict(self.review_policies);updated.pop(key,None)
            updated=policy.merge(updated,{key:bounds})
        except ValueError as exc:self.status.configure(text=str(exc));return
        if key in self.review_policies and self.review_policies[key]!=bounds:
            if not messagebox.askyesno('LA05',self.t('Bu grubun mevcut sınırları değiştirilsin mi?','Replace existing limits for this group?'),parent=self.window):return
        self.review_policies=updated;self.invalidate_review();self.load_review_group();self.refresh_bookmarks()

    def clear_review_limits(self):
        row=self.bookmark_selection()
        if self.worker or self.closing or not row:return
        self.review_policies.pop(review.group(row),None);self.invalidate_review();self.load_review_group();self.refresh_bookmarks()

    def review_pairs(self):
        if self.worker or not self.bookmarks:return
        rows=tuple(self.bookmarks);policies=dict(self.review_policies);self.invalidate_review()
        self.bookmark_start('review',lambda stop:review.review(rows,policies,stop))

    def export_review(self):
        if self.worker or not self.bookmarks:return
        path=filedialog.asksaveasfilename(parent=self.window,defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if path:
            rows=tuple(self.bookmarks);policies=dict(self.review_policies)
            self.bookmark_start('export',lambda stop:review.report(rows,policies,path,stop))

    def load_annotation(self):
        row=self.bookmark_selection() or {}
        for w,key in ((self.bookmark_label,'label'),(self.bookmark_note,'note')):
            w.configure(state='normal');w.delete(0,'end');w.insert(0,row.get(key,''))
        self.load_review_group();self.refresh_bookmarks()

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
        row=self.bookmark_selection();named=selected and bool(row.get('label','').strip())
        enabled.update(limits=named,clear_limits=named and review.group(row) in self.review_policies,review=ready and bool(self.bookmarks),review_csv=ready and bool(self.bookmarks))
        for w in (self.review_min,self.review_max):w.configure(state='normal' if named else 'disabled')
        matched=len(set(self.review_policies)&{review.group(r) for r in self.bookmarks})
        self.policy_info.configure(text=self.t('Profil grubu / eşleşen','Profile groups / matched')+f': {len(self.review_policies)} / {matched}')
        enabled.update(policy_import=ready,policy_export=ready and bool(self.review_policies),policy_clear=ready and bool(self.review_policies))
        g=self.selected_group();self.group_choice.configure(state='readonly' if ready and self.group_rows else 'disabled')
        self.refresh_outside(g,ready);self.refresh_record_review(g,ready)
        enabled.update(record_open=ready and self.selected_record_pair() is not None,record_csv=ready and bool(self.record_rows))
        enabled['worst']=ready and g is not None and g['worst'] is not None
        enabled.update(ranked=ready and self.selected_outside() is not None,group_csv=ready and g is not None)
        if g is None:detail=self.t('Grup özeti için değerlendir','Review for group summary')
        elif not g['count']:detail=self.t('Gözlenen ölçüm yok','No observed pairs')
        else:
            detail=f"n={g['count']} | P/O/N={g['PASS']}/{g['OUTSIDE']}/{g['NOT_CONFIGURED']} | min/max={g['min']:+d}/{g['max']:+d} µs"
            if g['deviation'] is not None:detail+=f" | Δ={g['deviation']:+d} µs"
        self.group_detail.configure(text=detail)
        for k,b in self.bookmark_buttons.items():b.configure(state='normal' if enabled[k] else 'disabled')
        if hasattr(self,'pair_compare'):self.pair_compare.refresh()
        if hasattr(self,'pair_report_review'):self.pair_report_review.refresh()
        self.section_resize()

    def show_bookmarks(self,rows,selected=None):
        self.bookmarks=rows
        self.invalidate_review()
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
        self.cycle_marker=None
        j=self.active_jump
        if j and (j.path!=row['path'] or j.sha256!=row['sha256'] or j.page!=row['page']):self.active_jump=None
        self.index=index;self.page_no=row['page'];self.segments=segments;self.cursors=[row['a'],row['b']]
        self.pair_mode.current(1);self.edge_mode.current(1)
        for i,key in enumerate(('a','b')):
            self.pair_channels[i].current(row['c'+key]);self.pair_polarities[i].current(1 if row['p'+key] else 2)
        self.draw();self.status.configure(text=self.t('Doğrulanmış ölçüm','Verified measurement')+f" | P{row['page']+1} | SHA256 {row['sha256']}")

    def install_cycle(self, row, index, segments, selected):
        # Reuse the existing observed-pair navigation without saving a bookmark.
        self.install_pair(row, index, segments)
        a, b, c = selected['ticks']
        view = self.current_view()
        pad = max(1, (c-a)//20)
        view.position(a-pad, c-a+2*pad)
        channel = selected['channel']
        self.channel.set(channel)
        self.remember_cycle_marker(row, selected)
        self.draw()
        hidden = self.hidden_note(((f'CH{channel}', channel-1),))
        self.status.configure(text=self.t('Doğrulanmış nominal çevrim', 'Verified nominal cycle') +
                              f" | P{row['page']+1} CH{channel} ↑{a} ↓{b} ↑{c} | HIGH {selected['high_us']} / LOW {selected['low_us']} µs | T {selected['total_us']} µs | SHA256 {row['sha256']}" + hidden)

    def poll(self):
        if getattr(self,'bookmark_worker',None) is not None and not self.bookmark_worker.is_alive():
            self.bookmark_worker.join();self.bookmark_worker=self.worker=None
            kind,key,value=self.bookmark_results.get_nowait()
            if not self.closing:
                try:
                    if key=='ok' and (kind in ('export','group_export','record_export','pair_report') or not self.stop.is_set()):
                        if kind in ('restore','worst','ranked','record_pair','pair_compare_open'):
                            if kind=='pair_compare_open':self.pair_compare.validate_navigation()
                            self.install_pair(value[0],*value[1])
                            if kind in ('worst','ranked','record_pair','pair_compare_open'):
                                self.bookmark_choice.current(self.bookmarks.index(value[0]));self.load_annotation()
                        elif kind=='pair_report_open':
                            self.pair_report_review.install_navigation(value)
                        elif kind=='pair_report_cycle':
                            self.pair_report_review.install_cycle_navigation(value)
                        elif kind=='pair_report_neighbor':
                            self.pair_report_review.install_neighbor_navigation(value)
                        elif kind=='pair_report_review':
                            self.pair_report_review.install(value);self.status.configure(text=self.t('Rapor ve iki kaynak doğrulandı','Report and both sources verified'))
                        elif kind=='pair_report':
                            path,digest=value;self.status.configure(text=self.t('Karşılaştırma raporu kaydedildi','Comparison report saved')+f' | {path} | SHA256 {digest}')
                        elif kind=='pair_compare':
                            self.pair_compare.install(value);self.status.configure(text=self.t('İki ölçüm doğrulandı','Two saved pairs verified'))
                        elif kind=='add':self.show_bookmarks(service.merge(self.bookmarks,[value]));self.status.configure(text=self.t('Ölçüm saklandı','Pair kept'))
                        elif kind=='policy_import':self.review_policies=value;self.invalidate_review();self.load_review_group();self.status.configure(text=self.t('Tolerans profili alındı','Tolerance profile loaded'))
                        elif kind=='review':self.review_results=value;self.update_review_info();self.status.configure(text=self.t('Nominal kabul doğrulandı','Nominal review verified'))
                        elif kind in ('import','relocate'):self.show_bookmarks(value);self.status.configure(text=self.t('Ölçümler doğrulandı','Bookmarks verified'))
                        else:self.status.configure(text=self.t('Dışa aktarıldı','Exported')+f' | {value}')
                    elif key=='cancel' or self.stop.is_set():
                        if kind in ('pair_report_review','pair_report_open','pair_report_cycle','pair_report_neighbor'):self.pair_report_review.invalidate(self.t('İnceleme iptal edildi','Inspection cancelled'))
                        if kind in ('pair_compare','pair_compare_open','pair_report'):self.pair_compare.invalidate()
                        self.status.configure(text=self.t('İptal edildi','Cancelled'))
                    else:
                        if kind in ('pair_report_review','pair_report_open','pair_report_cycle','pair_report_neighbor'):self.pair_report_review.invalidate(self.t('Rapor doğrulanamadı: ','Report verification failed: ')+str(value))
                        if kind in ('pair_compare','pair_compare_open','pair_report'):self.pair_compare.invalidate()
                        if kind in ('worst','ranked','group_export','record_pair','record_export'):self.invalidate_review()
                        self.status.configure(text=value)
                except (ValueError,OSError) as exc:
                    if kind in ('pair_report_review','pair_report_open','pair_report_cycle','pair_report_neighbor'):self.pair_report_review.invalidate(self.t('Rapor doğrulanamadı: ','Report verification failed: ')+str(exc))
                    if kind in ('pair_compare','pair_compare_open','pair_report'):self.pair_compare.invalidate()
                    if kind in ('worst','ranked','group_export','record_pair','record_export'):self.invalidate_review()
                    self.status.configure(text=str(exc))
                for b in self.controls:b.configure(state='normal')
        if not self.closing:self.refresh_bookmarks()
        super().poll()
