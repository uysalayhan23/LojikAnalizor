"""Native Tk R43 child, actual R42 launcher and real recording fixtures."""
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import multi_cycle_reference as multi
import multi_cycle_reference_gui as gui
from cycle_step_timing_gui import StepTimingApp
from cycle_source_support_gui import SupportApp
from test_cycle_step_recordings import recording, signal


class GuiTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);p=Path(self.tmp.name)
        self.a=recording(p/'a',signal([(2,8),(4,6)]));self.b=recording(p/'b',signal([(6,4)]))
        self.target=recording(p/'target',signal([(1,9)],prefix=126));self.model=multi.learn([self.a,self.b],'R43',3,0)
        self.path=p/'r42.json';multi.save(self.path,self.model);self.raw=self.path.read_bytes()
        self.root=tk.Tk();self.root.withdraw();self.addCleanup(self.root.destroy)
    def wait(self,app):
        end=time.monotonic()+5
        while app.job and time.monotonic()<end:self.root.update();time.sleep(.01)
        self.assertIsNone(app.job,app.info.cget('text'))
    def test_step_child_real_widgets_and_navigation(self):
        for lang in ('TR','EN'):
            w=tk.Toplevel(self.root);app=StepTimingApp(w,lang,self.model,(self.a.path,self.b.path),self.target.path)
            try:
                app.analyze_button.invoke();self.wait(app);self.assertIsNotNone(app.result,app.info.cget('text'))
                self.assertEqual(len(app.steps.get_children()),2);app.steps.selection_set('0');app.render_sources();self.assertEqual(len(app.sources.get_children()),2)
                self.assertEqual(app.result['counts']['short'],1);self.assertEqual(app.result['counts']['long'],1)
                app.rows.selection_set('0');app.selection_changed();app.nav['last'].invoke();self.wait(app)
                self.assertEqual(app.wave[:2],(1,136));self.assertTrue(app.canvas.find_all())
                self.assertEqual(self.path.read_bytes(),self.raw)
            finally:app.close()
    def test_r42_production_launcher_and_modal_children(self):
        self.root.deiconify();self.root.grab_set();seen=[];errors=[]
        class Ref(gui.MultiReferenceApp):
            def __init__(app,*args):
                super().__init__(*args);app.set_model(self.model,'loaded');app.source_paths=(self.a.path,self.b.path)
                app.root.after(30,lambda:exercise(app))
        def exercise(app):
            try:
                self.assertEqual(str(app.step_button.cget('state')),'normal')
                for button,kind in ((app.step_button,StepTimingApp),(app.support_button,SupportApp)):
                    def check_child():
                        try:
                            child=app.root.grab_current();self.assertNotEqual(child,app.root);self.assertEqual(child.master,app.root);seen.append(kind.__name__);close=child.protocol('WM_DELETE_WINDOW');child.tk.call(close) if close else child.destroy()
                        except Exception as e:errors.append(e);app.root.destroy()
                    app.root.after(50,check_child);button.invoke();self.assertEqual(app.root.grab_current(),app.root)
            except Exception as e:errors.append(e)
            finally:
                if app.root.winfo_exists():app.close()
        wb=SimpleNamespace(worker=None,index=self.target,window=self.root,tr=True)
        with patch.object(gui,'MultiReferenceApp',Ref):gui.open_multi_cycle(wb)
        self.assertFalse(errors,errors);self.assertEqual(seen,['StepTimingApp','SupportApp']);self.assertEqual(self.root.grab_current(),self.root)
        self.assertEqual(self.path.read_bytes(),self.raw)


if __name__=='__main__':unittest.main()
