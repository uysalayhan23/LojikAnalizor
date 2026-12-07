import gc
import tempfile
import time
import tkinter as tk
from tkinter import ttk
import unittest
from pathlib import Path
from unittest.mock import patch
from gui_la05 import ProtocolWorkbench
from level_rule_gui import LevelRulePanel
from pulse_search import ScanCancelled
import test_la08_r33_launcher as helpers
import test_signal_order_record as fixtures


class LevelGuiTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.path=Path(self.temp.name)/'trace.jsonl'
        self.root=tk.Tk();self.errors=[];self.root.report_callback_exception=lambda *a:self.errors.append(a[1]);self.addCleanup(self.cleanup)

    cleanup=helpers.LauncherTests.cleanup
    wait=helpers.LauncherTests.wait
    workbench=helpers.LauncherTests.workbench
    modal=helpers.LauncherTests.modal

    def record(self,states,**kw):return fixtures.RecordOrderTests.record(self,states,**kw)

    def test_real_launcher_proof(self):
        self.record([0]*127+[3,3,7,7,0]);wb=self.workbench()
        def exercise(child):
            helpers.button(child,'İncele').invoke();table=helpers.descendants(child,ttk.Treeview)[0]
            self.wait(lambda:bool(table.get_children()));row=table.item('0','values');self.assertEqual(row[:5],('Eşik aşıldı','1:128','2:130','2:131','2:132'))
            table.selection_set('0');table.event_generate('<<TreeviewSelect>>');self.root.update()
            helpers.button(child,'Eşiğe git').invoke()
        self.modal(wb,'Seviye koşulu',exercise)
        self.assertEqual((wb.page_no,wb.cursors,wb.channel.get()),(1,[130,130],1))

    def test_censored_edit_cancel_mutation(self):
        self.record([3,3,0,0]);wb=self.workbench('EN');win=tk.Toplevel(wb.window);panel=LevelRulePanel(win,wb)
        panel.start();self.wait(lambda:panel.job is None);r=panel.result;self.assertEqual(r['counts']['censored'],1)
        panel.table.selection_set('0');panel.select();self.assertEqual(str(panel.buttons['proof']['state']),'disabled');self.assertEqual(str(panel.buttons['last']['state']),'normal')
        panel.levels[0].set('0');panel.minimum.set('1')
        with patch('level_rule_gui.scan',side_effect=ScanCancelled):
            panel.start();self.wait(lambda:panel.job is None)
        self.assertIs(panel.result,r);self.assertEqual(panel.info['text'],'Cancelled')
        with self.path.open('a') as f:f.write(' ')
        panel.navigate('last');self.assertTrue(win.winfo_exists());self.assertIn('changed',panel.info['text'].lower());panel.close()

    def test_observed_exit_and_saved_rule(self):
        self.record([0,3,3,3,0]);wb=self.workbench('EN');win=tk.Toplevel(wb.window);panel=LevelRulePanel(win,wb)
        panel.start();self.wait(lambda:panel.job is None);panel.table.selection_set('0');panel.select()
        panel.levels[0].set('Ignore');panel.levels[1].set('Ignore');panel.levels[7].set('1')
        panel.navigate('exit');self.assertEqual((wb.cursors,wb.channel.get()),([5,5],1))

    def test_close_active(self):
        self.record([0,3]*10000);wb=self.workbench('EN');win=tk.Toplevel(wb.window);panel=LevelRulePanel(win,wb)
        panel.start();job=panel.job;panel.close();self.wait(lambda:not win.winfo_exists());self.assertFalse(job.is_alive())
