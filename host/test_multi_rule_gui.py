import tempfile
import tkinter as tk
from tkinter import ttk
from pathlib import Path
from unittest.mock import patch
import unittest
from multi_rule_gui import MultiRulePanel
from pulse_search import ScanCancelled
import test_la08_r33_launcher as helpers
import test_level_rule as fixtures


class MultiGuiTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.path=Path(self.temp.name)/'trace.jsonl'
        self.root=tk.Tk();self.errors=[];self.root.report_callback_exception=lambda *a:self.errors.append(a[1]);self.addCleanup(self.cleanup)
    cleanup=helpers.LauncherTests.cleanup
    wait=helpers.LauncherTests.wait
    workbench=helpers.LauncherTests.workbench
    modal=helpers.LauncherTests.modal
    record=fixtures.RecordLevelTests.record

    def panel(self,states,lang='EN'):
        self.record(states);wb=self.workbench(lang);win=tk.Toplevel(wb.window);return wb,MultiRulePanel(win,wb)

    def test_real_menu_and_second_rule_navigation(self):
        self.record([0]*127+[3,3,7,7,0]);wb=self.workbench()
        def exercise(child):
            helpers.button(child,'Tümünü incele').invoke();tables=helpers.descendants(child,ttk.Treeview)
            self.wait(lambda:len(tables[0].get_children())==2)
            self.assertEqual(tables[0].item('1','values')[1],'Eşik gözlendi')
            tables[0].selection_set('1');tables[0].event_generate('<<TreeviewSelect>>');self.root.update()
            tables[1].selection_set('0');tables[1].event_generate('<<TreeviewSelect>>');self.root.update()
            helpers.button(child,'Çıkışa git').invoke();self.wait(lambda:not child.winfo_exists())
        self.modal(wb,'Çoklu kural teşhisi',exercise)
        self.assertEqual((wb.page_no,wb.cursors,wb.channel.get()),(1,[130,130],2))

    def test_editor_snapshot_and_coverage(self):
        wb,p=self.panel([0,3,3,7,2,0]);p.count.set('16');p.resize();self.assertTrue(p.widgets[15][0].winfo_manager())
        p.count.set('2');p.resize();p.start();self.wait(lambda:p.job is None)
        self.assertIn('6 / 4 / 2 / 2',p.coverage['text']);self.assertEqual(p.result['rules'][0]['name'],'R1')
        p.vars[0][0].set('Changed');p.summary.selection_set('0');p.select_rule();p.detail.selection_set('0');p.refresh()
        p.navigate('proof');self.wait(lambda:not p.win.winfo_exists());self.assertEqual(wb.cursors,[4,4])

    def test_cancel_mutation_and_missing_location(self):
        wb,p=self.panel([3,3,0,0]);p.start();self.wait(lambda:p.job is None);old=p.result
        p.summary.selection_set('0');p.select_rule();p.detail.selection_set('0');p.refresh()
        self.assertEqual(str(p.buttons['proof']['state']),'disabled')
        with patch('multi_rule_gui.scan',side_effect=ScanCancelled):p.start();self.wait(lambda:p.job is None)
        self.assertIs(p.result,old);self.assertEqual(p.info['text'],'Cancelled')
        with self.path.open('a') as f:f.write(' ')
        p.navigate('last');self.wait(lambda:p.job is None);self.assertIn('changed',p.info['text'].lower());self.assertTrue(p.win.winfo_exists());p.close()

    def test_active_close(self):
        wb,p=self.panel([0,3]*10000);p.start();job=p.job;p.close();self.wait(lambda:not p.win.winfo_exists());self.assertFalse(job.is_alive())
