import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from gui_la05 import ProtocolWorkbench
from decoder_scan_gui import DecoderScanPanel
from pulse_search import ScanCancelled
from test_protocol_core import segments
import test_decoder_export as fixtures

class ContextGuiTests(unittest.TestCase):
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
        deadline=time.monotonic()+5
        while p.job is not None and time.monotonic()<deadline:self.root.update();time.sleep(.01)
        self.assertIsNone(p.job)

    def panel(self,lang):
        wave=[4]*25+[0]*25+([1]*25+[0]*25)*80+[1]*5+[0]*25+[4]*25
        fixtures.ExportTests.record(self,segments(wave))
        parent=tk.Toplevel(self.root);wb=ProtocolWorkbench(parent,language=lang);wb.load(self.path)
        p=DecoderScanPanel(tk.Toplevel(parent),wb);p.run.invoke();self.wait(p)
        self.assertEqual(p.result['issue_count'],1);p.table.selection_set('0');self.root.update();return p

    def test_context_and_exact_warning_navigation(self):
        for lang in ('TR','EN'):
            p=self.panel(lang);snap=p.result
            self.assertEqual(str(p.end.cget('state')),'disabled');p.context.invoke();self.wait(p)
            detail=p.detail.get('1.0','end');self.assertIn('CH8: 0',detail);self.assertIn('tick 4056',detail)
            self.assertIn(p.t('nedensellik kanıtı değil','not proof of causality'),detail)
            self.assertIs(p.result,snap);page,tick,_=snap['issues'][0];p.go.invoke();self.root.update()
            self.assertEqual(p.wb.page_no,page);self.assertEqual(p.wb.cursors,[tick,tick]);p.wb.window.destroy()

    def test_invalid_cancel_and_mutation(self):
        p=self.panel('EN');snap=p.result;p.radius.set('0');p.context.invoke();self.assertIn('1–10000',p.info.cget('text'))
        p.radius.set('100')
        def slow(index,page,tick,radius,sha,cancelled):
            while not cancelled():time.sleep(.005)
            raise ScanCancelled()
        with patch('decoder_scan_gui.inspect_context',side_effect=slow):
            p.context.invoke();p.stop.set();self.wait(p);self.assertIn('Cancelled',p.info.cget('text'))
        self.assertIs(p.result,snap)
        with self.path.open('a') as f:f.write(' ')
        p.context.invoke();self.wait(p);self.assertIn('Recording changed',p.info.cget('text'));p.close()
