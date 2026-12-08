import gc
import tempfile
import time
import tkinter as tk
from tkinter import ttk
import unittest
from pathlib import Path
from unittest.mock import patch
from cycle_reference_gui import ReferenceApp,open_cycle_reference
from cycle_reference import load
from test_cycle_reference import recording
from gui_la04 import Workbench
from pulse_search import ScanCancelled


class GuiTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.dir=Path(d.name)
        self.root=tk.Tk();self.errors=[];self.root.report_callback_exception=lambda *a:self.errors.append(a[1]);self.app=None;self.addCleanup(self.cleanup)
        self.a=self.dir/'a';self.b=self.dir/'b';recording(self.a,[2,0,1,0,1,1,0,3,0,3,3,0,2,0,1]);recording(self.b,[2]*127+[0,1,1,1,0,3])
    def exists(self):
        try:return bool(self.root.winfo_exists())
        except tk.TclError:return False
    def wait(self,fn):
        end=time.monotonic()+5
        while not fn() and time.monotonic()<end:self.root.update();time.sleep(.01)
        self.assertTrue(fn())
    def cleanup(self):
        if self.exists():
            if self.app:self.app.close();self.wait(lambda:not self.exists())
            else:self.root.destroy()
        self.assertFalse(self.errors);gc.collect()
    def setup_app(self,lang):
        a=self.app=ReferenceApp(self.root,lang,str(self.b));a.reference.set(str(self.a));a.learn_button.invoke();self.wait(lambda:a.job is None);self.assertEqual(len(a.model['variants']),3);return a
    def test_english_learning_and_navigation(self):
        a=self.setup_app('EN');a.compare_button.invoke();self.wait(lambda:a.job is None);self.assertEqual(a.result['counts']['long'],1)
        a.rows.selection_set('0');self.root.update();a.nav['closing'].invoke();self.wait(lambda:a.job is None);self.assertEqual(a.wave[:2],(1,132));self.assertGreaterEqual(len(a.canvas.find_all()),18)
        a.target.set('unrelated');a.nav['first'].invoke();self.wait(lambda:a.job is None);self.assertEqual(a.wave[:2],(0,128))
        with self.b.open('a') as f:f.write(' ')
        a.nav['closing'].invoke();self.wait(lambda:a.job is None);self.assertIsNone(a.wave);self.assertFalse(a.canvas.find_all());self.assertIn('snapshot',a.info['text'])
    def test_turkish_model_io_unknown_and_cancel(self):
        a=self.setup_app('TR');p=self.dir/'model.json'
        with patch('cycle_reference_gui.filedialog.asksaveasfilename',return_value=str(p)):a.save_button.invoke()
        self.assertEqual(load(p),a.model)
        with patch('cycle_reference_gui.filedialog.askopenfilename',return_value=str(p)):a.load_button.invoke()
        self.assertIn('özgün kayıt doğrulanmadı',a.model_info['text']);a.compare_button.invoke();self.wait(lambda:a.job is None);old=a.result
        a.filter.set(a.labels['unobserved']);a.render_rows();self.assertEqual(len(a.rows.get_children()),2);a.rows.selection_set('0');self.root.update();self.assertEqual(str(a.nav['first']['state']),'disabled')
        with patch('cycle_reference_gui.diagnose',side_effect=ScanCancelled):a.compare_button.invoke();self.wait(lambda:a.job is None)
        self.assertIs(a.result,old);self.assertEqual(a.info['text'],'İptal edildi')
    def test_real_la04_workbench_modal(self):
        win=tk.Toplevel(self.root);wb=Workbench(win,language='EN');wb.load(str(self.b));win.grab_set();seen=[]
        def walk(w):
            for child in w.winfo_children():yield child;yield from walk(child)
        def inspect():
            child=next(w for w in win.winfo_children() if isinstance(w,tk.Toplevel))
            try:
                self.assertEqual(child.title(),'Cycle reference learning');self.assertIn(str(self.b),[w.get() for w in walk(child) if type(w) is ttk.Entry]);self.assertIs(child.grab_current(),child);seen.append(True)
            finally:child.tk.call(child.protocol('WM_DELETE_WINDOW'))
        self.root.after(80,inspect);open_cycle_reference(wb);self.assertEqual(seen,[True]);self.assertIs(win.grab_current(),win)
        # LA04 schedules poll without retaining its timer ID; cancel its own
        # pending callback during this isolated test teardown.
        for timer in win.tk.call("after","info"):
            callback=win.tk.call("after","info",timer)[0]
            if str(callback).endswith("poll"):win.after_cancel(timer)
        wb.close()
