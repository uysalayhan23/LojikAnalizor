"""Actual LA05 menu, three cycle tools and neighboring diagnostics."""
import gc
import tempfile
import threading
import time
import tkinter as tk
from tkinter import ttk
import unittest
from pathlib import Path
from unittest.mock import patch
from gui_la05 import LA05App, ProtocolWorkbench
from test_cycle_reference import recording

LABELS=(('Süre referansı ve sapma teşhisi','Dwell reference diagnosis'),
        ('Makine çevrim teşhisi','Machine cycle diagnosis'),
        ('Referans çevrim öğrenme','Cycle reference learning'))


def widgets(win,cls):
    return [w for c in win.winfo_children() for w in ([c] if isinstance(c,cls) else [])+widgets(c,cls)]


def button(win,label):
    return next(w for w in widgets(win,ttk.Button) if w.cget('text')==label)


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.dir=Path(self.temp.name)
        self.root=tk.Tk();self.errors=[];self.root.report_callback_exception=lambda *a:self.errors.append(a[1]);self.addCleanup(self.cleanup)
    def cleanup(self):
        for timer in self.root.tk.splitlist(self.root.tk.call('after','info')):self.root.tk.call('after','cancel',timer)
        self.root.destroy();gc.collect();self.assertFalse(self.errors)
    def wait(self,fn):
        until=time.monotonic()+6
        while not fn() and time.monotonic()<until:self.root.update();time.sleep(.005)
        self.assertTrue(fn(),'Timed out waiting for actual widget result')
    def wb(self,lang,path):
        win=tk.Toplevel(self.root);wb=ProtocolWorkbench(win,language=lang);win.grab_set();wb.load(path);self.root.update();self.assertIsNotNone(wb.index);return wb
    def modal(self,wb,label,exercise):
        errors=[]
        def inside():
            child=None
            try:
                child=next(w for w in wb.window.winfo_children() if isinstance(w,tk.Toplevel))
                self.assertIs(child.grab_current(),child);exercise(child)
            except BaseException as e:errors.append(e)
            finally:
                if child is not None and child.winfo_exists():
                    command=child.protocol('WM_DELETE_WINDOW')
                    if command:child.tk.call(command)
                    else:child.destroy()
        self.root.after(60,inside);button(wb.window,label).invoke()
        if errors:raise errors[0]
        self.assertIs(wb.window.grab_current(),wb.window)
        self.assertFalse([c for c in wb.window.winfo_children() if isinstance(c,tk.Toplevel)])
    def fill_reference(self,child,ref,target):
        entries=[e for e in widgets(child,ttk.Entry) if type(e) is ttk.Entry]
        self.assertEqual(entries[-1].get(),str(target));entries[-2].insert(0,str(ref))
    def waveform(self,child,expected):
        def found():
            return any(c.itemcget(i,'text')==expected for c in widgets(child,tk.Canvas) for i in c.find_all() if c.type(i)=='text')
        self.wait(found)
        self.assertTrue(any(len(c.find_all())>=18 for c in widgets(child,tk.Canvas)))
    def test_actual_app_menu_and_guard(self):
        app=LA05App(self.root);app.demo();self.assertTrue(app.canvas.find_all());menu=self.root.nametowidget(self.root.cget('menu'));errors=[]
        for lang in ('TR','EN'):
            app.lang.set(lang);idx=int(lang=='EN')
            def inspect():
                child=None
                try:
                    child=next(c for c in self.root.winfo_children() if isinstance(c,tk.Toplevel));self.root.update_idletasks()
                    for labels in LABELS:
                        b=button(child,labels[idx]);self.assertTrue(b.winfo_ismapped());self.assertLessEqual(b.winfo_rootx()+b.winfo_width(),child.winfo_rootx()+child.winfo_width());b.invoke()
                    self.assertFalse([c for c in child.winfo_children() if isinstance(c,tk.Toplevel)])
                    self.assertIs(child.grab_current(),child)
                except BaseException as e:errors.append(e)
                finally:
                    if child is not None:child.tk.call(child.protocol('WM_DELETE_WINDOW'))
            self.root.after(60,inspect);menu.invoke(0)
            if errors:raise errors[0]
    def test_dwell_bilingual_menu_and_wave(self):
        ref=self.dir/'dwell-a';target=self.dir/'dwell-b';recording(ref,[0]+[1]*2+[0]*2+[1]*4+[0]*3+[2]*2+[0]);recording(target,[0]*127+[1]*5+[0,0])
        for lang in ('TR','EN'):
            i=int(lang=='EN');wb=self.wb(lang,target)
            def exercise(child):
                self.assertEqual(child.title(),LABELS[0][i]);self.fill_reference(child,ref,target)
                button(child,('Model oluştur','Build model')[i]).invoke();compare=button(child,('Karşılaştır','Compare')[i]);self.wait(lambda:str(compare['state'])=='normal');compare.invoke()
                table=next(t for t in widgets(child,ttk.Treeview) if 'bounds' in t['columns']);self.wait(lambda:bool(table.get_children()));self.assertEqual(table.item('0','values')[1],'5');table.selection_set('0');self.root.update()
                button(child,('Son örnek','Last sample')[i]).invoke();self.waveform(child,'P2 | tick 132')
            self.modal(wb,LABELS[0][i],exercise);wb.close();self.wait(lambda:not wb.window.winfo_exists())
    def test_cycle_bilingual_menu_and_deviation(self):
        target=self.dir/'cycle';recording(target,[2]*127+[0,3,1,0,1,1,3,0,1,1,1,1,1,1,1])
        for lang in ('TR','EN'):
            i=int(lang=='EN');wb=self.wb(lang,target)
            def exercise(child):
                self.assertEqual(child.title(),LABELS[1][i]);self.assertIn(str(target),[w.get() for w in widgets(child,ttk.Entry)])
                button(child,('İncele','Analyze')[i]).invoke();table=next(t for t in widgets(child,ttk.Treeview) if 'mismatch' in t['columns']);self.wait(lambda:bool(table.get_children()));self.assertEqual(table.item('0','values')[1],('Kısa','Short')[i]);table.selection_set('0');self.root.update();button(child,('İlk sapma','First deviation')[i]).invoke();self.waveform(child,'P2 | tick 129')
            self.modal(wb,LABELS[1][i],exercise);wb.close();self.wait(lambda:not wb.window.winfo_exists())
    def test_learn_bilingual_menu_and_closing(self):
        ref=self.dir/'learn-a';target=self.dir/'learn-b';recording(ref,[2,0,1,0,1,1,0,3,0,3,3,0,2,0,1]);recording(target,[2]*127+[0,1,1,1,0,3])
        for lang in ('TR','EN'):
            i=int(lang=='EN');wb=self.wb(lang,target)
            def exercise(child):
                self.assertEqual(child.title(),LABELS[2][i]);self.fill_reference(child,ref,target);button(child,('Öğren','Learn')[i]).invoke();compare=button(child,('Karşılaştır','Compare')[i]);self.wait(lambda:str(compare['state'])=='normal');compare.invoke();table=next(t for t in widgets(child,ttk.Treeview) if 'closing' in t['columns']);self.wait(lambda:bool(table.get_children()));self.assertEqual(table.item('0','values')[1],'4');table.selection_set('0');self.root.update();button(child,('Kapanış','Closing entry')[i]).invoke();self.waveform(child,'P2 | tick 132')
            self.modal(wb,LABELS[2][i],exercise);wb.close();self.wait(lambda:not wb.window.winfo_exists())
    def test_reference_active_close_joins(self):
        ref=self.dir/'ref';target=self.dir/'large';recording(ref,[2,0,1,0,1,1,0,3]);recording(target,[2,0,1,1]*20000)
        wb=self.wb('EN',target);workers=[]
        def exercise(child):
            self.fill_reference(child,ref,target);button(child,'Learn').invoke();compare=button(child,'Compare');self.wait(lambda:str(compare['state'])=='normal');before=set(threading.enumerate());compare.invoke();workers.extend(t for t in threading.enumerate() if t not in before);self.assertTrue(any(t.is_alive() for t in workers))
        self.modal(wb,LABELS[2][1],exercise);self.assertTrue(workers);self.assertFalse(any(t.is_alive() for t in workers));wb.close();self.wait(lambda:not wb.window.winfo_exists())
    def test_neighbor_profile_matrix_reference(self):
        ref=self.dir/'other';target=self.dir/'current';recording(ref,[0,1,0,3,0]);recording(target,[0]*128+[2,2,0]);wb=self.wb('EN',target)
        def profile(child):
            entries=[w for w in widgets(child,ttk.Entry) if type(w) is ttk.Entry];self.assertEqual(entries[-2].get(),str(target));entries[-1].insert(0,str(ref));button(child,'Compare A/B').invoke();table=widgets(child,ttk.Treeview)[0];self.wait(lambda:len(table.get_children())==2)
        self.modal(wb,'Machine diagnosis profiles',profile)
        def matrix(child):
            button(child,'Analyze').invoke();tables=widgets(child,ttk.Treeview);self.wait(lambda:len(tables[1].get_children())==2);self.assertEqual(tables[0].item('0','values')[1],'129')
        self.modal(wb,'State and transition diagnosis',matrix)
        def reference(child):
            with patch('transition_reference_gui.filedialog.askopenfilename',return_value=str(ref)):button(child,'Build from recording').invoke()
            compare=button(child,'Compare current recording');self.wait(lambda:str(compare['state'])=='normal');compare.invoke();table=widgets(child,ttk.Treeview)[0];self.wait(lambda:len(table.get_children())==6);self.assertEqual(table.item('o0','values')[0],'New state')
        self.modal(wb,'Reference transition diagnosis',reference);wb.close();self.wait(lambda:not wb.window.winfo_exists())
