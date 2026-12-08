"""R43-R7: actual LA05 root to R6 diagnosis, no substitute GUI classes."""
import csv
import gc
import tempfile
import time
import tkinter as tk
from tkinter import ttk
import unittest
from pathlib import Path
from unittest.mock import patch
import gui_la05
import multi_cycle_reference_gui as mref
import cycle_step_report_gui as rep
import cycle_step_burden_gui as burden
import cycle_step_matrix_gui as matrix
import cycle_step_events_gui as events
import cycle_step_event_context_gui as context
from test_cycle_step_report_integration import recording


def walk(w):
    for child in w.winfo_children():
        yield child
        yield from walk(child)


def exists(w):
    try:return bool(w.winfo_exists())
    except tk.TclError:return False


class RootChainTests(unittest.TestCase):
    def wait(self,condition):
        deadline=time.monotonic()+12
        while not condition() and time.monotonic()<deadline:self.root.update();time.sleep(.01)
        self.assertTrue(condition(),'Native UI timeout');self.root.update()

    def ready(self,app):
        self.wait(lambda:app.job is None)
        self.assertIsNotNone(app.result,app.info.cget('text'))

    def button(self,parent,label):
        return next(w for w in walk(parent) if isinstance(w,ttk.Button) and w.cget('text')==label)

    def modal(self,parent,button,module,name,exercise):
        # Capture the real constructor, not a replacement implementation.
        real=getattr(module,name);made=[];errors=[]
        def factory(*args,**kwargs):
            app=real(*args,**kwargs);made.append(app)
            app.root.after(60,lambda:inspect(app));return app
        def inspect(app):
            try:
                self.assertIs(app.root.grab_current(),app.root)
                exercise(app)
            except BaseException as exc:errors.append(exc)
            finally:
                if exists(app.root):app.close()
        with patch.object(module,name,side_effect=factory):button.invoke()
        if errors:raise errors[0]
        self.assertEqual(len(made),1);self.assertFalse(exists(made[0].root));self.assertIsNone(made[0].job)
        self.assertIs(parent.grab_current(),parent)

    def test_real_la05_root_to_r6_both_languages(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        a=recording(p/'a.jsonl',[(2,8),(4,6)]);b=recording(p/'b.jsonl',[(6,4)])
        x=recording(p/'x.jsonl',[(7,3)]*130+[(12,1)]+[(7,3)]*18+[(12,1),(1,9)]+[(7,3)]*149,126)
        y=recording(p/'y.jsonl',[(4,6)]*10)
        self.root=tk.Tk();callbacks=[];self.root.report_callback_exception=lambda *a:callbacks.append(a[1]);app=gui_la05.LA05App(self.root)
        try:
            for lang in ('TR','EN'):
                tr=lang=='TR';app.lang.set(lang);app.rebuild();self.root.update();self.assertIn('LA05',self.root.title());made=[];errors=[]
                real=gui_la05.ProtocolWorkbench
                def factory(*args,**kwargs):
                    wb=real(*args,**kwargs);made.append(wb);self.root.after(60,lambda:exercise_workbench(wb));return wb
                def exercise_workbench(wb):
                    try:
                        self.assertIs(wb.window.grab_current(),wb.window);self.assertIn('LA05',wb.window.title());self.assertEqual(wb.tr,tr)
                        wb.section_buttons['diagnostics'].invoke();self.root.update()
                        start=self.button(wb.window,'Çoklu kayıt çevrim referansı' if tr else 'Multi-record cycle reference')
                        self.assertIn(start,wb.controls);self.assertTrue(start.winfo_ismapped());self.assertGreater(wb.canvas.winfo_height(),100)
                        self.assertLess(start.winfo_rooty(),wb.canvas.winfo_rooty())
                        start.invoke();self.assertFalse(any(isinstance(w,tk.Toplevel) for w in wb.window.winfo_children()))
                        with patch('gui_la04.filedialog.askopenfilename',return_value=str(x.path)):self.button(wb.window,'Aç' if tr else 'Open').invoke()
                        self.assertEqual(str(wb.index.path),str(x.path));self.assertTrue(wb.segments)
                        # Failure to load an optional unrelated tool must not close root or open an orphan window.
                        with patch.dict(vars(gui_la05)):
                            vars(gui_la05).pop('DecoderPanel',None)
                            with patch('gui_la05.import_module',side_effect=ImportError('unavailable')),patch('gui_la05.messagebox.showerror') as err:
                                self.assertIsNone(wb.resolve_tool('DecoderPanel'));err.assert_called_once()
                        self.assertFalse(any(isinstance(w,tk.Toplevel) for w in wb.window.winfo_children()))
                        self.modal(wb.window,start,mref,'MultiReferenceApp',exercise_reference)
                    except BaseException as exc:errors.append(exc)
                    finally:
                        if exists(wb.window):wb.close()
                def exercise_reference(r):
                    self.assertEqual(r.target.get(),str(x.path));self.assertIn('1.',r.workflow.cget('text'));self.assertEqual(str(r.step_button.cget('state')),'disabled')
                    entry=next(w for w in walk(r.root) if isinstance(w,ttk.Entry) and str(w.cget('textvariable'))==str(r.reference))
                    choose=next(w for w in entry.master.winfo_children() if isinstance(w,ttk.Button))
                    with patch('multi_cycle_reference_gui.filedialog.askopenfilenames',return_value=(str(a.path),str(b.path))):choose.invoke()
                    r.learn_button.invoke();self.wait(lambda:r.job is None);self.assertIsNotNone(r.model,r.info.cget('text'));self.assertIn('4.',r.workflow.cget('text'))
                    model_path=p/(lang+'.json')
                    with patch('multi_cycle_reference_gui.filedialog.asksaveasfilename',return_value=str(model_path)):r.save_button.invoke()
                    original=model_path.read_bytes()
                    with patch('multi_cycle_reference_gui.filedialog.askopenfilename',return_value=str(model_path)):r.load_button.invoke()
                    self.assertFalse(r.source_paths);self.assertIn('2.',r.workflow.cget('text'))
                    def missing(child):
                        self.assertIsNone(child.job);self.assertIsNone(child.result);self.assertEqual(str(child.analyze_button.cget('state')),'disabled');self.assertEqual(str(child.report_button.cget('state')),'disabled')
                    self.modal(r.root,r.step_button,mref,'StepTimingApp',missing)
                    with patch('multi_cycle_reference_gui.filedialog.askopenfilenames',return_value=(str(a.path),str(a.path))):choose.invoke()
                    def wrong(child):
                        self.wait(lambda:child.job is None);self.assertIsNone(child.result);self.assertEqual(str(child.report_button.cget('state')),'disabled');self.assertIn('Duplicate',child.info.cget('text'))
                    self.modal(r.root,r.step_button,mref,'StepTimingApp',wrong)
                    with patch('multi_cycle_reference_gui.filedialog.askopenfilenames',return_value=(str(a.path),str(b.path))):choose.invoke()
                    self.assertIn('4.',r.workflow.cget('text'))
                    self.modal(r.root,r.step_button,mref,'StepTimingApp',exercise_step)
                    self.assertEqual(model_path.read_bytes(),original)
                def exercise_step(s):
                    # No manual Analyze click: the existing R42 entry starts verification and diagnosis.
                    self.ready(s);self.assertEqual(str(s.path),str(x.path));self.assertEqual(str(s.report_button.cget('state')),'normal');self.assertIn('2–8',s.workflow.cget('text'))
                    self.modal(s.root,s.report_button,rep,'ReportTrendApp',exercise_report)
                def exercise_report(r):
                    self.assertEqual(r.paths,(str(x.path),))
                    with patch('cycle_step_trend_gui.filedialog.askopenfilenames',return_value=(str(x.path),str(y.path))):r.choose_button.invoke()
                    r.run_button.invoke();self.ready(r);self.assertEqual(r.result['reports'][0]['n'],300)
                    self.modal(r.root,r.burden_button,burden,'BurdenApp',exercise_burden)
                def exercise_burden(b):
                    self.ready(b);self.assertEqual(b.result['reports'][0]['excess_ticks'],310);self.assertEqual(b.result['reports'][0]['steps'][0]['excess_ticks'],309)
                    self.modal(b.root,b.matrix_button,matrix,'MatrixApp',exercise_matrix)
                def exercise_matrix(m):
                    m.select(0,1);self.modal(m.root,m.events_button,events,'EventsApp',exercise_events)
                def exercise_events(e):
                    self.ready(e);self.assertEqual(e.result['total'],300);self.assertEqual(e.result['rows'][1]['occurrence'],150)
                    e.rows.selection_set('1');self.root.update()
                    self.modal(e.root,e.context_button,context,'ContextApp',exercise_context)
                    out=p/(lang+'.csv')
                    with patch('cycle_step_events_gui.filedialog.asksaveasfilename',return_value=str(out)):e.export_button.invoke()
                    self.wait(lambda:e.job is None);self.assertTrue(out.exists(),e.info.cget('text'))
                    with out.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
                    self.assertEqual(len(rows),301);self.assertEqual(rows[150]['occurrence'],'150');self.assertEqual(rows[150]['retained_rank'],'2')
                def exercise_context(c):
                    self.ready(c);self.assertEqual(c.result['occurrence'],150);self.assertEqual(c.result['total_ticks'],13)
                    c.rows.selection_set('2');self.root.update();c.endpoint.current(1);c.go.invoke();self.wait(lambda:c.job is None)
                    self.assertEqual(c.wave[:2],c.result['rows'][1]['last']);self.assertTrue(c.canvas.find_all())
                with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):
                    menu=self.root.nametowidget(self.root.cget('menu'));self.assertEqual(menu.entrycget(1,'label'),'LA04 Olay / Events');menu.invoke(1)
                if errors:raise errors[0]
                self.assertEqual(len(made),1);self.assertFalse(exists(made[0].window));self.assertIsNone(self.root.grab_current());self.assertFalse(callbacks,callbacks)
        finally:
            if exists(self.root):app.close();self.wait(lambda:not exists(self.root))
            gc.collect()


if __name__=='__main__':unittest.main()
