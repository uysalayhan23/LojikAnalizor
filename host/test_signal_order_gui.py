import gc
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from gui_la04 import Workbench
from signal_order_gui import SignalOrderPanel, open_signal_order
from pulse_search import ScanCancelled
from test_signal_order_record import RecordOrderTests


class SequenceGUITests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'record.jsonl'
        self.root=tk.Tk();self.root.withdraw();self.addCleanup(self.destroy)

    def destroy(self):
        self.root.destroy();gc.collect()

    def make(self,states,language='TR'):
        RecordOrderTests.record(self,states)
        win=tk.Toplevel(self.root);self.wb=Workbench(win,language=language);self.wb.load(self.path)
        child=tk.Toplevel(win);p=SignalOrderPanel(child,self.wb);self.root.update();return p

    def wait(self,p):
        end=time.monotonic()+5
        while p.job is not None and time.monotonic()<end:self.root.update();time.sleep(.01)
        self.assertIsNone(p.job)

    def test_edit_and_real_waveform(self):
        p=self.make([0]*127+[1,1,3,7,0])
        p.count.set('16');p.resize();self.assertTrue(p.widgets[15][1].winfo_manager())
        p.count.set('3');p.resize();self.assertFalse(p.widgets[15][1].winfo_manager())
        p.vars[1][3].set('3');p.vars[2][3].set('4');p.start();self.wait(p)
        self.assertEqual(p.result['counts']['passed'],1);self.assertIn('Uygun: 1',p.summary.cget('text'))
        p.table.selection_set('0');p.select_result();p.details.selection_set('2');p.select_location()
        self.assertEqual(p.details.item('2','values')[-1],'100')
        p.vars[2][0].set('8');p.navigate()
        self.assertEqual((self.wb.page_no,self.wb.cursors,self.wb.channel.get()),(1,[131,131],3))
        self.assertGreater(len(self.wb.canvas.find_all()),0)

    def test_violation_cancel_and_mutation(self):
        p=self.make([0,1,5,0],language='EN');p.start();self.wait(p)
        self.assertIn('Wrong order: 1',p.summary.cget('text'))
        p.table.selection_set('0');p.select_result();p.details.selection_set('1');p.select_location()
        old=p.result
        with patch('signal_order_gui.scan',side_effect=ScanCancelled):p.start();self.wait(p)
        self.assertIs(p.result,old);self.assertIn('Cancelled',p.info.cget('text'))
        with self.path.open('a') as f:f.write(' ')
        p.navigate();self.assertTrue(p.win.winfo_exists());self.assertEqual(self.wb.page_no,0);p.close()

    def test_modal_grab(self):
        p=self.make([0,1,3,7]);p.close();self.wb.window.grab_set()
        def close_child():
            for win in self.wb.window.winfo_children():
                if isinstance(win,tk.Toplevel):win.event_generate('<<Close>>');win.destroy()
        # Close via protocol callback instead of destroying while the panel timer is live.
        with patch('signal_order_gui.SignalOrderPanel',wraps=SignalOrderPanel) as factory:
            def finish():
                if factory.call_count:
                    win=factory.call_args.args[0];win.tk.call(win.protocol('WM_DELETE_WINDOW'))
            self.root.after(100,finish);open_signal_order(self.wb)
        self.assertEqual(self.wb.window.grab_current(),self.wb.window)
