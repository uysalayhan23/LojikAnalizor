import csv
import hashlib
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from gui_la05 import ProtocolWorkbench
from pulse_panel import PulsePanel
from test_la08_integration import write_trace


class StatsGuiTests(unittest.TestCase):
    def setUp(self):
        try:self.root=tk.Tk()
        except tk.TclError as exc:self.skipTest(str(exc))
        self.errors=[];self.root.report_callback_exception=lambda *e:self.errors.append(e)
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'trace.jsonl'
        write_trace(self.path,[(i,i+1,(1 if 2<=i<140 else 0)|((i%2)<<7)) for i in range(150)])

    def tearDown(self):
        if hasattr(self,'root'):
            for timer in self.root.tk.call('after','info'):self.root.tk.call('after','cancel',timer)
            self.root.destroy();self.assertFalse(self.errors)

    def scan(self,lang):
        parent=tk.Toplevel(self.root);wb=ProtocolWorkbench(parent,language=lang);wb.load(self.path)
        win=tk.Toplevel(parent);p=PulsePanel(win,wb);self.root.update()
        p.channel.set('1');p.level.set(p.t('Yüksek (1)','High (1)'));p.minimum.set('13800');p.maximum.set('13800')
        p.run.invoke();deadline=time.monotonic()+4
        while p.job is not None and time.monotonic()<deadline:
            self.root.update();time.sleep(.01)
        self.assertIsNone(p.job);self.assertIsNotNone(p.result)
        return parent,wb,win,p

    def test_summary_and_end_navigation(self):
        for lang in ('TR','EN'):
            parent,wb,win,p=self.scan(lang)
            self.assertEqual(len(p.stats.get_children()),1)
            self.assertEqual(tuple(map(str,p.stats.item('0','values'))),('1','1','1','13800.00','13800.00','13800.00'))
            p.tabs.select(1);self.root.update();self.assertGreater(len(p.hist.find_all()),20)
            self.assertIn('SHA256',p.info.cget('text'))
            dest=self.path.with_name(lang+'.csv')
            with patch('pulse_panel.filedialog.asksaveasfilename',return_value=str(dest)):p.save_summary.invoke()
            with dest.open(encoding='utf-8-sig',newline='') as f:row=next(csv.DictReader(f))
            self.assertEqual(row['10001-100000'],'1');self.assertEqual(row['source_sha256'],hashlib.sha256(self.path.read_bytes()).hexdigest())
            old=dest.read_bytes()
            with patch('pulse_panel.filedialog.asksaveasfilename',return_value=str(dest)),patch('pulse_panel.messagebox.showerror') as error:
                p.save_summary.invoke();error.assert_called_once()
            self.assertEqual(dest.read_bytes(),old)
            p.tabs.select(0);p.table.selection_set('0');p.end.invoke();self.root.update()
            self.assertEqual(wb.page_no,1);self.assertEqual(wb.cursors,[129,141]);self.assertFalse(win.winfo_exists())
            parent.destroy()

    def test_zero_results_refresh(self):
        parent,wb,win,p=self.scan('TR')
        p.minimum.set('99999');p.maximum.set('99999');p.start()
        deadline=time.monotonic()+4
        while p.job is not None and time.monotonic()<deadline:self.root.update();time.sleep(.01)
        self.assertEqual(p.result['matches'],0);self.assertEqual(p.table.get_children(),())
        self.assertEqual(tuple(map(str,p.stats.item('0','values'))),('1','1','0','—','—','—'))
        self.assertEqual(str(p.end.cget('state')),'disabled');self.assertEqual(str(p.save_summary.cget('state')),'normal');p.close()

    def test_close_during_scan(self):
        parent=tk.Toplevel(self.root);wb=ProtocolWorkbench(parent);wb.load(self.path)
        win=tk.Toplevel(parent);p=PulsePanel(win,wb)
        from pulse_search import ScanCancelled
        def wait_for_cancel(*args,**kwargs):
            while not kwargs['cancelled']():time.sleep(.005)
            raise ScanCancelled()
        with patch('pulse_panel.search',side_effect=wait_for_cancel):
            p.start();p.close();deadline=time.monotonic()+4
            while win.winfo_exists() and time.monotonic()<deadline:
                self.root.update();time.sleep(.01)
        self.assertFalse(win.winfo_exists());self.assertIsNone(p.job)

if __name__=='__main__':unittest.main()
