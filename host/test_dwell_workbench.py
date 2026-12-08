"""Actual Tk modal adapter tests, not full LA05 launcher tests."""
import tempfile
import tkinter as tk
from tkinter import ttk
import unittest
from pathlib import Path
from types import SimpleNamespace
from dwell_workbench import open_dwell
from test_dwell_reference import recording


class ModalTests(unittest.TestCase):
    def setUp(self):
        self.root=tk.Tk();self.addCleanup(self.root.destroy)
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.idx=recording(Path(d.name)/'target.jsonl',[0,1,1,0])
        self.parent=tk.Toplevel(self.root);self.parent.grab_set()
        self.errors=[]
        self.root.report_callback_exception=lambda *a:self.errors.append(a[1])

    def test_actual_modal_tr_en_and_grab(self):
        for tr in (True,False):
            seen=[]
            def inspect():
                try:
                    child=next(w for w in self.parent.winfo_children() if isinstance(w,tk.Toplevel))
                    def walk(w):
                        for x in w.winfo_children():
                            yield x;yield from walk(x)
                    self.assertEqual(child.grab_current(),child)
                    self.assertEqual(child.title(),'Süre referansı ve sapma teşhisi' if tr else 'Dwell reference diagnosis')
                    self.assertIn(str(self.idx.path),[w.get() for w in walk(child) if type(w) is ttk.Entry])
                    seen.append(True)
                finally:
                    child.tk.call(child.protocol('WM_DELETE_WINDOW'))
            self.root.after(50,inspect)
            open_dwell(SimpleNamespace(window=self.parent,index=self.idx,worker=None,tr=tr))
            self.assertEqual(seen,[True]);self.assertEqual(self.parent.grab_current(),self.parent)
        self.assertFalse(self.errors)

    def test_guard(self):
        for worker,index in ((True,self.idx),(None,None)):
            open_dwell(SimpleNamespace(window=self.parent,index=index,worker=worker,tr=True))
            self.assertFalse(self.parent.winfo_children())
        self.assertEqual(self.parent.grab_current(),self.parent)
