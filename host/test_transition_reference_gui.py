import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch
import test_la08_r33_launcher as helpers
from test_rule_profile import recording
from transition_reference import build, load
from transition_reference_gui import ReferencePanel
from pulse_search import ScanCancelled


class ReferenceGuiTests(unittest.TestCase):
    setUp=helpers.LauncherTests.setUp
    cleanup=helpers.LauncherTests.cleanup
    wait=helpers.LauncherTests.wait
    workbench=helpers.LauncherTests.workbench
    modal=helpers.LauncherTests.modal

    def test_real_menu_new_state_navigation(self):
        ref=self.path.with_name('ref.jsonl');recording(ref,[0,1,0,3,0]);recording(self.path,[0]*128+[2,2,0]);wb=self.workbench('EN')
        def exercise(child):
            with patch('transition_reference_gui.filedialog.askopenfilename',return_value=str(ref)):helpers.button(child,'Build from recording').invoke()
            self.wait(lambda:str(helpers.button(child,'Compare current recording')['state'])=='normal')
            helpers.button(child,'Compare current recording').invoke();table=helpers.descendants(child,ttk.Treeview)[0]
            self.wait(lambda:len(table.get_children())==6)
            self.assertEqual(table.item('o0','values')[0],'New state');table.selection_set('o0');self.root.update()
            helpers.button(child,'Go to first').invoke();self.wait(lambda:not child.winfo_exists())
        self.modal(wb,'Reference transition diagnosis',exercise)
        self.assertEqual((wb.page_no,wb.cursors,wb.channel.get()),(1,[129,129],2))

    def test_load_save_absent_and_mutation(self):
        ref=self.path.with_name('ref.jsonl');model=build(recording(ref,[0,1,0,3,0]),'Reference',3);recording(self.path,[0,1,3,2,0]);wb=self.workbench();win=tk.Toplevel(wb.window);p=ReferencePanel(win,wb);p.set_model(model,'built')
        dest=self.path.with_name('model.json')
        with patch('transition_reference_gui.filedialog.asksaveasfilename',return_value=str(dest)):p.save.invoke()
        self.assertEqual(load(dest),model)
        with patch('transition_reference_gui.filedialog.askopenfilename',return_value=str(dest)):p.load.invoke()
        self.assertEqual(p.origin,'loaded');p.start();self.wait(lambda:p.job is None);old=p.result
        p.filter_label.set(p.labels['absent']);p.change_filter();self.assertEqual(len(p.table.get_children()),3);p.table.selection_set('a0');p.refresh();self.assertEqual(str(p.nav['first']['state']),'disabled')
        with patch('transition_reference_gui.diagnose',side_effect=ScanCancelled):p.start();self.wait(lambda:p.job is None)
        self.assertIs(p.result,old)
        p.filter_label.set(p.labels['all']);p.change_filter();p.table.selection_set('o0');p.refresh()
        with self.path.open('a') as f:f.write(' ')
        p.navigate('first');self.wait(lambda:p.job is None);self.assertIn('changed',p.info['text'].lower());p.close()

    def test_active_close(self):
        ref=self.path.with_name('ref.jsonl');model=build(recording(ref,[0,1,0]),'Reference');recording(self.path,[0,1,3,0]*5000);wb=self.workbench();win=tk.Toplevel(wb.window);p=ReferencePanel(win,wb);p.set_model(model,'built');p.start();job=p.job;p.close();self.wait(lambda:not win.winfo_exists());self.assertFalse(job.is_alive())
