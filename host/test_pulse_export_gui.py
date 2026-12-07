import csv
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from gui_la05 import ProtocolWorkbench
from pulse_panel import PulsePanel
from test_la08_integration import write_trace
from pulse_search import ScanCancelled


class ExportGuiTests(unittest.TestCase):
    def setUp(self):
        try:self.root=tk.Tk()
        except tk.TclError as exc:self.skipTest(str(exc))
        self.errors=[];self.root.report_callback_exception=lambda *e:self.errors.append(e)
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'input.jsonl';self.dest=self.path.with_name('all.csv')
        write_trace(self.path,[(i,i+1,255 if i%2 else 0) for i in range(150)])

    def tearDown(self):
        if hasattr(self,'root'):
            for timer in self.root.tk.call('after','info'):self.root.tk.call('after','cancel',timer)
            self.root.destroy();self.assertFalse(self.errors)

    def wait(self,p):
        deadline=time.monotonic()+5
        while p.job is not None and time.monotonic()<deadline:
            self.root.update();time.sleep(.01)
        self.assertIsNone(p.job)

    def panel(self,lang):
        parent=tk.Toplevel(self.root);wb=ProtocolWorkbench(parent,language=lang);wb.load(self.path)
        win=tk.Toplevel(parent);p=PulsePanel(win,wb);self.root.update()
        p.run.invoke();self.wait(p);self.assertGreater(p.result['matches'],1000)
        return p

    def launch(self,p):
        with patch('pulse_panel.filedialog.asksaveasfilename',return_value=str(self.dest)):p.save_all.invoke()

    def test_full_export_last_snapshot_and_collision(self):
        for lang in ('TR','EN'):
            p=self.panel(lang);snap=p.result
            p.channel.set('1')  # unsubmitted filter changes cannot change the export
            self.dest=self.path.with_name(lang+'.csv');self.launch(p);self.wait(p)
            self.assertIs(p.result,snap)
            with self.dest.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),snap['matches']);self.assertEqual(rows[0]['filter_channels'],'1;2;3;4;5;6;7;8')
            self.assertIn(p.t('Tam CSV kaydedildi','Full CSV saved'),p.info.cget('text'))
            old=self.dest.read_bytes();self.launch(p);self.wait(p)
            self.assertEqual(self.dest.read_bytes(),old);self.assertNotIn(p.t('Tam CSV kaydedildi','Full CSV saved'),p.info.cget('text'));p.close()

    def test_export_cancel_and_progress(self):
        p=self.panel('EN');snap=p.result
        def fake(index,snapshot,path,cancelled,progress):
            progress(1,2,400)
            while not cancelled():time.sleep(.005)
            raise ScanCancelled()
        with patch('pulse_panel.export_all',side_effect=fake):
            self.launch(p);deadline=time.monotonic()+4
            while 'page 1/2' not in p.info.cget('text') and time.monotonic()<deadline:self.root.update();time.sleep(.01)
            self.assertIn('page 1/2',p.info.cget('text'));p.stop.set();self.wait(p)
        self.assertEqual(p.info.cget('text'),'Cancelled');self.assertIs(p.result,snap)
        self.assertFalse(self.dest.exists());self.assertEqual(str(p.save_all.cget('state')),'normal');p.close()

    def test_close_during_export(self):
        p=self.panel('TR')
        def fake(index,snapshot,path,cancelled,progress):
            while not cancelled():time.sleep(.005)
            raise ScanCancelled()
        with patch('pulse_panel.export_all',side_effect=fake):
            self.launch(p);p.close();deadline=time.monotonic()+4
            while p.win.winfo_exists() and time.monotonic()<deadline:self.root.update();time.sleep(.01)
        self.assertFalse(p.win.winfo_exists());self.assertIsNone(p.job);self.assertFalse(self.dest.exists())

if __name__=='__main__':unittest.main()
