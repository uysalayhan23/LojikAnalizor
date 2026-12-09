"""R37 actual LA05 main-wave marker lifecycle, synthetic disk inputs."""
import os
from pathlib import Path
import tempfile
import time
import tkinter as tk
import unittest
from unittest.mock import patch
import gui_la05
from diagnostic_jump import Jump
from test_wave_pair_focus_report import create_fixture, select


class MarkerTests(unittest.TestCase):
    def test_native_marker_lifecycle_both_languages(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b,mem,report,rows=create_fixture(Path(tmp))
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
                            wb.window.geometry('1024x720+0+0');wb.load(str(a));root.update()
                            wb.section_buttons['memory'].invoke();root.update();p=wb.pair_report_review
                            def idle():wait(lambda:wb.worker is None);root.update()
                            def show(role=0):
                                select(p,(role,1))
                                with patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=True):p.cycle_open_button.invoke();idle()
                                self.assertIsNotNone(wb.cycle_marker)
                            def diamond():return wb.canvas.find_withtag('cycle_middle_diamond')
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(report)):p.open_button.invoke();idle()
                            p.set_cursor(-200,0);p.set_cursor(1500,1);root.update();select(p,(0,1))
                            self.assertFalse(diamond());self.assertIsNone(getattr(wb,'cycle_marker',None))
                            j=Jump(str(a),rows[0]['sha256'],0,5,255,1,1,1,'first')
                            wb.active_jump=j;show();m=wb.cycle_marker
                            self.assertEqual((m['path'],m['sha256'],m['page'],m['channel'],m['ticks']),(str(a),rows[0]['sha256'],0,0,(4,6,9)))
                            self.assertEqual(wb.cursors,[4,9]);self.assertIs(wb.active_jump,j)
                            self.assertEqual(len(diamond()),1);self.assertTrue(wb.canvas.find_withtag('diagnostic_jump'))
                            def position():
                                coords=wb.canvas.coords(diamond()[0]);left,width=wb.plot_geometry();v=wb.current_view()
                                self.assertAlmostEqual(coords[0],left+width*(6-v.lo)/v.span)
                            position();wb.wave_fit();root.update();position();self.assertIs(wb.cycle_marker,m)
                            wb.wave_zoom(True);root.update();self.assertIs(wb.cycle_marker,m)
                            wb.wave_action(lambda v:v.position(v.end-2,2));wb.wave_pan(1);root.update();self.assertIs(wb.cycle_marker,m);self.assertFalse(diamond())
                            self.assertIn('dışarıda' if lang=='TR' else 'offscreen',wb.wave_label['text'])
                            wb.wave_fit();root.update();position()
                            wb.channel_visibility[0].set(False);wb.change_visibility(0);root.update()
                            self.assertFalse(diamond());self.assertIs(wb.cycle_marker,m)
                            self.assertIn('gizli' if lang=='TR' else 'hidden',wb.wave_label['text'])
                            wb.show_all_channels();root.update();position()
                            # A declined transfer must preserve the old marker as well as the main wave.
                            with patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=False):p.cycle_open_button.invoke()
                            self.assertIs(wb.cycle_marker,m)
                            visual=os.environ.get('R37_VISUAL_DIR')
                            if visual:
                                from PIL import ImageGrab
                                wb.section_buttons['memory'].invoke();wb.window.lift();root.update()
                                x,y=wb.window.winfo_rootx(),wb.window.winfo_rooty()
                                ImageGrab.grab(bbox=(x,y,x+wb.window.winfo_width(),y+wb.window.winfo_height())).save(Path(visual)/f'R37-{lang}.png')
                            wb.cursors[0]=6;wb.draw();self.assertIsNone(wb.cycle_marker);self.assertFalse(diamond())
                            wb.cursors[0]=4;wb.draw();self.assertFalse(diamond())
                            show();wb.channel.set(2);wb.draw();self.assertIsNone(wb.cycle_marker)
                            show();wb.move(1);self.assertIsNone(wb.cycle_marker);self.assertFalse(diamond())
                            show();wb.load(str(b));self.assertIsNone(wb.cycle_marker);self.assertFalse(diamond())
                            show()
                            with patch.object(p,'confirm_main_neighbor',return_value=True):p.navigation_buttons[0].invoke();idle()
                            self.assertIsNone(wb.cycle_marker);self.assertFalse(diamond())
                            show();a.write_bytes(original[a]+b' ')
                            try:
                                wb.refresh_wave();self.assertIsNone(wb.cycle_marker);self.assertFalse(diamond())
                            finally:a.write_bytes(original[a])
                            self.assertEqual({p:p.read_bytes() for p in original},original)
                            self.assertEqual(wb.bookmarks,[]);self.assertEqual(wb.review_policies,{})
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
