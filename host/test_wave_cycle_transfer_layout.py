"""R48 shared compact first-transfer consent with real disk recordings."""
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
from wave_pair_report_review_gui import PairReportReviewPanel
from test_wave_cycle_spans import fixture
from test_wave_pair_focus_report import select


from test_wave_cycle_neighbor_layout import large_fixture


class TransferLayoutTests(unittest.TestCase):
    def test_native_first_transfer_long_path_both_languages(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp).joinpath(*(['recording_'+('long_directory_'*9)]*10));d.mkdir(parents=True)
            a,b,mem,report,rows=large_fixture(d);moved=b.rename(Path(tmp)/'moved.jsonl');original={p:p.read_bytes() for p in (a,moved,mem,report)}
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
                            def idle():wait(lambda:wb.worker is None);root.update()
                            def main():return (wb.index,wb.segments,wb.page_no,tuple(wb.cursors),getattr(wb,'cycle_marker',None),wb.cycle_previous,wb.current_view().lo,wb.current_view().hi,wb.display_profile())
                            def mini():return (p.result,p.preview_bounds,p.cursor_us,p.cursor2_us,p.cycle_focus_key,p.cycle_index)
                            def dialog(role,answer,mutate=None,visual=False):
                                # The adaptive dialog replaces the old consent; no second modal.
                                name=str(wb.window)+'.cycle_transfer_consent';observed=[];problems=[];deadline=time.monotonic()+5
                                def interact():
                                    if not int(root.tk.call('winfo','exists',name)) or not int(root.tk.call('winfo','ismapped',name)):
                                        if time.monotonic()<deadline:root.after(20,interact);return
                                        problems.append(AssertionError('Dialog not mapped'));wb.window.destroy();return
                                    child=wb.window.nametowidget(name)
                                    try:
                                        actions,body=[w for w in child.winfo_children() if isinstance(w,tk.ttk.Frame)]
                                        content=body.nametowidget('details');yes=actions.nametowidget('yes');no=actions.nametowidget('no')
                                        text=content.get('1.0','end-1c');observed.append(text)
                                        tr=lang=='TR';label='Seçili çevrim (nominal)' if tr else 'Selected cycle (nominal)'
                                        self.assertIn(label+': 400000→600000→900000 tick\nHIGH 20000000 / LOW 30000000 / T 50000000 µs\nHIGH/T 40.00%',text)
                                        self.assertIn(('Referans' if tr else 'Reference')+' | P1 | CH1' if role==0 else ('Aday' if tr else 'Candidate')+' | P1 | CH1',text)
                                        self.assertIn(str(a if role==0 else moved),text);self.assertIn(rows[role]['sha256'],text)
                                        if role==1:self.assertIn(str(b),text);self.assertIn('Özgün kaynak yolu:' if tr else 'Original source path:',text)
                                        self.assertLess(text.index(label),text.index(str(a if role==0 else moved)))
                                        self.assertIsNotNone(content.bbox(content.search('SHA256','1.0')))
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
                                        if visual and os.environ.get('R48_VISUAL_DIR'):
                                            from PIL import ImageGrab
                                            x,y=child.winfo_rootx(),child.winfo_rooty();w,h=child.winfo_width(),child.winfo_height()
                                            ImageGrab.grab(bbox=(x,y,x+w,y+h)).save(Path(os.environ['R48_VISUAL_DIR'])/f'R48-{lang}-bottom.png')
                                            content.yview_moveto(0);root.update();ImageGrab.grab(bbox=(x,y,x+w,y+h)).save(Path(os.environ['R48_VISUAL_DIR'])/f'R48-{lang}.png')
                                        if mutate:mutate()
                                    except BaseException as exc:problems.append(exc)
                                    finally:
                                        if problems or answer=='no':no.invoke()
                                        elif answer=='close':root.tk.call(child.protocol('WM_DELETE_WINDOW'))
                                        else:yes.invoke()
                                root.after(80,interact);p.cycle_open_button.invoke()
                                if problems:raise problems[0]
                                self.assertEqual(len(observed),1);idle();self.assertIs(wb.window.grab_current(),wb.window)
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(report)):p.open_button.invoke();idle()
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(moved)):p.source_buttons[1].invoke()
                            p.verify_button.invoke();idle()
                            p.set_cursor(-200,0);p.set_cursor(130000100,1);root.update();select(p,(0,1))
                            wb.channel.set(2);wb.draw();root.update();old=main();old_mini=mini()
                            with patch.object(inspection,'prepare_cycle_navigation',side_effect=AssertionError('Decline started worker')):
                                dialog(0,'no',visual=True);dialog(0,'close')
                            self.assertEqual(main(),old);self.assertEqual(mini(),old_mini)
                            dialog(0,'yes');self.assertEqual(wb.cursors,[400000,900000]);self.assertEqual(wb.channel.get(),1)
                            self.assertEqual(mini(),old_mini)
                            wb.cycle_fit_buttons['high'].invoke();root.update();old=main();self.assertIsNotNone(wb.cycle_previous)
                            select(p,(1,1));root.update();old_mini=mini()
                            with patch.object(inspection,'prepare_cycle_navigation',side_effect=AssertionError('Decline started worker')):dialog(1,'no')
                            self.assertEqual(main(),old);self.assertEqual(mini(),old_mini)
                            dialog(1,'yes');self.assertEqual(str(wb.index.path),str(moved));self.assertEqual(wb.cursors,[400000,900000]);self.assertIsNone(wb.cycle_previous)
                            self.assertEqual(mini(),old_mini)
                            self.assertEqual((wb.window.winfo_width(),wb.window.winfo_height()),(800,600))
                            old=main()
                            try:
                                dialog(1,'yes',mutate=lambda:a.write_bytes(original[a]+b' '))
                                self.assertEqual(main(),old);self.assertIsNone(p.result)
                            finally:a.write_bytes(original[a])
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

    def test_short_system_dialog_and_cached_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b,mem,report,rows=fixture(Path(tmp))
            snapshot=inspection.inspect_report(str(report))
            interval=preview.inspect_cycles(snapshot['preview'],-200,1500)
            selected=focus.focus(snapshot['preview'],interval,(0,1),0)
            root=tk.Tk();root.geometry('800x600+0+0');root.update()
            try:
                for lang in ('TR','EN'):
                    panel=SimpleNamespace(owner=SimpleNamespace(window=root,t=lambda tr,en:tr if lang=='TR' else en),cycle_interval=interval)
                    describe=lambda item:PairReportReviewPanel.cycle_transfer_confirmation_text(panel,snapshot,(0,1),item)
                    with patch.object(inspection,'inspect_report',side_effect=AssertionError('Unexpected scan')):
                        message=describe(selected)
                        self.assertIsNone(describe(dict(selected,high_us=999)))
                    row=snapshot['comparison']['rows'][0]
                    self.assertLessEqual(len(row['path']),80)
                    for answer in ('no','yes'):
                        name=str(root)+'.__tk__messagebox' if str(root)!='.' else '.__tk__messagebox'
                        observed=[];problems=[];deadline=time.monotonic()+5
                        def interact():
                            if not int(root.tk.call('winfo','exists',name)) or not int(root.tk.call('winfo','ismapped',name)):
                                if time.monotonic()<deadline:root.after(20,interact);return
                                problems.append(AssertionError('Short dialog not mapped'));root.tk.call('set','tk::Priv(button)','no');return
                            try:
                                text=root.tk.call(name+'.msg','cget','-text');observed.append(text)
                                self.assertIn('4→6→9 tick\nHIGH 200 / LOW 300 / T 500 µs\nHIGH/T 40.00%',text)
                                self.assertIn(str(a),text);self.assertIn(row['sha256'],text);self.assertIn('P1 | CH1',text)
                                self.assertLessEqual(int(root.tk.call('winfo','width',name)),800)
                                self.assertLessEqual(int(root.tk.call('winfo','height',name)),600)
                            except BaseException as exc:problems.append(exc)
                            finally:root.tk.call(name+'.'+('no' if problems else answer),'invoke')
                        root.after(80,interact)
                        result=PairReportReviewPanel.confirm_main_neighbor(panel,message,row,selected,initial=True,original_path=row['path'])
                        if problems:raise problems[0]
                        self.assertEqual(len(observed),1);self.assertEqual(result,answer=='yes')
            finally:root.destroy()
