import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch
import test_la08_r33_launcher as helpers
from test_rule_profile import recording
from state_matrix_gui import StateMatrixPanel
from pulse_search import ScanCancelled


class StateGuiTests(unittest.TestCase):
    setUp=helpers.LauncherTests.setUp
    cleanup=helpers.LauncherTests.cleanup
    wait=helpers.LauncherTests.wait
    workbench=helpers.LauncherTests.workbench
    modal=helpers.LauncherTests.modal

    def test_real_menu_cross_page_transition(self):
        recording(self.path,[0]*128+[1,1,3,0]);wb=self.workbench('EN')
        def exercise(child):
            helpers.button(child,'Analyze').invoke();tables=helpers.descendants(child,ttk.Treeview)
            self.wait(lambda:len(tables[1].get_children())==3)
            self.assertEqual(tables[0].item('0','values')[1],'129')
            notebook=helpers.descendants(child,ttk.Notebook)[0];notebook.select(1);self.root.update()
            tables[1].selection_set('0');tables[1].event_generate('<<TreeviewSelect>>');self.root.update()
            helpers.button(child,'Go to first').invoke();self.wait(lambda:not child.winfo_exists())
        self.modal(wb,'State and transition diagnosis',exercise)
        self.assertEqual((wb.page_no,wb.cursors,wb.channel.get()),(1,[129,129],1))

    def test_projection_filter_mutation_and_cancel(self):
        recording(self.path,[0,1,5,3,0,1]);wb=self.workbench();win=tk.Toplevel(wb.window);p=StateMatrixPanel(win,wb)
        for i in range(2,8):p.channels[i].set(False)
        p.start();self.wait(lambda:p.job is None);old=p.result
        self.assertEqual(old['transitions'],4);self.assertEqual(len(p.edges.get_children()),3)
        p.source.set(p.code(0));p.render_edges();self.assertEqual(len(p.edges.get_children()),1)
        p.channels[2].set(True)
        with patch('state_matrix_gui.scan',side_effect=ScanCancelled):p.start();self.wait(lambda:p.job is None)
        self.assertIs(p.result,old)
        p.tabs.select(1);self.root.update();p.edges.selection_set('0');p.refresh()
        with self.path.open('a') as f:f.write(' ')
        p.navigate('last');self.wait(lambda:p.job is None)
        self.assertTrue(win.winfo_exists());self.assertIn('changed',p.info['text'].lower());p.close()

    def test_active_close(self):
        recording(self.path,[0,1,3,0]*5000);wb=self.workbench();win=tk.Toplevel(wb.window);p=StateMatrixPanel(win,wb)
        p.start();job=p.job;p.close();self.wait(lambda:not win.winfo_exists());self.assertFalse(job.is_alive())
