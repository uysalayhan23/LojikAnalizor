import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from gui_la05 import ProtocolWorkbench
from response_gui import ResponsePanel
from pulse_search import ScanCancelled
from test_protocol_core import segments
import test_decoder_export as fixtures


class ResponseGuiTests(unittest.TestCase):
    def setUp(self):
        self.root=tk.Tk();self.errors=[];self.root.report_callback_exception=lambda *e:self.errors.append(e)
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'trace.jsonl'

    def tearDown(self):
        for timer in self.root.tk.call('after','info'):self.root.tk.call('after','cancel',timer)
        self.root.destroy();self.assertFalse(self.errors)

    def panel(self,lang):
        wave=[4*(i%2)+3 for i in range(127)]+[2,0,0,1,0,0]
        fixtures.ExportTests.record(self,segments(wave))
        parent=tk.Toplevel(self.root);wb=ProtocolWorkbench(parent,language=lang);wb.load(self.path)
        p=ResponsePanel(tk.Toplevel(parent),wb);p.source_edge.set(p.t('Düşen','Falling'));p.target_edge.set(p.t('Düşen','Falling'));p.window.set('5');return p

    def wait(self,p):
        deadline=time.monotonic()+5
        while p.job is not None and time.monotonic()<deadline:self.root.update();time.sleep(.01)
        self.assertIsNone(p.job)

    def test_stats_and_navigation(self):
        for lang in ('TR','EN'):
            p=self.panel(lang);p.run.invoke();self.wait(p)
            r=p.result;self.assertEqual(r['counts']['paired'],1);self.assertEqual(r['counts']['censored'],1)
            self.assertIn('100.00/100.00/100.00',p.stats.cget('text'))
            self.assertTrue(p.chart.find_all());p.table.selection_set('1');self.root.update();self.assertEqual(str(p.end.cget('state')),'disabled')
            p.source.set('8');p.table.selection_set('0');self.root.update();self.assertEqual(str(p.end.cget('state')),'normal')
            row=r['rows'][0];(p.end if lang=='TR' else p.go).invoke();self.root.update()
            self.assertEqual(p.wb.page_no,row['response_page'] if lang=='TR' else row['page'])
            self.assertEqual(p.wb.cursors,[row['response_tick'] if lang=='TR' else row['tick']]*2)
            self.assertEqual(p.wb.channel.get(),1);p.wb.window.destroy()

    def test_cancel_and_mutation(self):
        p=self.panel('EN');p.start();self.wait(p);snap=p.result
        def slow(*args,**kw):
            while not kw['cancelled']():time.sleep(.005)
            raise ScanCancelled()
        with patch('response_gui.scan',side_effect=slow):
            p.start();p.stop.set();self.wait(p)
        self.assertIs(p.result,snap);self.assertIn('Cancelled',p.info.cget('text'))
        with self.path.open('a') as f:f.write(' ')
        p.start();self.wait(p);self.assertIs(p.result,snap);self.assertIn('Recording changed',p.info.cget('text'));p.close()

    def test_modal_launch_and_close(self):
        p=self.panel('TR');wb=p.wb;p.close();wb.window.grab_set();opened=[]
        def build(win,workbench):
            child=ResponsePanel(win,workbench);opened.append(child);win.after(20,child.close);return child
        with patch('gui_la05.ResponsePanel',side_effect=build):wb.controls[-5].invoke()
        self.assertEqual(len(opened),1);self.assertEqual(wb.window.grab_current(),wb.window)
