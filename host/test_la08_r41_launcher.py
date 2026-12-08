"""Native LA05 menu acceptance: real constructors, widgets and recorded data."""
import gc
import tempfile
import time
import tkinter as tk
from tkinter import ttk
import unittest
from pathlib import Path
from unittest.mock import patch
import gui_la05
import dwell_workbench
import cycle_reference_gui
from test_cycle_reference import recording

NEW = (
    ('Süre referansı ve sapma teşhisi', 'Dwell reference diagnosis'),
    ('Makine çevrim teşhisi', 'Machine cycle diagnosis'),
    ('Referans çevrim öğrenme', 'Cycle reference learning'),
)
NEIGHBORS = (
    ('Kanal tepki süresi','Channel response timing'),
    ('Çok adımlı sinyal sırası','Multi-step signal order'),
    ('Seviye koşulu','Level rule'),
    ('Çoklu kural teşhisi','Multi-rule diagnosis'),
    ('Makine teşhis profilleri','Machine diagnosis profiles'),
    ('Durum ve geçiş teşhisi','State and transition diagnosis'),
    ('Referans geçiş teşhisi','Reference transition diagnosis'),
    ('Protokol çözümleme','Protocol decode'),
    ('Kayıt geneli UART','Recording-wide UART'),
    ('Kayıt geneli SPI/I2C','Recording-wide SPI/I2C'),
    ('Darbe ara / CSV','Pulse search / CSV'),
)


def walk(w):
    for child in w.winfo_children():
        yield child
        yield from walk(child)


def exists(w):
    try:return bool(w.winfo_exists())
    except tk.TclError:return False


class LauncherTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.dir=Path(d.name)
        self.root=tk.Tk();self.errors=[];self.root.report_callback_exception=lambda *a:self.errors.append(a[1])
        self.app=gui_la05.LA05App(self.root);self.addCleanup(self.cleanup)
        self.a=self.dir/'reference.jsonl';self.b=self.dir/'target.jsonl'
        recording(self.a,[2,0,1,0,1,1,0,3,0,3,3,0,2,0,1])
        recording(self.b,[2]*127+[0,1,1,1,0,3])

    def wait(self,fn):
        deadline=time.monotonic()+5
        while not fn() and time.monotonic()<deadline:
            self.root.update();time.sleep(.01)
        self.assertTrue(fn(), 'GUI timeout')

    def cleanup(self):
        if exists(self.root):
            self.app.close();self.wait(lambda:not exists(self.root))
        self.assertFalse(self.errors);gc.collect()

    def button(self,wb,label):
        return next(w for w in walk(wb.window) if isinstance(w,ttk.Button) and w.cget('text')==label)

    def actual_menu(self,lang,exercise):
        self.app.lang.set(lang);self.app.rebuild();self.root.update()
        real=gui_la05.ProtocolWorkbench;built=[];errors=[]
        def factory(*args,**kwargs):
            wb=real(*args,**kwargs);built.append(wb);return wb
        def inspect():
            try:
                self.assertEqual(len(built),1);wb=built[0]
                self.assertIsInstance(wb,real);self.assertEqual(wb.tr,lang=='TR')
                self.assertIs(wb.window.grab_current(),wb.window)
                with patch('gui_la04.filedialog.askopenfilename',return_value=str(self.b)):
                    self.button(wb,'Aç' if wb.tr else 'Open').invoke()
                self.assertEqual(str(wb.index.path),str(self.b));self.assertTrue(wb.segments)
                exercise(wb)
            except BaseException as exc:errors.append(exc)
            finally:
                if built and exists(built[0].window):built[0].close()
        with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):
            self.root.after(60,inspect)
            menu=self.root.nametowidget(self.root.cget('menu'))
            self.assertEqual(menu.entrycget(1,'label'),'LA04 Olay / Events')
            menu.invoke(1)
        if errors:raise errors[0]
        self.assertEqual(len(built),1);self.assertFalse(exists(built[0].window));self.assertIsNone(self.root.grab_current())
        self.assertFalse(self.errors)

    def modal(self,wb,label,title,exercise=None):
        errors=[];seen=[]
        def inspect():
            children=[w for w in wb.window.winfo_children() if isinstance(w,tk.Toplevel)]
            try:
                self.assertEqual(len(children),1);child=children[0];seen.append(child)
                self.assertIs(child.grab_current(),child);self.assertEqual(child.title(),title)
                if exercise:exercise(child)
            except BaseException as exc:errors.append(exc)
            finally:
                for child in children:
                    if exists(child):
                        cmd=child.protocol('WM_DELETE_WINDOW')
                        if cmd:child.tk.call(cmd)
                        else:child.destroy()
        self.root.after(60,inspect);b=self.button(wb,label);self.assertIn(b,wb.controls)
        self.assertTrue(b.winfo_ismapped());b.invoke()
        if errors:raise errors[0]
        self.assertEqual(len(seen),1);self.assertFalse(exists(seen[0]));self.assertIs(wb.window.grab_current(),wb.window)

    def new_panel(self,wb,i,module,name,exercise):
        real=getattr(module,name);made=[];label=NEW[i][0 if wb.tr else 1]
        def factory(*args,**kwargs):
            a=real(*args,**kwargs);made.append(a);return a
        def inspect(child):
            self.assertEqual(len(made),1);a=made[0]
            self.assertIsInstance(a,real);self.assertIs(a.root,child)
            self.assertEqual(a.target.get(),str(self.b));self.assertEqual(a.tr,wb.tr)
            exercise(a)
        with patch.object(module,name,side_effect=factory):self.modal(wb,label,label,inspect)
        self.assertIsNone(made[0].job)

    def test_r39_tr_menu_and_dwell_result(self):
        def exercise(a):
            a.refpath.set(str(self.a));a.create.invoke();self.wait(lambda:a.job is None);self.assertIsNotNone(a.model)
            a.compare.invoke();self.wait(lambda:a.job is None);self.assertEqual(a.result['counts']['long'],1)
            a.rows.selection_set('0');self.root.update();a.nav['first'].invoke();self.wait(lambda:a.job is None);self.assertIsNotNone(a.wave)
        self.actual_menu('TR',lambda wb:self.new_panel(wb,0,dwell_workbench,'DwellApp',exercise))

    def test_r40_en_menu_and_cycle_result(self):
        def exercise(a):
            a.run.invoke();self.wait(lambda:a.job is None);self.assertEqual(a.result['counts']['different'],1)
            a.rows.selection_set('0');self.root.update();a.nav['mismatch'].invoke();self.wait(lambda:a.job is None);self.assertIsNotNone(a.wave)
        self.actual_menu('EN',lambda wb:self.new_panel(wb,1,gui_la05,'CycleApp',exercise))

    def test_r41_en_menu_and_learned_result(self):
        def exercise(a):
            a.reference.set(str(self.a));a.learn_button.invoke();self.wait(lambda:a.job is None);self.assertEqual(len(a.model['variants']),3)
            a.compare_button.invoke();self.wait(lambda:a.job is None);self.assertEqual(a.result['counts']['long'],1)
            a.rows.selection_set('0');self.root.update();a.nav['closing'].invoke();self.wait(lambda:a.job is None);self.assertEqual(a.wave[:2],(1,132))
        self.actual_menu('EN',lambda wb:self.new_panel(wb,2,cycle_reference_gui,'ReferenceApp',exercise))

    def test_other_language_new_entries(self):
        self.actual_menu('TR',lambda wb:[self.new_panel(wb,i,m,n,lambda a:None) for i,m,n in ((1,gui_la05,'CycleApp'),(2,cycle_reference_gui,'ReferenceApp'))])
        self.actual_menu('EN',lambda wb:self.new_panel(wb,0,dwell_workbench,'DwellApp',lambda a:None))

    def test_no_record_and_busy_guards(self):
        def exercise(wb):
            index=wb.index
            for label in (pair[1] for pair in NEW):
                wb.index=None;self.button(wb,label).invoke();self.assertFalse(any(isinstance(w,tk.Toplevel) for w in wb.window.winfo_children()))
                wb.index=index;wb.worker=True
                try:self.button(wb,label).invoke();self.assertFalse(any(isinstance(w,tk.Toplevel) for w in wb.window.winfo_children()))
                finally:wb.worker=None
        self.actual_menu('EN',exercise)

    def test_r41_close_active_job_and_restore_grab(self):
        def exercise(a):
            long=self.dir/'long.jsonl';recording(long,[2]+[0,1,0,3]*4000+[2]);a.reference.set(str(long))
            a.learn_button.invoke();self.assertIsNotNone(a.job);self.assertTrue(a.job.is_alive())
            worker=a.job;a.close();self.wait(lambda:not exists(a.root));self.assertFalse(worker.is_alive());self.assertTrue(a.stop.is_set())
        self.actual_menu('TR',lambda wb:self.new_panel(wb,2,cycle_reference_gui,'ReferenceApp',exercise))

    def test_all_existing_neighbor_menus(self):
        titles=['Channel response timing','Multi-step signal order','Level rule','Multi-rule diagnosis','Machine diagnosis profiles','State and transition diagnosis','Reference transition diagnosis','LA05 Protocol decode','Recording-wide UART','Recording-wide protocol search','Pulse search']
        def exercise(wb):
            for pair,title in zip(NEIGHBORS,titles):
                with self.subTest(panel=pair[1]):self.modal(wb,pair[1],title)
        self.actual_menu('EN',exercise)


if __name__=='__main__':unittest.main()
