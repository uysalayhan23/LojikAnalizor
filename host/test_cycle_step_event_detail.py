"""R43-R6: actual LA04 context and all-filtered export, including omitted rows."""
import copy
import csv
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from test_cycle_step_report_integration import recording
import multi_cycle_reference as multi
import cycle_step_timing as step
import cycle_step_burden as burden
import cycle_step_events as events
import cycle_step_event_detail as detail
from cycle_step_events_gui import EventsApp
from cycle_step_event_context_gui import ContextApp
from pulse_search import ScanCancelled, fingerprint


class DetailTests(unittest.TestCase):
    def wait(self,app):
        deadline=time.monotonic()+12
        while app.job and time.monotonic()<deadline:self.root.update();time.sleep(.01)
        self.assertIsNone(app.job,app.info.cget('text'));self.root.update()

    def test_native_full_export_and_neighbor_navigation(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        a=recording(p/'a.jsonl',[(2,8),(4,6)]);b=recording(p/'b.jsonl',[(6,4)])
        x=recording(p/'x.jsonl',[(7,3)]*130+[(12,1)]+[(7,3)]*18+[(12,1),(1,9)]+[(7,3)]*149,126)
        y=recording(p/'y.jsonl',[(4,6)]*10);targets=[x,y]
        model=multi.learn([a,b],'Detail',3,0);mp=p/'model.json';multi.save(mp,model);raw=mp.read_bytes();e=step.learn([a,b],multi.load(mp))
        snap=burden.compare(targets,e,(0,1),[fingerprint(t,lambda:False) for t in targets]);snap['model']=e['model']
        self.root=tk.Tk();self.root.withdraw();self.addCleanup(self.root.destroy)
        for lang in ('TR','EN'):
            win=tk.Toplevel(self.root);app=EventsApp(win,lang,e,str(x.path),snap,0,1);errors=[];seen=[]
            try:
                self.assertEqual(str(app.export_button.cget('state')),'disabled');app.limit.set('10');app.analyze();self.wait(app)
                r=app.result;self.assertEqual((r['total'],len(r['rows']),r['omitted']),(300,10,290));self.assertEqual(str(app.export_button.cget('state')),'normal')
                out=p/(lang+'.csv')
                with patch('cycle_step_events_gui.filedialog.asksaveasfilename',return_value=str(out)):app.export_button.invoke()
                self.wait(app);self.assertTrue(out.exists(),app.info.cget('text'));original=out.read_bytes()
                with out.open(encoding='utf-8-sig',newline='') as stream:rows=list(csv.DictReader(stream))
                self.assertEqual(len(rows),301);self.assertEqual(tuple(rows[0]),detail.HEADER);self.assertEqual(rows[0]['kind'],'summary');self.assertEqual(rows[0]['qualifying'],'300')
                data=rows[1:];self.assertEqual([int(v['occurrence']) for v in data],list(range(1,301)))
                self.assertEqual(sum(bool(v['retained_rank']) for v in data),10);self.assertEqual(data[149]['retained_rank'],'2');self.assertEqual(data[150]['delta_ticks'],'-1')
                self.assertEqual(sum(int(v['delta_ticks']) for v in data if v['status']=='long'),309);self.assertEqual(data[149]['target_sha256'],r['source_sha256']);self.assertEqual(data[149]['model_sha256'],e['model_sha256'])
                with patch('cycle_step_events_gui.filedialog.asksaveasfilename',return_value=str(out)):app.export_button.invoke()
                self.wait(app);self.assertEqual(out.read_bytes(),original)
                app.rows.selection_set('1');self.root.update();win.grab_set()
                class Child(ContextApp):
                    def __init__(child,*args):
                        super().__init__(*args);child.root.after(60,lambda:exercise(child))
                def exercise(child):
                    try:
                        self.wait(child);c=child.result;self.assertIsNotNone(c,child.info.cget('text'))
                        self.assertEqual((c['occurrence'],c['ordinal'],c['total_ticks']),(150,1,13))
                        self.assertEqual([(v['ordinal'],v['ticks'],v['status'],v['delta_ticks'],v['offset_ticks']) for v in c['rows']],[(1,12,'long',6,0),(2,1,'short',-3,12)])
                        self.assertEqual(child.selected(),1);child.go.invoke();self.wait(child);self.assertEqual(child.wave[:2],c['rows'][0]['first'])
                        item=next(k for k,v in child.items.items() if v==2 and child.graph.type(k)=='rectangle');x0,y0,x1,y1=child.graph.coords(item)
                        child.graph.event_generate('<Button-1>',x=round((x0+x1)/2),y=round((y0+y1)/2));self.root.update();self.assertEqual(child.selected(),2)
                        child.endpoint.current(1);child.go.invoke();self.wait(child);self.assertEqual(child.wave[:2],c['rows'][1]['last']);self.assertTrue(child.canvas.find_all());seen.append(lang)
                    except Exception as exc:errors.append(exc)
                    finally:child.close()
                with patch('cycle_step_event_context_gui.ContextApp',Child):app.context_button.invoke()
                self.assertFalse(errors,errors);self.assertEqual(seen,[lang]);self.assertEqual(win.grab_current(),win)
                app.threshold.set('7');self.assertIsNone(app.result);self.assertEqual(str(app.export_button.cget('state')),'disabled');app.run_button.invoke();self.wait(app)
                empty=p/(lang+'-empty.csv')
                with patch('cycle_step_events_gui.filedialog.asksaveasfilename',return_value=str(empty)):app.export_button.invoke()
                self.wait(app)
                with empty.open(encoding='utf-8-sig',newline='') as stream:rows=list(csv.DictReader(stream))
                self.assertEqual(len(rows),1);self.assertEqual(rows[0]['qualifying'],'0');self.assertEqual(mp.read_bytes(),raw)
            finally:app.close()
        good=events.scan(x,e,snap,0,1,limit=10);forged=copy.deepcopy(good);forged['total']+=1
        with self.assertRaises(ValueError):detail.export(x,e,snap,forged,p/'forged.csv')
        with self.assertRaises(ValueError):detail.context(x,e,snap,forged,0)
        # Cancel after provisional rows have begun, not just before opening the file.
        count=[0]
        def stop():
            count[0]+=1;return count[0]>1000
        with self.assertRaises(ScanCancelled):detail.export(x,e,snap,good,p/'cancel.csv',stop)
        ctx=detail.context(x,e,snap,good,1)
        with open(x.path,'a') as stream:stream.write(' ')
        with self.assertRaises(ValueError):detail.export(x,e,snap,good,p/'stale.csv')
        with self.assertRaises(ValueError):detail.context(x,e,snap,good,1)
        with self.assertRaises(ValueError):detail.locate(x,ctx,2)
        for name in ('forged.csv','cancel.csv','stale.csv'):self.assertFalse((p/name).exists())
        self.assertFalse(list(p.glob('*.partial')))


if __name__=='__main__':unittest.main()
