"""New R43-R4 native matrix and verified summary export acceptance only."""
import copy
import csv
import tempfile
import time
import tkinter as tk
import unittest
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch
from test_cycle_step_report_integration import recording
import multi_cycle_reference as multi
import cycle_step_timing as step
import cycle_step_report as report
import cycle_step_matrix as matrix
from cycle_step_burden_gui import BurdenApp
from cycle_step_matrix_gui import MatrixApp
from pulse_search import ScanCancelled


class MatrixTests(unittest.TestCase):
    def wait(self,app):
        deadline=time.monotonic()+12
        while app.job and time.monotonic()<deadline:self.root.update();time.sleep(.01)
        self.assertIsNone(app.job,app.info.cget('text'));self.root.update()

    def test_native_matrix_three_records_and_exclusive_summary(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        a=recording(p/'a.jsonl',[(2,8),(4,6)]);b=recording(p/'b.jsonl',[(6,4)])
        x=recording(p/'x.jsonl',[(4,6)]*130+[(7,3),(8,2),(9,1)]+[(4,6)]*130,126)
        y=recording(p/'y.jsonl',[(1,9)]*10);z=recording(p/'z.jsonl',[])
        targets=[x,y,z];paths=tuple(str(t.path) for t in targets)
        model=multi.learn([a,b],'Matrix',3,0);mp=p/'model.json';multi.save(mp,model);raw=mp.read_bytes();e=step.learn([a,b],multi.load(mp))
        base=report.compare(targets,e,(0,1),1)
        self.root=tk.Tk();self.root.withdraw();self.addCleanup(self.root.destroy)
        for lang in ('TR','EN'):
            win=tk.Toplevel(self.root);app=BurdenApp(win,lang,e,paths,base);errors=[];seen=[]
            try:
                self.assertEqual(str(app.matrix_button.cget('state')),'disabled');app.analyze();self.wait(app);self.assertIsNotNone(app.result,app.info.cget('text'))
                self.assertEqual(str(app.matrix_button.cget('state')),'normal');win.grab_set()
                class Child(MatrixApp):
                    def __init__(child,*args):
                        super().__init__(*args);child.root.after(60,lambda:exercise(child))
                def exercise(child):
                    try:
                        c=matrix.cells(child.result);self.assertEqual([v['value'] for v in c],[Fraction(600,263),0,0,100,None,None])
                        self.assertGreater(c[0]['uncertain'],0);self.assertEqual(matrix.critical(child.result)['record'],1)
                        item=next(k for k,v in child.items.items() if v==(0,1) and child.graph.type(k)=='rectangle');x0,y0,x1,y1=child.graph.coords(item)
                        child.graph.event_generate('<Button-1>',x=round((x0+x1)/2),y=round((y0+y1)/2));self.root.update();self.assertEqual(child.selected(),(0,1))
                        child.nav['peak'].invoke();self.wait(child);self.assertEqual(child.wave[:2],child.result['reports'][0]['steps'][0]['peak']['first']);self.assertTrue(child.canvas.find_all())
                        child.endpoint.current(1);child.critical_button.invoke();self.wait(child);self.assertEqual(child.selected(),(1,2));self.assertEqual(child.wave[:2],child.result['reports'][1]['steps'][1]['peak']['last'])
                        child.metric.current(1);child.metric.event_generate('<<ComboboxSelected>>');self.root.update();self.assertEqual([v['value'] for v in matrix.cells(child.result,'total')],[600,0,0,1000,None,None])
                        child.metric.current(2);child.metric.event_generate('<<ComboboxSelected>>');self.root.update();self.assertEqual([v['value'] for v in matrix.cells(child.result,'share')],[100,0,0,100,None,None])
                        child.select(2,1);self.assertEqual(str(child.nav['peak'].cget('state')),'disabled')
                        out=p/(lang+'.csv')
                        with patch('cycle_step_matrix_gui.filedialog.asksaveasfilename',return_value=str(out)):child.export_button.invoke()
                        self.wait(child);self.assertTrue(out.exists(),child.info.cget('text'));original=out.read_bytes()
                        with out.open(encoding='utf-8-sig',newline='') as stream:rows=list(csv.DictReader(stream))
                        self.assertEqual(len(rows),6);self.assertEqual([int(r['excess_ticks']) for r in rows],[6,0,0,10,0,0]);self.assertEqual(rows[0]['peak_occurrence'],'133');self.assertEqual(rows[4]['excess_us_per_matched_cycle'],'')
                        self.assertEqual(rows[0]['target_sha256'],base['reports'][0]['source_sha256']);self.assertEqual(rows[0]['model_sha256'],e['model_sha256'])
                        with patch('cycle_step_matrix_gui.filedialog.asksaveasfilename',return_value=str(out)):child.export_button.invoke()
                        self.wait(child);self.assertEqual(out.read_bytes(),original);self.assertEqual(mp.read_bytes(),raw);seen.append(lang)
                    except Exception as exc:errors.append(exc)
                    finally:child.close()
                with patch('cycle_step_matrix_gui.MatrixApp',Child):app.matrix_button.invoke()
                self.assertFalse(errors,errors);self.assertEqual(seen,[lang]);self.assertEqual(win.grab_current(),win)
                snapshot=app.result
            finally:app.close()
        forged=copy.deepcopy(snapshot);forged['reports'][0]['steps'][0]['excess_ticks']+=1
        with self.assertRaises(ValueError):matrix.export(targets,e,forged,p/'forged.csv')
        with self.assertRaises(ScanCancelled):matrix.export(targets,e,snapshot,p/'cancel.csv',lambda:True)
        with open(x.path,'a') as stream:stream.write(' ')
        with self.assertRaises(ValueError):matrix.export(targets,e,snapshot,p/'stale.csv')
        for name in ('forged.csv','cancel.csv','stale.csv'):self.assertFalse((p/name).exists())
        self.assertFalse(list(p.glob('*.partial')))


if __name__=='__main__':unittest.main()
