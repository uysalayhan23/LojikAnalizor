import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
import multi_cycle_reference as multi
from cycle_step_timing_gui import StepTimingApp
from cycle_step_trend_gui import TrendApp
from test_cycle_step_recordings import recording, signal


class TrendGuiTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        self.a=recording(p/'a',signal([(2,8),(4,6)]));self.b=recording(p/'b',signal([(6,4)]))
        self.x=recording(p/'ramp',signal([(i,10) for i in range(1,11)],126));self.y=recording(p/'flat',signal([(4,10)]*10))
        self.model=multi.learn([self.a,self.b],'Trend',3,0);self.model_path=p/'r42.json';multi.save(self.model_path,self.model);self.raw=self.model_path.read_bytes()
        self.root=tk.Tk();self.root.withdraw();self.addCleanup(self.root.destroy)
    def wait(self,app):
        end=time.monotonic()+5
        while app.job and time.monotonic()<end:self.root.update();time.sleep(.01)
        self.assertIsNone(app.job,app.info.cget('text'))
    def test_native_parent_trend_bilingual_navigation(self):
        for lang in ('TR','EN'):
            win=tk.Toplevel(self.root);app=StepTimingApp(win,lang,self.model,(self.a.path,self.b.path),self.x.path);errors=[];seen=[]
            try:
                self.assertEqual(str(app.trend_button.cget('state')),'disabled');app.analyze_button.invoke();self.wait(app);self.assertIsNotNone(app.result)
                self.assertEqual(str(app.trend_button.cget('state')),'normal');win.grab_set()
                class Child(TrendApp):
                    def __init__(child,*args):
                        super().__init__(*args);child.root.after(40,lambda:exercise(child))
                def exercise(child):
                    try:
                        self.assertEqual(child.tr,lang=='TR');self.assertEqual(child.paths,(str(self.x.path),));self.assertEqual(str(child.run_button.cget('state')),'disabled')
                        with patch('cycle_step_trend_gui.filedialog.askopenfilenames',return_value=(self.x.path,self.y.path)):child.choose_button.invoke()
                        child.run_button.invoke();self.wait(child);self.assertIsNotNone(child.result,child.info.cget('text'));self.assertEqual(len(child.rows.get_children()),2);self.assertTrue(child.graph.find_all())
                        self.assertEqual([r['slope'] for r in child.result['reports']],[1,0]);child.rows.selection_set('0');child.selection_changed();child.nav['first_selected'].invoke();self.wait(child);self.assertEqual(child.wave[:2],(0,127));self.assertTrue(child.canvas.find_all())
                        child.rows.selection_set('1');child.selection_changed();self.assertEqual(str(child.nav['first_selected'].cget('state')),'disabled');child.nav['first_deviation'].invoke();self.wait(child);self.assertEqual(child.wave[:2],(0,6));self.assertIn(child.result['reports'][1]['source_sha256'],child.identity.cget('text'))
                        self.assertEqual(self.model_path.read_bytes(),self.raw);seen.append(lang)
                    except Exception as e:errors.append(e)
                    finally:child.close()
                with patch('cycle_step_trend_gui.TrendApp',Child):app.trend_button.invoke()
                self.assertFalse(errors,errors);self.assertEqual(seen,[lang]);self.assertEqual(win.grab_current(),win)
            finally:app.close()
