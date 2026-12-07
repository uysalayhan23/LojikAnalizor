import tkinter as tk
from tkinter import ttk
import unittest
from pathlib import Path
import test_la08_r33_launcher as helpers
from rule_profile_gui import ProfileApp
from test_rule_profile import VALUE,recording


class IntegrationTests(unittest.TestCase):
    setUp=helpers.LauncherTests.setUp
    cleanup=helpers.LauncherTests.cleanup
    wait=helpers.LauncherTests.wait
    workbench=helpers.LauncherTests.workbench
    modal=helpers.LauncherTests.modal

    def test_real_la05_english_profile(self):
        recording(self.path,[0,1,1,0]);other=self.path.with_name('b.jsonl');recording(other,[0,3,3,3,0,0])
        wb=self.workbench('EN')
        def exercise(child):
            entries=[e for e in helpers.descendants(child,ttk.Entry) if type(e) is ttk.Entry]
            self.assertTrue(any(e.get()==str(self.path) for e in entries))
            target=[e for e in entries if e.get()==str(self.path)][0]
            # The A/B fields are the final two ttk.Entry instances.
            self.assertIs(entries[-2],target);entries[-1].insert(0,str(other))
            helpers.button(child,'Compare A/B').invoke();tables=helpers.descendants(child,ttk.Treeview)
            self.wait(lambda:len(tables[0].get_children())==2)
            self.assertEqual(tables[0].item('0','values')[2],'Threshold observed')
            self.assertEqual(tables[1].heading('proof','text'),'Threshold')
        self.modal(wb,'Machine diagnosis profiles',exercise)

    def test_sixteen_rules_scroll_and_snapshot(self):
        win=tk.Toplevel(self.root);win.geometry('850x500');a=ProfileApp(win,'EN');win.geometry('850x500')
        a.apply(('Machine',tuple((str(i),(1,0,None,None,None,None,None,None),i+1) for i in range(16))))
        self.root.update();a.rule_canvas.yview_moveto(1);self.root.update()
        self.assertEqual(len(a.value()[1]),16)
        self.assertEqual(a.rule_canvas.yview()[1],1.0)
        row=a.widgets[-1][0];self.assertTrue(row.winfo_ismapped())
        self.assertLess(row.winfo_rooty()+row.winfo_height(),a.rule_canvas.winfo_rooty()+a.rule_canvas.winfo_height()+2)
        a.close()
