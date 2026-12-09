"""R39 actual LA05 nominal cycle summary with synthetic disk recordings."""
import os
from pathlib import Path
import tempfile
import time
import tkinter as tk
import unittest
from unittest.mock import patch
import gui_la05
from test_wave_cycle_spans import fixture
from test_wave_pair_focus_report import select


class CycleSummaryTests(unittest.TestCase):
    def test_native_full_visible_and_identity_both_languages(self):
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
                            label=wb.cycle_info
                            def idle():wait(lambda:wb.worker is None);root.update()
                            def show(role):
                                select(p,(role,1))
                                with patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=True):p.cycle_open_button.invoke();idle()
                                self.assertTrue(label.winfo_ismapped())
                            def check(role,high,low,vh,vl,note=''):
                                source=(a,b)[role];digest=rows[role]['sha256'][:12]
                                role_name=(('Referans','Aday') if lang=='TR' else ('Reference','Candidate'))[role]
                                text=label['text'];first,second=text.split('\n')
                                self.assertIn(f'{role_name} · {source.name} · P1 · CH1 · SHA256[:12] {digest}',first)
                                self.assertIn(f'HIGH {high} / LOW {low} / T {high+low} µs · HIGH/T {100*high/(high+low):.2f}%',second)
                                visible=('Görünür: ' if lang=='TR' else 'Visible: ')+f'HIGH {vh} / LOW {vl} µs'+note
                                self.assertTrue(second.endswith(visible),second)
                                self.assertNotEqual(label,wb.info);self.assertNotEqual(label,wb.pair_info)
                            def position(lo,span):wb.wave_action(lambda v:v.position(lo,span));root.update()
                            self.assertFalse(label.winfo_manager())
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(report)):p.open_button.invoke();idle()
                            p.set_cursor(-200,0);p.set_cursor(1500,1);root.update();select(p,(0,1));self.assertFalse(label.winfo_manager())
                            show(0);check(0,200,300,200,300)
                            before=(wb.info['text'],wb.pair_info['text'],tuple(wb.cursors),wb.cycle_marker)
                            clipped=' (kırpılmış)' if lang=='TR' else ' (clipped)'
                            position(5,3);check(0,200,300,100,200,clipped)
                            self.assertEqual((wb.info['text'],wb.pair_info['text'],tuple(wb.cursors),wb.cycle_marker),before)
                            position(5,1);check(0,200,300,100,0,clipped)
                            position(7,1);check(0,200,300,0,100,clipped)
                            position(18,2);check(0,200,300,0,0,' (ekran dışında)' if lang=='TR' else ' (offscreen)')
                            self.assertFalse(wb.canvas.find_withtag('cycle_span'))
                            wb.wave_fit();root.update();check(0,200,300,200,300)
                            wb.channel_visibility[0].set(False);wb.change_visibility(0);root.update()
                            check(0,200,300,0,0,' (kanal gizli)' if lang=='TR' else ' (channel hidden)')
                            wb.show_all_channels();root.update();check(0,200,300,200,300)
                            self.assertGreaterEqual(wb.canvas.winfo_height(),150)
                            self.assertLessEqual(wb.section_view.winfo_height(),200)
                            self.assertLessEqual(label.winfo_rooty()+label.winfo_height(),wb.window.winfo_rooty()+wb.window.winfo_height())
                            with patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=False):p.cycle_open_button.invoke()
                            check(0,200,300,200,300)
                            visual=os.environ.get('R39_VISUAL_DIR')
                            if visual:
                                from PIL import ImageGrab
                                wb.window.geometry('1024x720+0+0');wb.section_buttons['memory'].invoke();root.update();position(5,3)
                                wb.window.lift();root.update();x,y=wb.window.winfo_rootx(),wb.window.winfo_rooty()
                                ImageGrab.grab(bbox=(x,y,x+wb.window.winfo_width(),y+wb.window.winfo_height())).save(Path(visual)/f'R39-{lang}.png')
                            wb.cursors[0]=5;wb.draw();root.update();self.assertFalse(label.winfo_manager());self.assertEqual(label['text'],'')
                            p.cycle_buttons[1].invoke();show(1);check(1,100,300,100,300)
                            wb.move(1);root.update();self.assertEqual(wb.page_no,1);self.assertFalse(label.winfo_manager())
                            wb.move(-1);root.update();self.assertFalse(label.winfo_manager())
                            show(1);b.write_bytes(original[b]+b' ')
                            try:wb.refresh_wave();root.update();self.assertFalse(label.winfo_manager());self.assertEqual(label['text'],'')
                            finally:b.write_bytes(original[b])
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
