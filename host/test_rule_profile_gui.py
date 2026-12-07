import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from rule_profile_gui import ProfileApp
from rule_profile import load
from test_rule_profile import VALUE, recording


class GuiTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.dir=Path(d.name)
        self.root=tk.Tk();self.errors=[];self.root.report_callback_exception=lambda *a:self.errors.append(a[1]);self.app=ProfileApp(self.root,'TR')
        self.addCleanup(self.cleanup)
    def cleanup(self):
        if self.exists():self.app.close();self.wait(lambda:not self.exists())
        self.assertEqual(self.errors,[])
    def exists(self):
        try:return bool(self.root.winfo_exists())
        except tk.TclError:return False
    def wait(self,fn):
        end=time.monotonic()+5
        while not fn() and time.monotonic()<end:self.root.update();time.sleep(.01)
        self.assertTrue(fn())
    def files(self):
        for i,states in enumerate(([0,1,1,0],[0,3,3,3,0,0])):
            p=self.dir/str(i);recording(p,states);self.app.files[i].set(str(p))
    def test_save_load_and_invalid_preserves_editor(self):
        p=self.dir/'p.json';a=self.app;a.apply(VALUE)
        with patch('rule_profile_gui.filedialog.asksaveasfilename',return_value=str(p)):a.save.invoke()
        self.assertEqual(load(p),VALUE);a.name.set('changed')
        with patch('rule_profile_gui.filedialog.askopenfilename',return_value=str(p)):a.open.invoke()
        self.assertEqual(a.value(),VALUE)
        bad=self.dir/'bad.json';bad.write_text('{}')
        with patch('rule_profile_gui.filedialog.askopenfilename',return_value=str(bad)):a.open.invoke()
        self.assertEqual(a.value(),VALUE)
    def test_compare_and_actual_b_wave(self):
        a=self.app;a.apply(VALUE);self.files();a.run.invoke();self.wait(lambda:a.job is None)
        self.assertEqual(a.table.item('1','values')[-1],'50.00');a.name.set('changed');a.files[1].set('wrong path')
        a.table.selection_set('1');a.side.set('B');a.details();self.root.update();a.rows.selection_set('0');a.refresh();a.buttons['proof'].invoke();self.wait(lambda:a.job is None)
        self.assertEqual(a.wave[:4],('B',0,4,1));self.assertGreaterEqual(len(a.canvas.find_all()),18)
        self.assertEqual(a.result['profile'],VALUE)
        with open(a.paths[1],'a') as f:f.write(' ')
        a.navigate('proof');self.wait(lambda:a.job is None);self.assertIn('snapshot',a.info['text']);self.assertIsNone(a.wave);self.assertFalse(a.canvas.find_all())
    def test_close_active_and_no_overwrite(self):
        a=self.app;a.apply(VALUE);self.files();a.start();job=a.job;a.close();self.wait(lambda:not self.exists());self.assertFalse(job.is_alive())
