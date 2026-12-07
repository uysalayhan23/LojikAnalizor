import csv
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from gui_la05 import ProtocolWorkbench
from uart_scan_gui import UARTScanPanel
from uart_report import result_pages
from pulse_search import ScanCancelled
from test_protocol_core import serial,segments
import test_decoder_export as fixtures


class ReportGuiTests(unittest.TestCase):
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

    def wait(self,p):
        deadline=time.monotonic()+8
        while p.job is not None and time.monotonic()<deadline:self.root.update();time.sleep(.01)
        self.assertIsNone(p.job)

    def panel(self,lang):
        bad=serial([0]);bad[200:220]=[0]*20
        fixtures.ExportTests.record(self,segments((serial([65])+bad)*1002))
        parent=tk.Toplevel(self.root);wb=ProtocolWorkbench(parent,language=lang);wb.load(self.path)
        p=UARTScanPanel(tk.Toplevel(parent),wb);p.baud.set('500');p.run.invoke();self.wait(p)
        self.assertEqual((p.result['matches'],p.result['issue_count']),(1002,1002));return p

    def launch(self,p):
        with patch('uart_scan_gui.filedialog.asksaveasfilename',return_value=str(self.dest)):p.save.invoke()

    def test_pages_export_and_later_navigation(self):
        for lang in ('TR','EN'):
            p=self.panel(lang);snap=p.result;rows,issues=result_pages(p.index,snap,2,2)
            p.pagers[0][2].invoke();self.wait(p);self.assertEqual(p.pages,(2,1))
            p.pagers[1][0].set('2');p.pagers[1][4].invoke();self.wait(p);self.assertEqual(p.pages,(2,2))
            self.assertEqual(len(p.locations),4);self.assertEqual(p.locations[2][:2],issues[0][:2])
            p.pagers[0][1].invoke();self.wait(p);self.assertEqual(p.pages,(1,2))
            p.value.set('0x55');p.pagers[0][0].set('2');p.pagers[0][4].invoke();self.wait(p)
            self.assertEqual(p.pages,(2,2));self.assertIs(p.result,snap)
            self.dest=self.path.with_name(lang+'.csv');self.launch(p);self.wait(p)
            with self.dest.open(encoding='utf-8-sig') as f:records=list(csv.DictReader(f))
            self.assertEqual(len(records),2004);self.assertTrue(all(x['value']=='' for x in records))
            self.assertIn(p.t('Tam CSV kaydedildi','Full CSV saved'),p.info.cget('text'))
            original=self.dest.read_bytes();self.launch(p);self.wait(p);self.assertEqual(self.dest.read_bytes(),original)
            p.table.selection_set('2');self.root.update();self.assertEqual(str(p.end.cget('state')),'disabled')
            p.table.selection_set('1');self.root.update();self.assertEqual(str(p.end.cget('state')),'normal')
            row=rows[1];(p.end if lang=='TR' else p.go).invoke();self.root.update()
            self.assertEqual(p.wb.page_no,row['stop_page'] if lang=='TR' else row['page'])
            self.assertEqual(p.wb.cursors,[row['stop_tick'] if lang=='TR' else row['tick']]*2)
            self.assertFalse(p.win.winfo_exists());p.wb.window.destroy()

    def test_cancel_mutation_and_invalid_page(self):
        p=self.panel('EN');snap=p.result;old=p.locations
        p.pagers[0][0].set('999');p.pagers[0][4].invoke();self.assertIn('Invalid result page',p.info.cget('text'))
        def slow(index,snapshot,rp,ip,cancelled,progress):
            progress(1,2,100)
            while not cancelled():time.sleep(.005)
            raise ScanCancelled()
        with patch('uart_scan_gui.result_pages',side_effect=slow):
            p.pagers[0][2].invoke();p.stop.set();self.wait(p)
        self.assertIn('Cancelled',p.info.cget('text'));self.assertIs(p.locations,old);self.assertIs(p.result,snap)
        with self.path.open('a') as f:f.write(' ')
        p.pagers[0][2].invoke();self.wait(p);self.assertIn('Recording changed',p.info.cget('text'));self.assertEqual(p.pages,(1,1));p.close()

    def test_close_during_export(self):
        p=self.panel('TR')
        def slow(index,snapshot,path,cancelled,progress):
            while not cancelled():time.sleep(.005)
            raise ScanCancelled()
        with patch('uart_scan_gui.export_all',side_effect=slow):
            self.launch(p);p.close();deadline=time.monotonic()+4
            while p.win.winfo_exists() and time.monotonic()<deadline:self.root.update();time.sleep(.01)
        self.assertFalse(p.win.winfo_exists());self.assertIsNone(p.job);self.assertFalse(self.dest.exists())
