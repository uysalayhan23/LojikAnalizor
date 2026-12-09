"""Actual LA05 root acceptance, with synthetic recordings on disk.
Uses production LA05App/ProtocolWorkbench and real report worker; no stub fallback.
Optional R35_VISUAL_DIR captures the actual root windows with Pillow.
"""
import hashlib
import os
import tempfile
import threading
from pathlib import Path
import tkinter as tk
import time
import unittest
from unittest.mock import patch
from test_wave_pair_focus_report import create_fixture, select
import wave_pair_report_review as inspection
import gui_la05
import wave_pair_cycle_focus as focus


class RootAcceptance(unittest.TestCase):
    def wait(self, root, condition, seconds=8):
        deadline=time.monotonic()+seconds
        while not condition():
            if time.monotonic()>=deadline:self.fail('Timeout waiting for actual native worker')
            root.update();time.sleep(.01)

    def capture_visual(self, wb, panel, lang):
        target=os.environ.get('R35_VISUAL_DIR')
        if not target:return
        from PIL import ImageGrab
        out=Path(target);out.mkdir(parents=True,exist_ok=True)
        win=wb.window;view=wb.section_view
        # Real 1024x720 Workbench; the memory viewport remains bounded.
        win.geometry('1024x720+0+0');win.lift();win.update()
        for widget,name in ((panel.preview_canvas,'wave'),(panel.cycle_tools,'controls')):
            top=widget.winfo_rooty()-view.winfo_rooty()+view.canvasy(0)
            region=view.cget('scrollregion').split(); total=float(region[3])-float(region[1])
            view.yview_moveto(max(0,top-4)/total);win.update()
            x,y=win.winfo_rootx(),win.winfo_rooty()
            ImageGrab.grab(bbox=(x,y,x+win.winfo_width(),y+win.winfo_height())).save(out/f'R35-LA05-{lang}-{name}.png')
        win.geometry('800x600');win.update()

    def test_actual_la05_root_cycle_focus_both_languages(self):
        with tempfile.TemporaryDirectory() as temp:
            a,b,mem,report,rows=create_fixture(Path(temp))
            moved=b.rename(b.with_name('moved.jsonl'))
            original={p:p.read_bytes() for p in (a,moved,mem,report)}
            root=tk.Tk();app=gui_la05.LA05App(root);callbacks=[]
            root.report_callback_exception=lambda *args:callbacks.append(args[1])
            try:
                for lang in ('TR','EN'):
                    app.lang.set(lang);app.rebuild();root.update()
                    failures=[];real=gui_la05.ProtocolWorkbench
                    def factory(*args):
                        wb=real(*args);wb.window.after(60,lambda:exercise(wb));return wb
                    def exercise(wb):
                        try:
                            wb.window.geometry('800x600');wb.load(str(a));root.update()
                            wb.section_buttons['memory'].invoke();root.update()
                            p=wb.pair_report_review
                            def state():return (wb.index,wb.segments,wb.cursors[:],wb.active_jump,wb.display_profile(),wb.current_view().lo,wb.current_view().hi)
                            before=state()
                            with patch('wave_bookmark_gui.filedialog.askopenfilename',side_effect=(str(mem),str(moved))):
                                wb.bookmark_buttons['import_moved'].invoke();self.wait(root,lambda:wb.worker is None)
                            self.assertEqual(len(wb.bookmarks),2)
                            self.assertEqual(wb.bookmarks[1],dict(rows[1],path=str(moved)))
                            bookmarks=list(wb.bookmarks);policies=dict(wb.review_policies)
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(report)):
                                p.open_button.invoke();self.wait(root,lambda:wb.worker is None)
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(moved)):
                                p.source_buttons[1].invoke()
                            p.verify_button.invoke();self.wait(root,lambda:wb.worker is None);root.update()
                            self.assertIsNotNone(p.result)
                            self.assertEqual(p.result['sha256'],hashlib.sha256(original[report]).hexdigest())
                            p.set_cursor(-200,0);p.set_cursor(1500,1);root.update()
                            select(p,(0,1));self.assertEqual(p.cycle_focus_data['ticks'],(4,6,9))
                            self.assertEqual(len(p.preview_canvas.find_withtag('cycle_boundary')),3)
                            bounds=p.preview_bounds;p.cycle_fit_button.invoke();root.update()
                            self.assertEqual(p.preview_bounds,focus.fit_bounds(p.result['preview'],p.cycle_focus_data))
                            self.assertEqual((p.cursor_us,p.cursor2_us),(-200,1500))
                            self.capture_visual(wb,p,lang)
                            p.preview_buttons['fit'].invoke();root.update();self.assertEqual(p.preview_bounds,bounds)
                            p.cycle_buttons[1].invoke();root.update();self.assertEqual(p.cycle_focus_data['ticks'],(9,14,17))
                            select(p,(1,1));self.assertEqual(p.cycle_focus_data['ticks'],(23,24,27))
                            self.assertEqual(state(),before)
                            snap=(p.preview_bounds,p.cursor_us,p.cursor2_us,p.cycle_index,p.cycle_focus_key)
                            with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True):
                                p.navigation_buttons[1].invoke();self.wait(root,lambda:wb.worker is None)
                            self.assertEqual(str(wb.index.path),str(moved));self.assertEqual((p.preview_bounds,p.cursor_us,p.cursor2_us,p.cycle_index,p.cycle_focus_key),snap)
                            self.assertGreaterEqual(wb.canvas.winfo_height(),150);self.assertLessEqual(wb.section_view.winfo_height(),200)
                            self.assertEqual(wb.bookmarks,bookmarks);self.assertEqual(wb.review_policies,policies)
                            self.assertEqual({x:x.read_bytes() for x in original},original)
                            # Synchronize inside the real report worker and cancel before publication.
                            entered=threading.Event(); real_inspect=inspection.inspect_report
                            def controlled(*args,**kwargs):
                                entered.set()
                                if not wb.stop.wait(3): raise RuntimeError('Cancellation fixture timeout')
                                return real_inspect(*args,**kwargs)
                            current=state()
                            with patch.object(inspection,'inspect_report',side_effect=controlled):
                                p.verify_button.invoke();self.wait(root,entered.is_set)
                                self.assertEqual(str(p.cycle_fit_button['state']),'disabled')
                                wb.stop.set();self.wait(root,lambda:wb.worker is None)
                            self.assertIsNone(p.result);self.assertIsNone(p.cycle_focus_key)
                            self.assertFalse(p.preview_canvas.find_withtag('cycle_focus'))
                            self.assertIn('İptal' if lang=='TR' else 'Cancelled',wb.status['text'])
                            self.assertEqual(state(),current);self.assertEqual(wb.bookmarks,bookmarks)
                            self.assertEqual({x:x.read_bytes() for x in original},original);self.assertFalse(callbacks,callbacks)
                        except BaseException as exc:failures.append(exc)
                        finally:wb.close()
                    with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):root.nametowidget(root.cget('menu')).invoke(1)
                    if failures:raise failures[0]
                    self.assertIsNone(root.grab_current());self.assertFalse(callbacks,callbacks)
            finally:
                app.close()
                def closed():
                    try:return not root.winfo_exists()
                    except tk.TclError:return True
                self.wait(root,closed)
