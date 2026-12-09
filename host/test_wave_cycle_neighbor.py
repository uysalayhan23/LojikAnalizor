"""R43 real report-bound neighboring cycle transfer, synthetic disk recordings."""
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
import wave_pair_cycle_focus as focus
import wave_pair_preview as preview
from pulse_search import ScanCancelled
from test_wave_cycle_spans import fixture
from test_wave_pair_focus_report import select, write_events
from session_index import SessionIndex
import wave_bookmarks as memory
import wave_service as service
import wave_pair_compare as comparison
import wave_pair_report as reporting


class NeighborTests(unittest.TestCase):
    def test_core_boundary_and_full_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b,mem,report,rows=fixture(Path(tmp))
            snap=inspection.inspect_report(str(report));cursors=(-200,1500)
            interval=preview.inspect_cycles(snap['preview'],*cursors)
            old=focus.focus(snap['preview'],interval,(0,1),0)
            new=focus.focus(snap['preview'],interval,(0,1),1)
            self.assertEqual(inspection.neighbor_ordinal(interval,old,1),1)
            self.assertIsNone(inspection.neighbor_ordinal(interval,old,-1))
            self.assertIsNone(inspection.neighbor_ordinal(interval,new,1))
            self.assertEqual(inspection.neighbor_ordinal(interval,new,-1),0)
            result=inspection.prepare_neighbor_navigation(snap,(0,1),cursors,old,1,new)
            self.assertEqual(result[4]['ticks'],(9,14,17))
            with self.assertRaises(ValueError):inspection.prepare_neighbor_navigation(snap,(0,1),cursors,old,-1,new)
            with self.assertRaises(ScanCancelled):inspection.prepare_neighbor_navigation(snap,(0,1),cursors,old,1,new,lambda:True)
            raw=b.read_bytes();b.write_bytes(raw+b' ')
            with self.assertRaises(ValueError):inspection.prepare_neighbor_navigation(snap,(0,1),cursors,old,1,new)
            b.write_bytes(raw)
            # Two individually complete cycles separated by a recorded gap must not jump.
            gap={'panels':({'channels':({'channel':1,'cycles':{'cycles':((4,6,9,200,300,500),(12,14,17,200,300,500))}},)},)}
            self.assertIsNone(inspection.neighbor_ordinal(gap,old,1))

    def test_actual_lost_terminal_and_selection_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b,mem,report,rows=fixture(Path(tmp))
            write_events(a,[(1,0),(4,1),(5,3),(6,2),(9,3),(14,2),(17,3),(18,1)],lost=True)
            index=SessionIndex(str(a));self.assertIsNone(index.error)
            row=service.annotate(memory.capture(index,0,index.page(0),4,17,0,0,1,1),'ref','LOST fixture')
            report=Path(tmp)/'lost-report.json'
            reporting.report(comparison.compare(row,rows[1]),report)
            snap=inspection.inspect_report(str(report));model=snap['preview']
            self.assertTrue(model['panels'][0]['lost'])
            cursors=(-200,1500);interval=preview.inspect_cycles(model,*cursors)
            first=focus.focus(model,interval,(0,1),0);last=focus.focus(model,interval,(0,1),1)
            self.assertEqual(last['ticks'],(9,14,17));self.assertIsNone(inspection.neighbor_ordinal(interval,last,1))
            self.assertEqual(inspection.prepare_neighbor_navigation(snap,(0,1),cursors,first,1,last)[4],last)
            narrow=preview.inspect_cycles(model,-200,1300)
            self.assertIsNone(inspection.neighbor_ordinal(narrow,first,1))

    def test_native_adjacent_transfer_both_languages(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b,mem,report,rows=fixture(Path(tmp));original={p:p.read_bytes() for p in (a,b,mem,report)}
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
                            wb.window.geometry('800x600+0+0');wb.load(str(a));root.update();wb.section_buttons['memory'].invoke();root.update();p=wb.pair_report_review
                            buttons=wb.cycle_neighbor_buttons
                            def idle():wait(lambda:wb.worker is None);root.update()
                            def show():
                                p.set_cursor(-200,0);p.set_cursor(1500,1);root.update();select(p,(0,1))
                                with patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=True):p.cycle_open_button.invoke();idle()
                                self.assertEqual(wb.cycle_marker['ticks'],(4,6,9))
                            def states():return tuple(str(buttons[x]['state']) for x in (-1,1))
                            def main():return (wb.index,wb.segments,wb.page_no,tuple(wb.cursors),wb.cycle_marker,wb.cycle_previous,wb.current_view().lo,wb.current_view().hi,wb.display_profile())
                            def mini():return (p.result,p.preview_bounds,p.cursor_us,p.cursor2_us,p.cycle_focus_key)
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(report)):p.open_button.invoke();idle()
                            show();self.assertEqual(states(),('disabled','normal'));before=mini()
                            wb.cycle_fit_buttons['high'].invoke();root.update();self.assertIsNotNone(wb.cycle_previous)
                            old=main()
                            with patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=False) as consent:buttons[1].invoke()
                            consent.assert_called_once();self.assertEqual(main(),old);self.assertEqual(mini(),before)
                            wb.channel_visibility[0].set(False);wb.change_visibility(0);root.update();self.assertEqual(states(),('disabled','disabled'))
                            with patch('wave_pair_report_review_gui.messagebox.askyesno') as consent:p.open_main_neighbor(1);consent.assert_not_called()
                            wb.show_all_channels();root.update();self.assertEqual(states(),('disabled','normal'))
                            with patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=True) as consent:buttons[1].invoke();idle()
                            consent.assert_called_once();self.assertIn('9→14→17',consent.call_args.args[1]);self.assertEqual(wb.cursors,[9,17]);self.assertEqual(wb.cycle_marker['ticks'],(9,14,17));self.assertIsNone(wb.cycle_previous)
                            self.assertEqual(p.cycle_index,1);self.assertEqual(mini(),before);self.assertEqual(states(),('normal','disabled'))
                            self.assertEqual(wb.channel.get(),1);self.assertEqual(wb.display_profile(),old[-1]);self.assertIn('T 800 µs',wb.cycle_info['text'])
                            self.assertGreaterEqual(wb.canvas.winfo_height(),150)
                            for button in buttons.values():
                                self.assertGreater(button.winfo_width(),20);self.assertLessEqual(button.winfo_rootx()+button.winfo_width(),wb.window.winfo_rootx()+wb.window.winfo_width())
                            visual=os.environ.get('R43_VISUAL_DIR')
                            if visual:
                                from PIL import ImageGrab
                                wb.window.geometry('1024x720+0+0');wb.window.lift();root.update();x,y=wb.window.winfo_rootx(),wb.window.winfo_rooty()
                                ImageGrab.grab(bbox=(x,y,x+wb.window.winfo_width(),y+wb.window.winfo_height())).save(Path(visual)/f'R43-{lang}.png')
                            with patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=True):buttons[-1].invoke();idle()
                            self.assertEqual(wb.cursors,[4,9]);self.assertEqual(p.cycle_index,0);self.assertEqual(mini(),before)
                            # Report selection change prevents navigation until the original selection returns.
                            select(p,(1,1));root.update();self.assertEqual(states(),('disabled','disabled'));select(p,(0,1));root.update();wait(lambda:states()==('disabled','normal'))
                            wb.cycle_fit_buttons['high'].invoke();root.update();old=main();entered=threading.Event();actual=inspection.prepare_neighbor_navigation
                            def blocked(*args):
                                entered.set()
                                if not wb.stop.wait(3):raise RuntimeError('Cancellation fixture timeout')
                                return actual(*args)
                            with patch.object(inspection,'prepare_neighbor_navigation',side_effect=blocked),patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=True):
                                buttons[1].invoke();wait(entered.is_set);wait(lambda:states()==('disabled','disabled'));wb.stop.set();idle()
                            self.assertEqual(main(),old);self.assertIsNone(p.result);self.assertEqual(states(),('disabled','disabled'))
                            p.verify_button.invoke();idle();show();old=main();b.write_bytes(original[b]+b' ')
                            try:
                                with patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=True):buttons[1].invoke();idle()
                                self.assertEqual(main(),old);self.assertIsNone(p.result)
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
