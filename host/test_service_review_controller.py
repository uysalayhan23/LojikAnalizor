"""Bounded native controller acceptance, NOT full LA05 root acceptance.

Compile verbatim navigation methods from hash-verified gui_la05.py.
Import the complete, original gui_la04.Workbench (including its LA02 imports).
Only the LA04 base canvas and exact LA05 navigation controller are exercised.
R43 renderer/bookmark panels, root launcher and refresh_wave are not loaded.
"""
import ast
import hashlib
import queue
import tempfile
import threading
import tkinter as tk
import unittest
from pathlib import Path
from tkinter import ttk, filedialog, messagebox
from session_index import SessionIndex
from timing_core import metrics, first_delay
from sequence_core import record4
from diagnostic_jump import prepare
from pulse_search import ScanCancelled
from dwell_reference import coverage
from test_service_review import fixtures
from test_service_review_root import exercise

from gui_la04 import Workbench


def original_class(filename, digest, name):
    p=Path(__file__).with_name(filename); raw=p.read_bytes()
    actual=hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
    if actual!=digest:raise AssertionError('Original Git blob mismatch: '+filename)
    return next(n for n in ast.parse(raw, filename=str(p)).body
                if isinstance(n,ast.ClassDef) and n.name==name),str(p)


original_class('gui_la04.py','abd7a8e2635945188aa19eaba0245c5c853dd7fe','Workbench')
nav,nav_path=original_class('gui_la05.py','2bd3572e767285583ec7434514fa9322a6aa5c6b','ProtocolWorkbench')
methods={'service_report','refresh_jump','stage_jump','discard_jump','apply_jump','poll','load','load_page'}
node=ast.ClassDef(name='NativeController',bases=[ast.Name(id='Workbench',ctx=ast.Load())],keywords=[],
                  body=[m for m in nav.body if isinstance(m,ast.FunctionDef) and m.name in methods],decorator_list=[])
assert len(node.body)==len(methods)
exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),nav_path,'exec'),globals())


class ControllerFixture(NativeController):
    def __init__(self,window,lang):
        self.pending_jump=self.active_jump=self.jump_worker=None
        self.jump_results=queue.Queue()
        super().__init__(window,'',lang)
        bar=ttk.Frame(window);bar.pack(fill='x',before=self.canvas)
        self.jump_label=ttk.Label(bar);self.jump_label.pack(side='left')
        self.jump_apply=ttk.Button(bar,command=self.apply_jump);self.jump_apply.pack(side='left')
        self.jump_discard=ttk.Button(bar,command=self.discard_jump);self.jump_discard.pack(side='left')
        self.refresh_jump()
    def refresh_wave(self):
        # Full R43 renderer and its mixins remain outside this bounded test.
        pass


class ControllerTests(unittest.TestCase):
    def test_exact_la05_controller_native_tr_en(self):
        for lang in ('TR','EN'):
            with self.subTest(language=lang), tempfile.TemporaryDirectory() as tmp:
                a,b,c,items=fixtures(Path(tmp));root=tk.Tk();errors=[]
                root.report_callback_exception=lambda *args:errors.append(args[1])
                try:
                    wb=ControllerFixture(root,lang);root.update();root.grab_set()
                    exercise(self,root,wb,lang,a,b,c,items,full=False)
                    self.assertFalse(errors,errors)
                finally:
                    for token in root.tk.splitlist(root.tk.call("after", "info")):
                        root.after_cancel(token)
                    root.destroy()


if __name__=='__main__':unittest.main()
