import csv
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from decoder_scan_gui import DecoderScanPanel
from gui_la05 import ProtocolWorkbench
from pulse_search import ScanCancelled
import test_la08r3 as fixtures
from test_protocol_core import spiwave


class ScanGuiTests(unittest.TestCase):
    def setUp(self):
        try:self.root=tk.Tk()
        except tk.TclError as exc:self.skipTest(str(exc))
        self.errors=[];self.root.report_callback_exception=lambda *e:self.errors.append(e)
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'trace.jsonl'

    def tearDown(self):
        if hasattr(self,'root'):
            for timer in self.root.tk.call('after','info'):self.root.tk.call('after','cancel',timer)
            self.root.destroy();self.assertFalse(self.errors)

    def panel(self,lang,wave):
        fixtures.R3Tests.record(self,wave)
        parent=tk.Toplevel(self.root);wb=ProtocolWorkbench(parent,language=lang);wb.load(self.path)
        win=tk.Toplevel(parent);return DecoderScanPanel(win,wb)

    def wait(self,p):
        deadline=time.monotonic()+5
        while p.job is not None and time.monotonic()<deadline:
            self.root.update();time.sleep(.01)
        self.assertIsNone(p.job)

    def test_spi_csv_navigation(self):
        p=self.panel('TR',spiwave(165)*10);p.duplex.set(True)
        p.query.set('Veri baytı');p.value.set('0x69');p.run.invoke();self.wait(p)
        self.assertEqual(p.result['matches'],10);self.assertIn('MISO: 69',p.table.item('0','values')[3])
        dest=self.path.with_suffix('.csv')
        with patch('decoder_scan_gui.filedialog.asksaveasfilename',return_value=str(dest)):p.save.invoke()
        with dest.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),10);self.assertEqual(rows[-1]['source_sha256'],p.result['source_sha256'])
        old=dest.read_bytes()
        with patch('decoder_scan_gui.filedialog.asksaveasfilename',return_value=str(dest)),patch('decoder_scan_gui.messagebox.showerror') as error:
            p.save.invoke();error.assert_called_once()
        self.assertEqual(dest.read_bytes(),old)
        page,tick,_=p.locations[-1];p.table.selection_set('9');p.go.invoke()
        self.assertEqual(p.wb.page_no,page);self.assertEqual(p.wb.cursors,[tick,tick]);self.assertFalse(p.win.winfo_exists())

    def test_i2c_filter_and_modal_button(self):
        p=self.panel('EN',fixtures.restart_wave()*4);p.kind.set('I2C');p.query.set('I2C NACK')
        p.run.invoke();self.wait(p);self.assertEqual(p.result['matches'],4)
        self.assertIn('69(NACK)',p.table.item('0','values')[3]);wb=p.wb;p.close();wb.window.grab_set()
        opened=[]
        def build(win,workbench):
            child=DecoderScanPanel(win,workbench);opened.append(child);win.after(30,child.close);return child
        with patch('gui_la05.DecoderScanPanel',side_effect=build):wb.controls[-2].invoke()
        self.assertEqual(len(opened),1);self.assertEqual(wb.window.grab_current(),wb.window)

    def test_cancel_and_close(self):
        p=self.panel('EN',spiwave(3))
        def slow(*args,**kwargs):
            kwargs['progress'](1,2,0)
            while not kwargs['cancelled']():time.sleep(.005)
            raise ScanCancelled()
        with patch('decoder_scan_gui.scan',side_effect=slow):
            p.start();p.stop.set();self.wait(p);self.assertIsNone(p.result)
            self.assertEqual(p.info.cget('text'),'Cancelled');p.start();p.close()
            deadline=time.monotonic()+4
            while p.win.winfo_exists() and time.monotonic()<deadline:self.root.update();time.sleep(.01)
        self.assertFalse(p.win.winfo_exists());self.assertIsNone(p.job)

if __name__=='__main__':unittest.main()
