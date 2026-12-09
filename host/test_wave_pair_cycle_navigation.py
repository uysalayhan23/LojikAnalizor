"""R36 real LA05 cycle transfer, using synthetic on-disk recordings."""
import os
from pathlib import Path
import tempfile
import threading
import time
import tkinter as tk
import unittest
from unittest.mock import patch
import gui_la05
import wave_pair_report_review as inspection
from pulse_search import ScanCancelled
from test_wave_pair_focus_report import create_fixture, select
import wave_pair_cycle_focus as focus
import wave_pair_preview as preview


class CycleNavigationTests(unittest.TestCase):
    def test_exact_cycle_and_stale_non_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b,mem,report,rows=create_fixture(Path(tmp))
            snap=inspection.inspect_report(str(report)); cursors=(-200,1500)
            interval=preview.inspect_cycles(snap['preview'],*cursors)
            selected=focus.focus(snap['preview'],interval,(0,1),0)
            result=inspection.prepare_cycle_navigation(snap,(0,1),0,cursors,selected)
            self.assertEqual(result[5]['a'],4);self.assertEqual(result[5]['b'],9)
            self.assertEqual(result[4]['ticks'],(4,6,9))
            for bad in (dict(selected,ticks=(4,7,9)),dict(selected,total_us=600)):
                with self.assertRaises(ValueError):inspection.prepare_cycle_navigation(snap,(0,1),0,cursors,bad)
            with self.assertRaises(ValueError):inspection.prepare_cycle_navigation(snap,(0,1),1,cursors,selected)
            with self.assertRaises(ScanCancelled):inspection.prepare_cycle_navigation(snap,(0,1),0,cursors,selected,lambda:True)
            raw=b.read_bytes();b.write_bytes(raw+b' ')
            with self.assertRaises(ValueError):inspection.prepare_cycle_navigation(snap,(0,1),0,cursors,selected)
            b.write_bytes(raw)
            snap=inspection.inspect_report(str(report))
            report.write_bytes(report.read_bytes()+b' ')
            with self.assertRaises(ValueError):inspection.prepare_cycle_navigation(snap,(0,1),0,cursors,selected)

    def test_native_transfer_confirmation_cancel_and_preservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b,mem,report,rows=create_fixture(Path(tmp));moved=b.rename(b.with_name('moved.jsonl'))
            originals={p:p.read_bytes() for p in (a,moved,mem,report)}
            root=tk.Tk();app=gui_la05.LA05App(root);callbacks=[]
            root.report_callback_exception=lambda *args:callbacks.append(args[1])
            def wait(condition):
                deadline=time.monotonic()+8
                while not condition():
                    if time.monotonic()>deadline:self.fail('Native worker timeout')
                    root.update();time.sleep(.01)
            try:
                for lang in ('TR','EN'):
                    app.lang.set(lang);app.rebuild();root.update();errors=[];real=gui_la05.ProtocolWorkbench
                    def factory(*args):
                        wb=real(*args);wb.window.after(60,lambda:exercise(wb));return wb
                    def exercise(wb):
                        try:
                            wb.window.geometry('800x600');wb.load(str(a));root.update();wb.section_buttons['memory'].invoke();root.update()
                            p=wb.pair_report_review
                            def idle():wait(lambda:wb.worker is None);root.update()
                            def state():return (wb.index,wb.segments,tuple(wb.cursors),wb.active_jump,wb.display_profile(),wb.current_view().lo,wb.current_view().hi)
                            with patch('wave_bookmark_gui.filedialog.askopenfilename',side_effect=(str(mem),str(moved))):
                                wb.bookmark_buttons['import_moved'].invoke();idle()
                            memory=list(wb.bookmarks);policies=dict(wb.review_policies)
                            self.assertEqual(len(memory),2)
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(report)):
                                p.open_button.invoke();idle()
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(moved)):p.source_buttons[1].invoke()
                            p.verify_button.invoke();idle()
                            self.assertEqual(str(p.cycle_open_button['state']),'disabled')
                            p.set_cursor(-200,0);p.set_cursor(1500,1);root.update();select(p,(0,1))
                            p.cycle_fit_button.invoke();wb.channel.set(2);wb.draw();root.update()
                            def mini():return (p.preview_bounds,p.cursor_us,p.cursor2_us,p.cycle_index,p.cycle_focus_key,p.cycle_focus_data)
                            before=state();snapshot=mini()
                            with patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=False) as confirm:p.cycle_open_button.invoke()
                            confirm.assert_called_once();self.assertEqual(wb.channel.get(),2);self.assertEqual(state(),before);self.assertEqual(mini(),snapshot);self.assertIsNone(wb.worker)
                            with patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=True):p.cycle_open_button.invoke();idle()
                            self.assertEqual(wb.channel.get(),1);self.assertEqual(wb.cursors,[4,9]);self.assertEqual(str(wb.index.path),str(a));self.assertEqual(mini(),snapshot)
                            self.assertEqual([w.current() for w in wb.pair_channels],[0,0]);self.assertIn('↓6',wb.status['text'])
                            self.assertLessEqual(wb.current_view().lo,4);self.assertGreaterEqual(wb.current_view().hi,9)
                            self.assertEqual(wb.display_profile(),before[4]);self.assertEqual(wb.bookmarks,memory);self.assertEqual(wb.review_policies,policies)
                            p.cycle_buttons[1].invoke();select(p,(1,1));snapshot=mini()
                            with patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=True):p.cycle_open_button.invoke();idle()
                            self.assertEqual(str(wb.index.path),str(moved));self.assertEqual(wb.cursors,[23,27]);self.assertIn('↓24',wb.status['text']);self.assertEqual(mini(),snapshot)
                            visual=os.environ.get('R36_VISUAL_DIR')
                            if visual:
                                from PIL import ImageGrab
                                win=wb.window;win.geometry('1024x720+0+0');win.lift();win.update()
                                view=wb.section_view;top=p.cycle_focus_tools.winfo_rooty()-view.winfo_rooty()+view.canvasy(0)
                                region=view.cget('scrollregion').split();view.yview_moveto(max(0,top-4)/(float(region[3])-float(region[1])));win.update()
                                x,y=win.winfo_rootx(),win.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+win.winfo_width(),y+win.winfo_height())).save(Path(visual)/f'R36-{lang}.png')
                                win.geometry('800x600');win.update()
                            # Legacy R26 route still restores the saved A/B pair, not the selected cycle.
                            with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True):p.navigation_buttons[1].invoke();idle()
                            self.assertEqual(wb.cursors,[20,27]);self.assertEqual(mini(),snapshot)
                            current=state();entered=threading.Event();actual=inspection.prepare_cycle_navigation
                            def blocked(*args):
                                entered.set()
                                if not wb.stop.wait(3):raise RuntimeError('Cancellation fixture timeout')
                                return actual(*args)
                            with patch.object(inspection,'prepare_cycle_navigation',side_effect=blocked),patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=True):
                                p.cycle_open_button.invoke();wait(entered.is_set);self.assertEqual(str(p.cycle_open_button['state']),'disabled');wb.stop.set();idle()
                            self.assertEqual(state(),current);self.assertIsNone(p.result);self.assertEqual(wb.bookmarks,memory);self.assertEqual(wb.review_policies,policies)
                            # Reverify and mutate the other source before transfer; fail closed.
                            p.verify_button.invoke();idle();p.set_cursor(-200,0);p.set_cursor(1500,1);select(p,(1,1));current=state()
                            a.write_bytes(originals[a]+b' ')
                            try:
                                with patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=True):p.cycle_open_button.invoke();idle()
                                self.assertIsNone(p.result);self.assertEqual(state(),current)
                            finally:a.write_bytes(originals[a])
                            self.assertEqual({p:p.read_bytes() for p in originals},originals);self.assertEqual(wb.bookmarks,memory);self.assertFalse(callbacks,callbacks)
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
