import csv
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from gui_la05 import ProtocolWorkbench
from decoder_scan_gui import DecoderScanPanel
from pulse_search import ScanCancelled
from test_protocol_core import spiwave, segments
import test_decoder_export as fixtures


class ExportGuiTests(unittest.TestCase):
    def setUp(self):
        try:self.root=tk.Tk()
        except tk.TclError as exc:self.skipTest(str(exc))
        self.errors=[];self.root.report_callback_exception=lambda *e:self.errors.append(e)
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'trace.jsonl';self.dest=self.path.with_suffix('.csv')

    def tearDown(self):
        if hasattr(self,'root'):
            for timer in self.root.tk.call('after','info'):self.root.tk.call('after','cancel',timer)
            self.root.destroy();self.assertFalse(self.errors)

    def panel(self,lang,wave):
        fixtures.ExportTests.record(self,segments(wave))
        parent=tk.Toplevel(self.root);wb=ProtocolWorkbench(parent,language=lang);wb.load(self.path)
        p=DecoderScanPanel(tk.Toplevel(parent),wb);p.run.invoke();self.wait(p)
        return p

    def wait(self,p):
        deadline=time.monotonic()+8
        while p.job is not None and time.monotonic()<deadline:
            self.root.update();time.sleep(.01)
        self.assertIsNone(p.job)

    def launch(self,p):
        with patch('decoder_scan_gui.filedialog.asksaveasfilename',return_value=str(self.dest)):p.save_all.invoke()

    def test_full_export_and_observed_end(self):
        for lang in ('TR','EN'):
            p=self.panel(lang,(spiwave(165)+spiwave(3,half=5))*1001);snap=p.result
            self.assertEqual((snap['matches'],snap['issue_count']),(1001,1001))
            p.kind.set('I2C');self.dest=self.path.with_name(lang+'.csv');self.launch(p);self.wait(p)
            with self.dest.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),2002);self.assertTrue(all(x['kind']=='SPI' for x in rows))
            self.assertIs(p.result,snap);self.assertIn(p.t('Tam CSV kaydedildi','Full CSV saved'),p.info.cget('text'))
            old=self.dest.read_bytes();self.launch(p);self.wait(p);self.assertEqual(self.dest.read_bytes(),old)
            self.assertNotIn(p.t('Tam CSV kaydedildi','Full CSV saved'),p.info.cget('text'))
            p.table.selection_set('1000');self.root.update();self.assertEqual(str(p.end.cget('state')),'disabled')
            p.table.selection_set('999');self.root.update();self.assertEqual(str(p.end.cget('state')),'normal')
            row=snap['rows'][999];p.end.invoke();self.root.update()
            self.assertEqual(p.wb.page_no,row['end_page']);self.assertEqual(p.wb.cursors,[row['end_tick']]*2)
            self.assertFalse(p.win.winfo_exists());p.wb.window.destroy()

    def test_cancel_progress_preserves_snapshot(self):
        p=self.panel('EN',spiwave(165)*2);snap=p.result
        def slow(index,snapshot,path,cancelled,progress):
            progress(1,2,1)
            while not cancelled():time.sleep(.005)
            raise ScanCancelled()
        with patch('decoder_scan_gui.export_all',side_effect=slow):
            self.launch(p);deadline=time.monotonic()+4
            while 'recording page 1/2' not in p.info.cget('text') and time.monotonic()<deadline:self.root.update();time.sleep(.01)
            self.assertIn('recording page 1/2',p.info.cget('text'));p.stop.set();self.wait(p)
        self.assertIn('Cancelled',p.info.cget('text'));self.assertIs(p.result,snap)
        self.assertFalse(self.dest.exists());self.assertEqual(str(p.save_all.cget('state')),'normal');p.close()

    def test_close_during_export(self):
        p=self.panel('TR',spiwave(165))
        def slow(index,snapshot,path,cancelled,progress):
            while not cancelled():time.sleep(.005)
            raise ScanCancelled()
        with patch('decoder_scan_gui.export_all',side_effect=slow):
            self.launch(p);p.close();deadline=time.monotonic()+4
            while p.win.winfo_exists() and time.monotonic()<deadline:self.root.update();time.sleep(.01)
        self.assertFalse(p.win.winfo_exists());self.assertIsNone(p.job);self.assertFalse(self.dest.exists())

if __name__=='__main__':unittest.main()
