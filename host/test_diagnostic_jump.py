"""R43-R8: actual Workbench staged event and neighboring-step navigation."""
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
import gui_la05
import cycle_step_events_gui as events_gui
import cycle_step_event_context_gui as context_gui
import multi_cycle_reference as multi
import cycle_step_timing as step
import cycle_step_burden as burden
from pulse_search import fingerprint
from test_cycle_step_report_integration import recording
import test_la08_r43_root as helper


class JumpTests(unittest.TestCase):
    wait=helper.RootChainTests.wait
    ready=helper.RootChainTests.ready
    button=helper.RootChainTests.button

    def test_actual_workbench_staged_jump_both_languages(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        a=recording(p/'a',[(2,8),(4,6)]);b=recording(p/'b',[(6,4)])
        x=recording(p/'x',[(7,3)]*130+[(12,1)]+[(7,3)]*18+[(12,1),(1,9)]+[(7,3)]*149,126)
        y=recording(p/'y',[(4,6)]*10);original=x.path.read_bytes()
        e=step.learn([a,b],multi.learn([a,b],'Jump',3,0));snap=burden.compare([x,y],e,(0,1),[fingerprint(t,lambda:False) for t in (x,y)])
        self.root=tk.Tk();app=gui_la05.LA05App(self.root);callbacks=[];self.root.report_callback_exception=lambda *args:callbacks.append(args[1])
        try:
            for lang in ('TR','EN'):
                app.lang.set(lang);app.rebuild();self.root.update();errors=[];built=[];real=gui_la05.ProtocolWorkbench
                def factory(*args):
                    wb=real(*args);built.append(wb);wb.window.after(60,lambda:exercise(wb));return wb
                def exercise(wb):
                    try:
                        wb.load(str(y.path));before=wb.index;self.assertEqual(str(wb.jump_apply['state']),'disabled');self.assertIs(wb.window.grab_current(),wb.window)
                        positions=[];child_errors=[]
                        real_event=events_gui.EventsApp
                        def event_factory(*args):
                            ev=real_event(*args);ev.root.after(60,lambda:inspect(ev));return ev
                        def inspect(ev):
                            try:
                                self.ready(ev);ev.rows.selection_set('1');self.root.update();row=ev.result['rows'][1]
                                self.assertEqual(row['occurrence'],150);ev.jump_button.invoke();self.assertEqual((wb.pending_jump.page,wb.pending_jump.tick),row['first']);positions.append(wb.pending_jump)
                                self.assertIs(wb.index,before);self.assertIs(ev.root.grab_current(),ev.root);wb.jump_apply.invoke();self.assertIsNone(wb.worker)
                            except BaseException as exc:child_errors.append(exc)
                            finally:ev.close()
                        with patch.object(events_gui,'EventsApp',side_effect=event_factory):events_gui.open_events(wb.window,lang,e,str(x.path),snap,0,1)
                        if child_errors:raise child_errors[0]
                        j=positions[0];self.assertIs(wb.window.grab_current(),wb.window)
                        with patch('gui_la05.messagebox.askyesno',return_value=False) as ask:wb.jump_apply.invoke();ask.assert_called_once()
                        self.assertIs(wb.index,before);self.assertIs(wb.pending_jump,j)
                        with patch('gui_la05.messagebox.askyesno',return_value=True) as ask:wb.jump_apply.invoke();ask.assert_called_once()
                        self.wait(lambda:wb.worker is None);self.assertIsNone(wb.pending_jump);self.assertEqual(wb.page_no,j.page);self.assertEqual(wb.cursors,[j.tick,j.tick+1]);self.assertEqual(wb.index.path,j.path);self.assertTrue(wb.canvas.find_withtag('diagnostic_jump'));self.assertIn('stopped',wb.status['text']);self.assertIn(j.sha256,wb.status['text'])
                        # Actual context modal, same source, different endpoint; no extra confirmation.
                        real_event=events_gui.EventsApp
                        def inspect_context(ev):
                            try:
                                self.ready(ev);ev.rows.selection_set('1');self.root.update();real_context=context_gui.ContextApp
                                def cf(*args):
                                    c=real_context(*args);c.root.after(60,lambda:ci(c));return c
                                def ci(c):
                                    try:
                                        self.ready(c);c.rows.selection_set('2');self.root.update();c.endpoint.current(1);c.jump_button.invoke();positions.append(wb.pending_jump)
                                        self.assertEqual((wb.pending_jump.page,wb.pending_jump.tick),c.result['rows'][1]['last']);self.assertIs(c.root.grab_current(),c.root)
                                    except BaseException as exc:child_errors.append(exc)
                                    finally:c.close()
                                with patch.object(context_gui,'ContextApp',side_effect=cf):ev.context_button.invoke()
                                self.assertIs(ev.root.grab_current(),ev.root)
                            except BaseException as exc:child_errors.append(exc)
                            finally:ev.close()
                        def ef(*args):
                            ev=real_event(*args);ev.root.after(60,lambda:inspect_context(ev));return ev
                        with patch.object(events_gui,'EventsApp',side_effect=ef):events_gui.open_events(wb.window,lang,e,str(x.path),snap,0,1)
                        if child_errors:raise child_errors[0]
                        j=positions[1];self.assertEqual(j.ordinal,2);self.assertEqual(j.endpoint,'last')
                        with patch('gui_la05.messagebox.askyesno') as ask:wb.jump_apply.invoke();ask.assert_not_called()
                        self.wait(lambda:wb.worker is None);self.assertEqual(wb.cursors,[j.tick,j.tick+1]);self.assertEqual(wb.active_jump,j)
                        # Explicitly re-stage a ticket, mutate original bytes, fail closed without losing view.
                        self.assertTrue(wb.stage_jump(j));view=(wb.index,wb.page_no,wb.segments[:],wb.cursors[:]);x.path.write_bytes(original+b' ')
                        try:
                            wb.jump_apply.invoke();self.wait(lambda:wb.worker is None);self.assertEqual((wb.index,wb.page_no,wb.segments,wb.cursors),view);self.assertEqual(wb.pending_jump,j);self.assertIn('differs',wb.status['text'])
                        finally:x.path.write_bytes(original)
                        wb.jump_discard.invoke();self.assertIsNone(wb.pending_jump);wb.move(1);self.assertFalse(wb.canvas.find_withtag('diagnostic_jump'))
                    except BaseException as exc:errors.append(exc)
                    finally:wb.close()
                with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):self.root.nametowidget(self.root.cget('menu')).invoke(1)
                if errors:raise errors[0]
                self.assertEqual(len(built),1);self.assertIsNone(self.root.grab_current());self.assertFalse(callbacks,callbacks)
        finally:
            app.close();self.wait(lambda:not helper.exists(self.root))


if __name__=='__main__':unittest.main()
