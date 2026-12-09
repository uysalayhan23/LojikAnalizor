"""R47 adaptive bounded neighbor consent with full identity in the existing consent dialog."""
import os
from pathlib import Path
import tempfile
import time
import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import gui_la05
import wave_pair_report_review as inspection
import wave_pair_cycle_focus as focus
import wave_pair_preview as preview
from wave_pair_report_review_gui import PairReportReviewPanel, nominal_cycle_delta
from test_wave_cycle_spans import fixture
from test_wave_pair_focus_report import select


from test_wave_pair_focus_report import write_events
from session_index import SessionIndex
import wave_bookmarks as memory
import wave_service as service
import wave_pair_compare as comparison
import wave_pair_report as reporting


def large_fixture(directory):
    a,b=directory/'ref.jsonl',directory/'candidate.jsonl'
    write_events(a,[(1,0),(400000,1),(600000,0),(900000,1),(1400000,0),(1700000,1)])
    write_events(b,[(1,0),(400000,1),(600000,0),(900000,1),(1400000,0),(1700000,1)])
    ia,ib=SessionIndex(str(a)),SessionIndex(str(b))
    rows=(service.annotate(memory.capture(ia,0,ia.page(0),400000,1700000,0,0,1,1),'ref','large synthetic LA04'),
          service.annotate(memory.capture(ib,0,ib.page(0),400000,1700000,0,0,1,1),'candidate','large synthetic LA04'))
    mem=directory/'memory.json';service.export(rows,mem)
    report=directory/'report.json';reporting.report(comparison.compare(*rows),report)
    return a,b,mem,report,rows


class NeighborLayoutTests(unittest.TestCase):
    def test_native_long_path_large_values_both_languages(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp).joinpath(*(['recording_'+('long_directory_'*9)]*5));d.mkdir(parents=True)
            a,b,mem,report,rows=large_fixture(d);original={p:p.read_bytes() for p in (a,b,mem,report)}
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
                                p.set_cursor(-200,0);p.set_cursor(130000100,1);root.update();select(p,(0,1))
                                with patch.object(p,'confirm_main_neighbor',return_value=True):p.cycle_open_button.invoke();idle() # R48 first-transfer consent has its own native test
                            def main():return (wb.index,wb.segments,wb.page_no,tuple(wb.cursors),wb.cycle_marker,wb.cycle_previous,wb.current_view().lo,wb.current_view().hi,wb.display_profile())
                            def mini():return (p.result,p.preview_bounds,p.cursor_us,p.cursor2_us,p.cycle_focus_key,p.cycle_index)
                            def dialog(step,answer,mutate=None,visual=False):
                                # The adaptive dialog replaces the old consent; no second modal.
                                name=str(wb.window)+'.cycle_neighbor_consent';observed=[];problems=[];deadline=time.monotonic()+5
                                def interact():
                                    if not int(root.tk.call('winfo','exists',name)) or not int(root.tk.call('winfo','ismapped',name)):
                                        if time.monotonic()<deadline:root.after(20,interact);return
                                        problems.append(AssertionError('Dialog not mapped'));wb.window.destroy();return
                                    child=wb.window.nametowidget(name)
                                    try:
                                        actions,body=[w for w in child.winfo_children() if isinstance(w,tk.ttk.Frame)]
                                        content=body.nametowidget('details');yes=actions.nametowidget('yes');no=actions.nametowidget('no')
                                        text=content.get('1.0','end-1c');observed.append(text)
                                        current='Mevcut' if lang=='TR' else 'Current';target='Hedef' if lang=='TR' else 'Target'
                                        one='400000→600000→900000 tick\nHIGH 20000000 / LOW 30000000 / T 50000000 µs\nHIGH/T 40.00%'
                                        two='900000→1400000→1700000 tick\nHIGH 50000000 / LOW 30000000 / T 80000000 µs\nHIGH/T 62.50%'
                                        self.assertIn(f'{current} {1 if step==1 else 2}/2: '+(one if step==1 else two),text)
                                        self.assertIn(f'{target} {2 if step==1 else 1}/2: '+(two if step==1 else one),text)
                                        self.assertIn(str(a),text);self.assertIn(rows[0]['sha256'],text);self.assertIn('P1 | CH1',text)
                                        self.assertLess(text.index(current+' '),text.index(str(a)))
                                        self.assertLess(text.index('HIGH/T '+('+22.50' if step==1 else '-22.50')),text.index(str(a)))
                                        self.assertIsNotNone(content.bbox(content.search('SHA256','1.0')))
                                        sign='+' if step==1 else '-';unit='yüzde puan' if lang=='TR' else 'percentage points'
                                        self.assertIn(f'HIGH {sign}30000000 / LOW 0 / T {sign}30000000 µs\nHIGH/T {sign}22.50 {unit}',text)
                                        self.assertEqual(content['state'],'disabled');self.assertIsNone(wb.worker);self.assertIs(child.grab_current(),child)
                                        self.assertFalse(int(root.tk.call('winfo','exists',str(wb.window)+'.__tk__messagebox')))
                                        self.assertLessEqual(child.winfo_width(),800);self.assertLessEqual(child.winfo_height(),600)
                                        self.assertGreaterEqual(child.winfo_rootx(),0);self.assertGreaterEqual(child.winfo_rooty(),0)
                                        self.assertLessEqual(child.winfo_rootx()+child.winfo_width(),root.winfo_screenwidth());self.assertLessEqual(child.winfo_rooty()+child.winfo_height(),root.winfo_screenheight())
                                        for button in (yes,no):
                                            self.assertTrue(button.winfo_ismapped());self.assertLessEqual(button.winfo_rooty()+button.winfo_height(),child.winfo_rooty()+child.winfo_height())
                                        content.yview_moveto(1);root.update_idletasks();self.assertGreater(content.yview()[0],0);self.assertEqual(content.yview()[1],1)
                                        self.assertIsNotNone(content.bbox('end-2c'))
                                        self.assertEqual(content.get('1.0','end-1c'),text)
                                        if visual and os.environ.get('R47_VISUAL_DIR'):
                                            from PIL import ImageGrab
                                            x,y=child.winfo_rootx(),child.winfo_rooty();w,h=child.winfo_width(),child.winfo_height()
                                            ImageGrab.grab(bbox=(x,y,x+w,y+h)).save(Path(os.environ['R47_VISUAL_DIR'])/f'R47-{lang}-bottom.png')
                                            content.yview_moveto(0);root.update();ImageGrab.grab(bbox=(x,y,x+w,y+h)).save(Path(os.environ['R47_VISUAL_DIR'])/f'R47-{lang}.png')
                                        if mutate:mutate()
                                    except BaseException as exc:problems.append(exc)
                                    finally:
                                        if problems or answer=='no':no.invoke()
                                        elif answer=='close':root.tk.call(child.protocol('WM_DELETE_WINDOW'))
                                        else:yes.invoke()
                                root.after(80,interact);buttons[step].invoke()
                                if problems:raise problems[0]
                                self.assertEqual(len(observed),1);idle();self.assertIs(wb.window.grab_current(),wb.window)
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(report)):p.open_button.invoke();idle()
                            show();wb.cycle_fit_buttons['high'].invoke();root.update();old=main();old_mini=mini()
                            self.assertIsNotNone(wb.cycle_previous)
                            with patch.object(inspection,'prepare_neighbor_navigation',side_effect=AssertionError('Decline started worker')):
                                dialog(1,'no',visual=True);dialog(1,'close')
                            self.assertEqual(main(),old);self.assertEqual(mini(),old_mini)
                            dialog(1,'yes');self.assertEqual(wb.cursors,[900000,1700000]);self.assertIsNone(wb.cycle_previous)
                            dialog(-1,'yes');self.assertEqual(wb.cursors,[400000,900000]);self.assertEqual(p.cycle_index,0)
                            self.assertEqual((wb.window.winfo_width(),wb.window.winfo_height()),(800,600))
                            old=main()
                            try:
                                dialog(1,'yes',mutate=lambda:b.write_bytes(original[b]+b' '))
                                self.assertEqual(main(),old);self.assertIsNone(p.result)
                            finally:b.write_bytes(original[b])
                            self.assertEqual({p:p.read_bytes() for p in original},original);self.assertFalse(callbacks,callbacks)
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
