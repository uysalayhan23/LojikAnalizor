import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from dwell_reference_gui import DwellApp
from dwell_reference import load
from test_dwell_reference import recording
from pulse_search import ScanCancelled


class DwellGuiTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.dir=Path(d.name)
        self.root=tk.Tk();self.errors=[];self.root.report_callback_exception=lambda *a:self.errors.append(a[1]);self.addCleanup(self.cleanup)
        self.app=None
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
        a=self.app=DwellApp(self.root,lang);p=self.dir/'ref';q=self.dir/'target'
        recording(p,[0]+[1]*2+[0]*2+[1]*4+[0]*3+[2]*2+[0]);recording(q,[0]*127+[1]*5+[0,0])
        a.refpath.set(str(p));a.target.set(str(q))
        for i in range(2,8):a.channels[i].set(False)
        a.create.invoke();self.wait(lambda:a.job is None);self.assertIsNotNone(a.model);return a
    def test_english_reference_stats_and_waveform(self):
        a=self.setup_app('EN');self.assertIn('2',a.reference.item(a.reference.get_children()[1],'values'))
        a.compare.invoke();self.wait(lambda:a.job is None);self.assertEqual(a.result['counts']['long'],1)
        a.rows.selection_set('0');self.root.update();a.nav['last'].invoke();self.wait(lambda:a.job is None)
        self.assertEqual(a.wave[:2],(1,132));self.assertGreaterEqual(len(a.canvas.find_all()),18)
        a.target.set('wrong path');a.nav['first'].invoke();self.wait(lambda:a.job is None);self.assertEqual(a.wave[:2],(0,128))
        with open(a.target_snapshot,'a') as f:f.write(' ')
        a.nav['last'].invoke();self.wait(lambda:a.job is None);self.assertIsNone(a.wave);self.assertFalse(a.canvas.find_all());self.assertIn('snapshot',a.info['text'])
    def test_turkish_save_load_and_cancel(self):
        a=self.setup_app();p=self.dir/'m.json'
        with patch('dwell_reference_gui.filedialog.asksaveasfilename',return_value=str(p)):a.save.invoke()
        self.assertEqual(load(p),a.model)
        with patch('dwell_reference_gui.filedialog.askopenfilename',return_value=str(p)):a.open.invoke()
        self.assertIn('özgün kayıt doğrulanmadı',a.ref_info['text'])
        a.compare.invoke();self.wait(lambda:a.job is None);old=a.result
        a.filter.set(a.labels['censored_above']);a.render_rows();self.assertEqual(a.retained['text'],'1/1');self.assertTrue(a.rows.item('0','values')[1].startswith('≥'))
        with patch('dwell_reference_gui.diagnose',side_effect=ScanCancelled):a.compare.invoke();self.wait(lambda:a.job is None)
        self.assertIs(a.result,old);self.assertEqual(a.info['text'],'İptal edildi')
    def test_active_close(self):
        a=self.setup_app();a.compare.invoke();job=a.job;a.close();self.wait(lambda:not self.exists());self.assertFalse(job.is_alive())
