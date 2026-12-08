"""New R43-R3 flow only: actual LA04 files and R42 evidence, native child."""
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
from cycle_step_report_gui import ReportTrendApp
from cycle_step_burden_gui import BurdenApp


class BurdenTests(unittest.TestCase):
    def wait(self,app):
        deadline=time.monotonic()+12
        while app.job and time.monotonic()<deadline:self.root.update();time.sleep(.01)
        self.assertIsNone(app.job,app.info.cget('text'));self.root.update()

    def test_native_delay_comparison_and_peak_navigation(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        a=recording(p/'a.jsonl',[(2,8),(4,6)]);b=recording(p/'b.jsonl',[(6,4)])
        x=recording(p/'x.jsonl',[(4,6)]*130+[(7,3),(8,2),(9,1)]+[(4,6)]*130,126)
        y=recording(p/'y.jsonl',[(1,9)]*10)
        model=multi.learn([a,b],'Burden',3,0);mp=p/'model.json';multi.save(mp,model);raw=mp.read_bytes();e=step.learn([a,b],multi.load(mp))
        self.root=tk.Tk();self.root.withdraw();self.addCleanup(self.root.destroy)
        for lang in ('TR','EN'):
            win=tk.Toplevel(self.root);app=ReportTrendApp(win,lang,e,str(x.path));errors=[];seen=[]
            try:
                self.assertEqual(str(app.burden_button.cget('state')),'disabled')
                app.paths=(str(x.path),str(y.path));app.reset();app.run_button.invoke();self.wait(app);self.assertIsNotNone(app.result,app.info.cget('text'))
                self.assertEqual(str(app.burden_button.cget('state')),'normal');win.grab_set()
                class Child(BurdenApp):
                    def __init__(child,*args):
                        super().__init__(*args);child.root.after(60,lambda:exercise(child))
                def exercise(child):
                    try:
                        self.wait(child);self.assertIsNotNone(child.result,child.info.cget('text'));r,s=child.result['reports']
                        self.assertEqual((r['matched'],r['excess_ticks'],r['deficit_ticks'],s['matched'],s['excess_ticks'],s['deficit_ticks']),(263,6,6,10,10,10))
                        self.assertEqual((burden.ranked(r)[0]['ordinal'],burden.ranked(s)[0]['ordinal']),(1,2))
                        self.assertEqual((r['steps'][0]['first']['occurrence'],r['steps'][0]['peak']['occurrence'],r['steps'][0]['last']['occurrence']),(131,133,133))
                        self.assertAlmostEqual(r['per_cycle_ticks'],6/263);self.assertEqual(s['per_cycle_ticks'],1)
                        self.assertEqual(r['steps'][0]['share'],1);self.assertEqual(r['steps'][1]['share'],0)
                        item=next(k for k,v in child.bar_items.items() if v==1);x0,y0,x1,y1=child.graph.coords(item)
                        child.graph.event_generate('<Button-1>',x=round((x0+x1)/2),y=round((y0+y1)/2));self.root.update();self.assertEqual(child.selected(),(0,1))
                        child.nav['peak'].invoke();self.wait(child);self.assertEqual(child.wave[:2],r['steps'][0]['peak']['first']);self.assertTrue(child.canvas.find_all())
                        child.records.selection_set('1');self.root.update();child.rows.selection_set('2');self.root.update();child.endpoint.current(1);child.nav['last'].invoke();self.wait(child);self.assertEqual(child.wave[:2],s['steps'][1]['last']['last'])
                        child.rows.selection_set('1');self.root.update();self.assertEqual(str(child.nav['peak'].cget('state')),'disabled')
                        self.assertEqual(mp.read_bytes(),raw);seen.append(lang)
                    except Exception as exc:errors.append(exc)
                    finally:child.close()
                with patch('cycle_step_burden_gui.BurdenApp',Child):app.burden_button.invoke()
                self.assertFalse(errors,errors);self.assertEqual(seen,[lang]);self.assertEqual(win.grab_current(),win)
            finally:app.close()
        expected=[r['source_sha256'] for r in app.result['reports']]
        with open(x.path,'a') as stream:stream.write(' ')
        with self.assertRaises(ValueError):burden.compare([x,y],e,(0,1),expected)

    def test_no_match_and_insufficient_are_not_confirmed_delay(self):
        def run(state,ticks):return dict(state=state,ticks=ticks,first=(0,1),last=(0,ticks))
        refs=[dict(n=1,min=2,max=4,sources={'one':dict(min=2,max=4)})]*2
        e=dict(model=dict(min_samples=2,min_sources=2),variants={(0,1):refs})
        r=burden.accumulate([(run(0,9),run(1,9))],e,(0,1));self.assertEqual((r['excess_ticks'],r['counts'],r['per_cycle_ticks']),(0,{'insufficient':2},0))
        r=burden.accumulate([(run(0,9),run(2,9))],e,(0,1));self.assertEqual((r['matched'],r['complete'],r['per_cycle_ticks']),(0,1,None));self.assertIsNone(r['steps'][0]['peak'])
