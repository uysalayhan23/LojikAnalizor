"""R43-R2: comparative report window for the R43 step timing tool."""
import queue
import tkinter as tk
from tkinter import filedialog
from cycle_step_trend_gui import TrendApp
from cycle_step_report_controls import ReportControls
from session_index import SessionIndex
import cycle_step_report as report
import cycle_step_trend as trend


class ReportTrendApp(TrendApp):
    def __init__(self, root, language, evidence, target=''):
        self.report_controls=None;self.burden_button=None;self.point_items={}
        super().__init__(root,language,evidence,target)
        root.title(self.t('Çevrim trend raporu','Cycle trend report'))
        root.geometry('1250x920')
        self.report_controls=ReportControls(root,self.tr,self.navigate_observation,self.save_csv,self.reset)
        self.report_controls.pack(fill='x',before=self.graph)
        from tkinter import ttk
        self.burden_button=ttk.Button(root,text=self.t('Gecikme yükü','Delay burden'),command=self.open_burden)
        self.burden_button.pack(fill='x',before=self.graph)
        self.graph.bind('<Button-1>',self.graph_clicked)
        self.refresh()

    def reset(self):
        super().reset()
        if self.report_controls is not None:self.report_controls.set_snapshot(None)

    def refresh(self):
        super().refresh()
        if self.report_controls is not None:self.report_controls.set_busy(bool(self.job))
        if self.burden_button is not None:self.burden_button.configure(state='normal' if not self.job and self.result else 'disabled')

    def open_burden(self):
        if self.job or not self.result:return
        from cycle_step_burden_gui import open_burden
        open_burden(self.root,'TR' if self.tr else 'EN',self.evidence,self.path,self.result)

    def analyze(self):
        if self.job or not 2<=len(self.paths)<=trend.MAX_TARGETS:return
        paths=self.paths;seq=self.keys[self.variant.current()];ordinal=int(self.ordinal.get());evidence=self.evidence
        threshold=int(self.report_controls.threshold.get());self.reset()
        self.launch(lambda stop:('result',(paths,dict(report.compare([SessionIndex(p) for p in paths],evidence,seq,ordinal,threshold,stop),model=evidence['model']))))

    def render(self):
        super().render();self.report_controls.set_snapshot(self.result)
        if self.result['reports']:
            self.rows.selection_set('0');self.selection_changed()

    def selection_changed(self):
        if self.report_controls is None or self.report_controls.record!=self.selected():
            super().selection_changed()
            if self.report_controls is not None:self.report_controls.set_record(self.selected())
            self.mark_onset()
        else:self.refresh()

    def plot(self):
        super().plot();self.point_items={}
        if not self.result:return
        items=[item for item in self.graph.find_all() if self.graph.type(item)=='oval']
        points=[(i,p['occurrence']) for i,r in enumerate(self.result['reports']) for p in r['points']]
        if len(items)==len(points):self.point_items=dict(zip(items,points))
        self.mark_onset()

    def mark_onset(self):
        c=self.graph;c.delete('onset_marker')
        i=self.selected()
        if i is None or not self.result:return
        onset=self.result['reports'][i].get('onset')
        if not onset:return
        n=max([1]+[r['n'] for r in self.result['reports']]);w=max(100,c.winfo_width());h=max(100,c.winfo_height())
        left=55;right=max(left+1,w-20);top=30;bottom=max(top+1,h-45)
        for key,color in (('start','#b45309'),('confirmed','#b91c1c')):
            rank=onset[key]['occurrence'];x=left+(right-left)*(rank-1)/max(1,n-1)
            c.create_line(x,top,x,bottom,fill=color,dash=(5,3),tags='onset_marker')
        # Markers represent observed ranks even if their middle plot points were omitted.
        c.create_text(left,top+3,anchor='nw',fill='#92400e',text=self.t('Başlangıç','Onset')+f" #{onset['start']['occurrence']} / "+self.t('Doğrulama','Confirmation')+f" #{onset['confirmed']['occurrence']}",tags='onset_marker')

    def graph_clicked(self,event):
        if self.job or not self.result:return
        c=self.graph;x,y=c.canvasx(event.x),c.canvasy(event.y)
        hits=[i for i in c.find_overlapping(x-7,y-7,x+7,y+7) if i in self.point_items]
        if not hits:return
        current=self.selected()
        def distance(item):
            x0,y0,x1,y1=c.coords(item);record,rank=self.point_items[item]
            return ((x-(x0+x1)/2)**2+(y-(y0+y1)/2)**2,record!=current,record,rank)
        i,rank=self.point_items[min(hits,key=distance)]
        self.rows.selection_set(str(i));self.selection_changed()
        if self.report_controls.select_occurrence(rank):self.report_controls.go_point()

    def navigate_observation(self,i,kind,key,which):
        if self.job or self.result is None or i!=self.selected():return
        p=self.path[i];snapshot=self.result;self.clear_wave()
        if kind=='point':
            self.launch(lambda stop:('wave',(i,report.locate_point(SessionIndex(p),snapshot,i,key,which,stop))))
        elif kind=='onset':
            r=snapshot['reports'][i];row=r['onset'][key]
            self.launch(lambda stop:('wave',(i,trend.locate(SessionIndex(p),r,row,which,stop))))

    def save_csv(self):
        if self.job or self.result is None:return
        destination=filedialog.asksaveasfilename(parent=self.root,defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if not destination:return
        snapshot={k:v for k,v in self.result.items() if k!='model'};paths=self.path;evidence=self.evidence
        self.launch(lambda stop:('export',report.export([SessionIndex(p) for p in paths],evidence,snapshot,destination,stop)))

    def poll(self):
        self.timer=None
        while True:
            try:k,v=self.messages.get_nowait()
            except queue.Empty:break
            self.job.join();self.job=None
            if k=='export':self.info.configure(text=self.t('CSV kaydedildi; gözlem sayısı: ','CSV saved; observation count: ')+str(v))
            elif self.stop.is_set() or k=='cancel':self.info.configure(text=self.t('İptal edildi','Cancelled'))
            elif k=='error':self.info.configure(text=v)
            elif k=='result':self.path,self.result=v;self.render();self.info.configure(text=self.t('Teşhis hazır','Diagnosis ready'))
            elif k=='wave':
                request,wave=v
                if request==self.selected():self.wave=wave;self.draw();self.info.configure(text=self.t('Doğrulanan kayıt görüntüsü','Verified recording snapshot'))
                else:self.info.configure(text=self.t('Seçim değişti','Selection changed'))
            self.refresh()
        self.timer=self.root.after(40,self.poll)


def open_report(parent,language,evidence,target=''):
    """Modal entry from the R43 step timing window."""
    previous=parent.grab_current();child=tk.Toplevel(parent);child.transient(parent)
    try:
        ReportTrendApp(child,language,evidence,target);child.grab_set();parent.wait_window(child)
    finally:
        if child.winfo_exists():child.destroy()
        if previous is not None and previous.winfo_exists():previous.grab_set()


def main():
    """Independent launcher with real original R42 sources (no fabricated model)."""
    import argparse
    import multi_cycle_reference as multi
    import cycle_step_timing as step
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model',required=True);parser.add_argument('--reference',nargs='+',required=True)
    parser.add_argument('--target',default='');parser.add_argument('--en',action='store_true');args=parser.parse_args()
    model=multi.load(args.model);evidence=step.learn([SessionIndex(p) for p in args.reference],model)
    root=tk.Tk();ReportTrendApp(root,'EN' if args.en else 'TR',evidence,args.target);root.mainloop()


if __name__=='__main__':main()
