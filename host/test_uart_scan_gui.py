import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from gui_la05 import ProtocolWorkbench
from uart_scan_gui import UARTScanPanel
from pulse_search import ScanCancelled
from test_protocol_core import serial, segments
import test_decoder_export as fixtures


class UARTGuiTests(unittest.TestCase):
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

    def panel(self,lang,states):
        fixtures.ExportTests.record(self,segments(states))
        parent=tk.Toplevel(self.root);wb=ProtocolWorkbench(parent,language=lang);wb.load(self.path)
        p=UARTScanPanel(tk.Toplevel(parent),wb);p.baud.set('500');return p

    def wait(self,p):
        deadline=time.monotonic()+5
        while p.job is not None and time.monotonic()<deadline:self.root.update();time.sleep(.01)
        self.assertIsNone(p.job)

    def test_filter_and_navigation(self):
        for lang in ('TR','EN'):
            p=self.panel(lang,serial([65,85]*100));p.value.set('0x55');p.run.invoke();self.wait(p)
            self.assertEqual((p.result['complete'],p.result['matches']),(200,100))
            self.assertEqual(p.table.item('0','values')[3:6],('0x55','85','U'))
            row=p.result['rows'][-1];p.table.selection_set('99');self.root.update()
            (p.end if lang=='TR' else p.go).invoke();self.root.update()
            self.assertEqual(p.wb.page_no,row['stop_page'] if lang=='TR' else row['page'])
            self.assertEqual(p.wb.cursors,[row['stop_tick'] if lang=='TR' else row['tick']]*2)
            self.assertFalse(p.win.winfo_exists());p.wb.window.destroy()

    def test_framing_and_modal(self):
        bad=serial([0]);bad[200:220]=[0]*20
        p=self.panel('EN',bad+serial([65]));p.run.invoke();self.wait(p)
        self.assertEqual(p.result['issue_count'],1);p.table.selection_set('1');self.root.update()
        self.assertEqual(str(p.end.cget('state')),'disabled');wb=p.wb;p.close();wb.window.grab_set()
        opened=[]
        def build(win,workbench):
            child=UARTScanPanel(win,workbench);opened.append(child);win.after(30,child.close);return child
        with patch('gui_la05.UARTScanPanel',side_effect=build):wb.controls[-3].invoke()
        self.assertEqual(len(opened),1);self.assertEqual(wb.window.grab_current(),wb.window)

    def test_cancel_close_and_source_change(self):
        p=self.panel('TR',serial([65]))
        def slow(*args,**kwargs):
            kwargs['progress'](1,2,0)
            while not kwargs['cancelled']():time.sleep(.005)
            raise ScanCancelled()
        with patch('uart_scan_gui.scan',side_effect=slow):
            p.start();p.stop.set();self.wait(p);self.assertIsNone(p.result)
            self.assertEqual(p.info.cget('text'),'İptal edildi')
        with self.path.open('a') as f:f.write(' ')
        p.start();self.wait(p);self.assertIn('Recording changed',p.info.cget('text'))
        with patch('uart_scan_gui.scan',side_effect=slow):
            p.start();p.close();deadline=time.monotonic()+4
            while p.win.winfo_exists() and time.monotonic()<deadline:self.root.update();time.sleep(.01)
        self.assertFalse(p.win.winfo_exists());self.assertIsNone(p.job)

if __name__=='__main__':unittest.main()
