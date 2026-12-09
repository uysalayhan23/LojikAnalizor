"""R44 selected interval navigation explanations; actual LA05 UI and disk data."""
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
from test_wave_cycle_spans import fixture
from test_wave_pair_focus_report import select


class NeighborStatusTests(unittest.TestCase):
    def test_selected_channel_count_and_gap_reasons(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b,mem,report,rows=fixture(Path(tmp))
            snap=inspection.inspect_report(str(report));model=snap['preview']
            interval=preview.inspect_cycles(model,-200,1500)
            first=focus.focus(model,interval,(0,1),0);last=focus.focus(model,interval,(0,1),1)
            self.assertEqual(inspection.neighbor_details(interval,first),(1,2,('first','available')))
            self.assertEqual(inspection.neighbor_details(interval,last),(2,2,('available','last')))
            narrow=preview.inspect_cycles(model,-200,1300)
            self.assertEqual(inspection.neighbor_details(narrow,first),(1,1,('first','last')))
            self.assertIsNone(inspection.neighbor_details(narrow,last))
            self.assertIsNone(inspection.neighbor_details(interval,dict(first,channel=8)))
            # Distinct complete cycles in the same list, without a common rising edge.
            gap={'panels':({'channels':({'channel':1,'cycles':{'cycles':((4,6,9,200,300,500),(12,14,17,200,300,500))}},)},)}
            self.assertEqual(inspection.neighbor_details(gap,first),(1,2,('first','gap')))
            self.assertEqual(inspection.neighbor_details(gap,dict(last,ticks=(12,14,17))),(2,2,('gap','last')))
            self.assertIsNone(inspection.neighbor_details(None,first))
            self.assertIsNone(inspection.neighbor_details(interval,None))

    def test_native_explanations_both_languages(self):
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
                            label=wb.cycle_neighbor_info;buttons=wb.cycle_neighbor_buttons
                            def idle():wait(lambda:wb.worker is None);root.update()
                            def note(tr,en):self.assertIn(tr if lang=='TR' else en,label['text'])
                            def states():return tuple(str(buttons[d]['state']) for d in (-1,1))
                            def show():
                                p.set_cursor(-200,0);p.set_cursor(1500,1);root.update();select(p,(0,1))
                                with patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=True):p.cycle_open_button.invoke();idle()
                            def main():return (wb.index,wb.page_no,tuple(wb.cursors),wb.cycle_marker,wb.cycle_previous,wb.current_view().lo,wb.current_view().hi,wb.display_profile())
                            self.assertFalse(label.winfo_manager())
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(report)):p.open_button.invoke();idle()
                            show();self.assertTrue(label.winfo_ismapped());self.assertEqual(states(),('disabled','normal'))
                            note('Seçili aralıkta çevrim 1/2','Cycle in selected interval 1/2');note('← ilk çevrim | → uygun','← first cycle | → available')
                            old=main()
                            # Status only: no fresh scan or navigation while displaying explanations.
                            with patch.object(inspection,'prepare_neighbor_navigation',side_effect=AssertionError('Unexpected navigation')),patch.object(inspection,'inspect_report',side_effect=AssertionError('Unexpected scan')):
                                wb.channel_visibility[0].set(False);wb.change_visibility(0);root.update();note('Kanal gizli','Channel hidden');self.assertEqual(states(),('disabled','disabled'))
                                wb.show_all_channels();root.update();self.assertEqual(main(),old)
                                select(p,(1,1));root.update();note('rapor bağlamı eşleşmiyor','report context differs');self.assertNotIn('1/2',label['text']);self.assertEqual(states(),('disabled','disabled'))
                                select(p,(0,1));root.update();note('1/2','1/2');self.assertEqual(main(),old)
                                # Inject a distinct observed-list boundary, not a new disk measurement.
                                real_interval=p.cycle_interval
                                entry=real_interval['panels'][0]['channels'][0]
                                real_cycles=entry['cycles']['cycles']
                                try:
                                    entry['cycles']['cycles']=(real_cycles[0],(12,14,17,200,300,500))
                                    wb.refresh_cycle_neighbors(wb.cycle_marker,True)
                                    note('kayıt boşluğu / ortak kenar yok','recording gap / no shared edge');self.assertEqual(states(),('disabled','disabled'))
                                finally:entry['cycles']['cycles']=real_cycles;wb.refresh_wave()
                            with patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=True):buttons[1].invoke();idle()
                            note('2/2','2/2');note('← uygun | → son çevrim','← available | → last cycle');self.assertEqual(wb.cursors,[9,17])
                            self.assertGreaterEqual(wb.canvas.winfo_height(),150);self.assertLessEqual(wb.section_view.winfo_height(),200)
                            self.assertLessEqual(label.winfo_rooty()+label.winfo_height(),wb.window.winfo_rooty()+wb.window.winfo_height())
                            for button in buttons.values():
                                self.assertGreater(button.winfo_width(),20);self.assertLessEqual(button.winfo_rootx()+button.winfo_width(),wb.window.winfo_rootx()+wb.window.winfo_width())
                            visual=os.environ.get('R44_VISUAL_DIR')
                            if visual:
                                from PIL import ImageGrab
                                wb.window.lift();root.update();x,y=wb.window.winfo_rootx(),wb.window.winfo_rooty()
                                ImageGrab.grab(bbox=(x,y,x+wb.window.winfo_width(),y+wb.window.winfo_height())).save(Path(visual)/f'R44-{lang}.png')
                            old=main();entered=threading.Event();actual=inspection.prepare_neighbor_navigation
                            def blocked(*args):
                                entered.set()
                                if not wb.stop.wait(3):raise RuntimeError('Cancellation fixture timeout')
                                return actual(*args)
                            with patch.object(inspection,'prepare_neighbor_navigation',side_effect=blocked),patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=True):
                                buttons[-1].invoke();wait(entered.is_set);wait(lambda:states()==('disabled','disabled'));note('İşlem sürüyor','Busy');wb.stop.set();idle()
                            self.assertEqual(main(),old);note('rapor bağlamı eşleşmiyor','report context differs');self.assertNotIn('2/2',label['text'])
                            wb.cursors[0]+=1;wb.draw();root.update();self.assertFalse(label.winfo_manager());self.assertEqual(label['text'],'')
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
