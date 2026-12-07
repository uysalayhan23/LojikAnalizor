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


class PagesGuiTests(unittest.TestCase):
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

    def wait(self,p):
        deadline=time.monotonic()+10
        while p.job is not None and time.monotonic()<deadline:
            self.root.update();time.sleep(.01)
        self.assertIsNone(p.job)

    def panel(self,lang):
        fixtures.ExportTests.record(self,segments((spiwave(165)+spiwave(3,half=5))*1002))
        parent=tk.Toplevel(self.root);wb=ProtocolWorkbench(parent,language=lang);wb.load(self.path)
        p=DecoderScanPanel(tk.Toplevel(parent),wb);p.run.invoke();self.wait(p)
        self.assertEqual((p.result['matches'],p.result['issue_count']),(1002,1002));return p

    def test_independent_pages_and_later_navigation(self):
        from decoder_pages import result_pages
        for lang in ('TR','EN'):
            p=self.panel(lang);snap=p.result;rows,issues=result_pages(p.index,snap,2,2)
            p.pagers[0][2].invoke();self.wait(p);self.assertEqual(p.page_numbers,(2,1))
            self.assertEqual(len(p.locations),1002)
            p.pagers[1][0].set('2');p.pagers[1][4].invoke();self.wait(p)
            self.assertEqual(p.page_numbers,(2,2));self.assertEqual(len(p.locations),4)
            self.assertIn('1001–1002',p.pagers[0][5].cget('text'))
            p.pagers[0][1].invoke();self.wait(p);self.assertEqual(p.page_numbers,(1,2))
            p.kind.set('I2C');p.pagers[0][0].set('2');p.pagers[0][4].invoke();self.wait(p)
            self.assertIs(p.result,snap);self.assertEqual(p.locations[2][:2],issues[0][:2])
            p.table.selection_set('2');self.root.update();self.assertEqual(str(p.end.cget('state')),'disabled')
            p.table.selection_set('1');self.root.update();self.assertEqual(str(p.end.cget('state')),'normal')
            row=rows[1];(p.end if lang=='TR' else p.go).invoke();self.root.update()
            self.assertEqual(p.wb.page_no,row['end_page'] if lang=='TR' else row['page'])
            self.assertEqual(p.wb.cursors,[row['end_tick'] if lang=='TR' else row['tick']]*2)
            self.assertFalse(p.win.winfo_exists());p.wb.window.destroy()

    def test_cancel_invalid_and_mutation(self):
        p=self.panel('EN');old=p.locations;snap=p.result
        p.pagers[0][0].set('999');p.pagers[0][4].invoke();self.assertIn('Invalid result page',p.info.cget('text'))
        def slow(index,snapshot,rp,ip,cancelled,progress):
            progress(1,2,100)
            while not cancelled():time.sleep(.005)
            raise ScanCancelled()
        with patch('decoder_scan_gui.result_pages',side_effect=slow):
            p.pagers[0][2].invoke();deadline=time.monotonic()+4
            while 'recording page 1/2' not in p.info.cget('text') and time.monotonic()<deadline:self.root.update();time.sleep(.01)
            self.assertIn('recording page 1/2',p.info.cget('text'));p.stop.set();self.wait(p)
        self.assertIn('Cancelled',p.info.cget('text'));self.assertIs(p.locations,old);self.assertIs(p.result,snap)
        with self.path.open('a') as f:f.write(' ')
        p.pagers[0][2].invoke();self.wait(p);self.assertIn('Recording changed',p.info.cget('text'))
        self.assertEqual(p.page_numbers,(1,1));self.assertIs(p.locations,old);p.close()

    def test_close_during_page(self):
        p=self.panel('TR')
        def slow(index,snapshot,rp,ip,cancelled,progress):
            while not cancelled():time.sleep(.005)
            raise ScanCancelled()
        with patch('decoder_scan_gui.result_pages',side_effect=slow):
            p.pagers[1][2].invoke();p.close();deadline=time.monotonic()+4
            while p.win.winfo_exists() and time.monotonic()<deadline:self.root.update();time.sleep(.01)
        self.assertFalse(p.win.winfo_exists());self.assertIsNone(p.job)

if __name__=='__main__':unittest.main()
