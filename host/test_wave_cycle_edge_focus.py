"""R40 real LA05 cycle-edge viewport navigation with synthetic disk recordings."""
import os
from pathlib import Path
import tempfile
import threading
import time
import tkinter as tk
import unittest
from unittest.mock import patch
import gui_la05
from diagnostic_jump import Jump
import wave_pair_report_review as inspection
from test_wave_cycle_spans import fixture
from test_wave_pair_focus_report import select


class CycleEdgeFocusTests(unittest.TestCase):
    def test_native_edge_focus_and_context_both_languages(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b,mem,report,rows=fixture(Path(tmp))
            original={p:p.read_bytes() for p in (a,b,mem,report)}
            root=tk.Tk();app=gui_la05.LA05App(root);callbacks=[]
            root.report_callback_exception=lambda *args:callbacks.append(args[1])
            def wait(condition):
                deadline=time.monotonic()+8
                while not condition():
                    if time.monotonic()>deadline:self.fail('Native timeout')
                    root.update();time.sleep(.01)
            try:
                for lang in ('TR','EN'):
                    app.lang.set(lang);app.rebuild();root.update();errors=[];real=gui_la05.ProtocolWorkbench
                    def factory(*args):
                        wb=real(*args);wb.window.after(60,lambda:exercise(wb));return wb
                    def exercise(wb):
                        try:
                            wb.window.geometry('800x600+0+0');wb.load(str(a));root.update()
                            wb.section_buttons['memory'].invoke();root.update();p=wb.pair_report_review
                            bar=wb.cycle_focus_bar;buttons=wb.cycle_focus_buttons
                            def idle():wait(lambda:wb.worker is None);root.update()
                            def show(role):
                                select(p,(role,1))
                                with patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=True):p.cycle_open_button.invoke();idle()
                                self.assertTrue(bar.winfo_ismapped())
                            def position(lo,span):wb.wave_action(lambda v:v.position(lo,span));root.update()
                            def bounds():v=wb.current_view();return v.lo,v.hi
                            def snapshot():
                                return (wb.index,wb.segments,wb.page_no,tuple(wb.cursors),wb.cycle_measurement_key(),
                                        wb.display_profile(),wb.active_jump,wb.cycle_marker,wb.info['text'],wb.pair_info['text'],
                                        p.preview_bounds,p.cursor_us,p.cursor2_us,p.cycle_focus_key,p.cycle_index)
                            def states():return tuple(str(x['state']) for x in buttons)
                            self.assertFalse(bar.winfo_manager());self.assertEqual(states(),('disabled',)*3)
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(report)):p.open_button.invoke();idle()
                            p.set_cursor(-200,0);p.set_cursor(1500,1);root.update();select(p,(0,1))
                            self.assertFalse(bar.winfo_manager())
                            j=Jump(str(a),rows[0]['sha256'],0,5,255,1,1,1,'first');wb.active_jump=j
                            show(0);self.assertEqual(states(),('normal',)*3)
                            self.assertIs(wb.active_jump,j)
                            self.assertEqual(tuple(x['text'].split()[-1] for x in buttons),('4','6','9'))
                            before=snapshot()
                            for i,tick in enumerate((4,6,9)):
                                position(18,2);buttons[i].invoke();root.update()
                                self.assertEqual(bounds(),(tick-1,tick+1));self.assertEqual(snapshot(),before)
                                self.assertIn('T 500 µs',wb.cycle_info['text'])
                            position(18,1);buttons[1].invoke();root.update();self.assertEqual(bounds(),(6,7))
                            self.assertEqual(snapshot(),before)
                            wb.wave_fit();root.update();full=bounds();buttons[2].invoke();root.update();self.assertEqual(bounds(),full)
                            position(18,2);wb.channel_visibility[0].set(False);wb.change_visibility(0);root.update()
                            hidden=snapshot();self.assertEqual(states(),('disabled',)*3)
                            buttons[0].invoke();wb.focus_cycle_edge(0);root.update();self.assertEqual(bounds(),(18,20));self.assertEqual(snapshot(),hidden)
                            wb.show_all_channels();root.update();self.assertEqual(states(),('normal',)*3)
                            buttons[0].invoke();root.update();self.assertEqual(bounds(),(3,5));self.assertEqual(snapshot(),before)
                            self.assertGreaterEqual(wb.canvas.winfo_height(),150);self.assertLessEqual(wb.section_view.winfo_height(),200)
                            self.assertLessEqual(bar.winfo_rooty()+bar.winfo_height(),wb.window.winfo_rooty()+wb.window.winfo_height())
                            visual=os.environ.get('R40_VISUAL_DIR')
                            if visual:
                                from PIL import ImageGrab
                                wb.window.geometry('1024x720+0+0');wb.section_buttons['memory'].invoke();root.update();position(18,4);buttons[1].invoke();root.update()
                                wb.window.lift();root.update();x,y=wb.window.winfo_rootx(),wb.window.winfo_rooty()
                                ImageGrab.grab(bbox=(x,y,x+wb.window.winfo_width(),y+wb.window.winfo_height())).save(Path(visual)/f'R40-{lang}.png')
                            # Real transfer worker is blocked only to make cancellation deterministic.
                            entered=threading.Event();actual=inspection.prepare_cycle_navigation
                            def blocked(*args):
                                entered.set()
                                if not wb.stop.wait(3):raise RuntimeError('Cancellation fixture timeout')
                                return actual(*args)
                            position(18,2);old=bounds();old_marker=wb.cycle_marker;old_cursors=tuple(wb.cursors)
                            with patch.object(inspection,'prepare_cycle_navigation',side_effect=blocked),patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=True):
                                p.cycle_open_button.invoke();wait(entered.is_set);wait(lambda:states()==('disabled',)*3)
                                buttons[0].invoke();wb.focus_cycle_edge(0);self.assertEqual(bounds(),old)
                                wb.stop.set();idle()
                            self.assertIs(wb.cycle_marker,old_marker);self.assertEqual(tuple(wb.cursors),old_cursors);self.assertEqual(bounds(),old)
                            self.assertEqual(states(),('normal',)*3);buttons[0].invoke();root.update();self.assertEqual(bounds(),(3,5))
                            p.verify_button.invoke();idle();p.set_cursor(-200,0);p.set_cursor(1500,1);root.update();show(1)
                            self.assertEqual(tuple(x['text'].split()[-1] for x in buttons),('20','22','23'))
                            position(100,2);buttons[2].invoke();root.update();self.assertEqual(bounds(),(22,24))
                            wb.move(1);root.update();self.assertFalse(bar.winfo_manager());self.assertEqual(states(),('disabled',)*3)
                            wb.move(-1);root.update();self.assertFalse(bar.winfo_manager());show(1)
                            wb.cursors[0]+=1;wb.draw();root.update();self.assertFalse(bar.winfo_manager());show(1)
                            position(100,2);old=bounds();b.write_bytes(original[b]+b' ')
                            try:
                                wb.focus_cycle_edge(0);root.update();self.assertEqual(bounds(),old);self.assertIsNone(wb.cycle_marker);self.assertFalse(bar.winfo_manager())
                            finally:b.write_bytes(original[b])
                            self.assertEqual({p:p.read_bytes() for p in original},original);self.assertEqual(wb.bookmarks,[]);self.assertEqual(wb.review_policies,{})
                            self.assertFalse(callbacks,callbacks)
                        except BaseException as exc:errors.append(exc)
                        finally:wb.close()
                    with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):root.nametowidget(root.cget('menu')).invoke(1)
                    if errors:raise errors[0]
                    self.assertIsNone(root.grab_current());self.assertFalse(callbacks,callbacks)
            finally:
                app.close()
                def closed():
                    try:return not root.winfo_exists()
                    except tk.TclError:return True
                wait(closed)
