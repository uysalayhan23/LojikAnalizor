import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from cycle_diagnosis_gui import CycleApp
from test_dwell_reference import recording
from pulse_search import ScanCancelled


class CycleGuiTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.path=Path(d.name)/'target.jsonl'
        self.root=tk.Tk();self.errors=[];self.root.report_callback_exception=lambda *a:self.errors.append(a[1]);self.app=None;self.addCleanup(self.cleanup)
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
        self.assertEqual(self.errors,[])
    def setup_app(self,lang='TR'):
        recording(self.path,[2]*127+[0,3,1,0,1,1,3,0,1,1,1,1,1,1,1])
        a=self.app=CycleApp(self.root,lang,str(self.path));a.run.invoke();self.wait(lambda:a.job is None);self.assertIsNotNone(a.result);return a
    def test_english_order_timing_and_cross_page_wave(self):
        a=self.setup_app('EN');self.assertEqual(a.result['counts'],dict(match=1,different=1,prefix=1,open=1))
        self.assertEqual(a.rows.item('0','values')[1],'Short');a.rows.selection_set('0');self.root.update()
        self.assertIn('01 → 03',a.detail['text']);a.nav['mismatch'].invoke();self.wait(lambda:a.job is None)
        self.assertEqual(a.wave[:2],(1,129));self.assertGreaterEqual(len(a.canvas.find_all()),18)
        a.target.set('unrelated path');a.sequence.set('00 01');a.nav['closing'].invoke();self.wait(lambda:a.job is None);self.assertEqual(a.wave[:2],(1,131))
        with open(self.path,'a') as f:f.write(' ')
        a.nav['first'].invoke();self.wait(lambda:a.job is None);self.assertIsNone(a.wave);self.assertFalse(a.canvas.find_all());self.assertIn('snapshot',a.info['text'])
    def test_turkish_open_and_cancel(self):
        a=self.setup_app();old=a.result;a.group.set(a.groups['open']);a.render_rows();a.rows.selection_set('0');self.root.update()
        self.assertEqual(a.rows.item('0','values')[:2],('≥8','Açık, üstü'));self.assertEqual(str(a.nav['closing']['state']),'disabled')
        with patch('cycle_diagnosis_gui.scan',side_effect=ScanCancelled):a.run.invoke();self.wait(lambda:a.job is None)
        self.assertIs(a.result,old);self.assertEqual(a.info['text'],'İptal edildi')
        a.sequence.set('00 00');a.run.invoke();self.assertIsNone(a.job);self.assertIs(a.result,old)
    def test_active_close(self):
        a=self.setup_app();a.run.invoke();job=a.job;a.close();self.wait(lambda:not self.exists());self.assertFalse(job.is_alive())
