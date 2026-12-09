"""R46 signed nominal differences of cached observed cycles in the existing consent dialog."""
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


class NeighborDeltaTests(unittest.TestCase):
    def test_exact_rounding_and_signed_zero(self):
        def cycle(h,l):return dict(high_us=h,low_us=l,total_us=h+l)
        self.assertEqual(nominal_cycle_delta(cycle(200,300),cycle(500,300)),('HIGH +300 / LOW 0 / T +300 µs','+22.50'))
        self.assertEqual(nominal_cycle_delta(cycle(500,300),cycle(200,300)),('HIGH -300 / LOW 0 / T -300 µs','-22.50'))
        self.assertEqual(nominal_cycle_delta(cycle(100,3100),cycle(200,3000)),('HIGH +100 / LOW -100 / T 0 µs','+3.13'))
        self.assertEqual(nominal_cycle_delta(cycle(200,3000),cycle(100,3100))[1],'-3.13')
        self.assertEqual(nominal_cycle_delta(cycle(100,200),cycle(200,400))[1],'0.00')
        self.assertEqual(nominal_cycle_delta(cycle(5000000,5000000),cycle(4999900,5000100))[1],'0.00')
        self.assertEqual(nominal_cycle_delta(cycle(4999900,5000100),cycle(5000000,5000000))[1],'0.00')
        # Subtract exact ratios, not already-rounded display ratios.
        self.assertEqual(nominal_cycle_delta(cycle(100,200),cycle(200,100))[1],'+33.33')

    def test_cached_delta_and_invalid_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b,mem,report,rows=fixture(Path(tmp))
            snap=inspection.inspect_report(str(report))
            interval=preview.inspect_cycles(snap['preview'],-200,1500)
            for role in (0,1):
                selection=(role,1)
                first=focus.focus(snap['preview'],interval,selection,0)
                second=focus.focus(snap['preview'],interval,selection,1)
                self.assertIsNotNone(first);self.assertIsNotNone(second)
                panel=SimpleNamespace(owner=SimpleNamespace(t=lambda tr,en:en),cycle_interval=interval)
                describe=lambda x,y,d:PairReportReviewPanel.neighbor_confirmation_text(panel,snap,selection,x,y,d)
                with patch.object(inspection,'inspect_report',side_effect=AssertionError('Unexpected scan')),patch.object(inspection,'prepare_neighbor_navigation',side_effect=AssertionError('Unexpected transfer')):
                    for current,target,direction in ((first,second,1),(second,first,-1)):
                        message=describe(current,target,direction)
                        from fractions import Fraction
                        from decimal import Decimal, ROUND_HALF_UP
                        h,l,t=(target[k]-current[k] for k in ('high_us','low_us','total_us'))
                        exact=100*(Fraction(target['high_us'],target['total_us'])-Fraction(current['high_us'],current['total_us']))
                        rounded=(Decimal(exact.numerator)/Decimal(exact.denominator)).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP)
                        pp=f'{rounded:+.2f}' if rounded else '0.00'
                        signed=lambda n:f'{n:+d}' if n else '0'
                        self.assertIn(f'Nominal difference (target − current)\nHIGH {signed(h)} / LOW {signed(l)} / T {signed(t)} µs\nHIGH/T {pp} percentage points',message)
                        self.assertIn('CH1',message)
                        self.assertIn(('Reference' if role==0 else 'Candidate')+' | P1',message)
                        for label,item in (('Current',current),('Target',target)):
                            ticks='→'.join(map(str,item['ticks']));h,l,t=(item[k] for k in ('high_us','low_us','total_us'))
                            self.assertIn(f'{label} {item["ordinal"]+1}/2: {ticks} tick\nHIGH {h} / LOW {l} / T {t} µs\nHIGH/T {100*h/t:.2f}%',message)
                        self.assertIsNone(describe(current,dict(target,high_us=target['high_us']+1),direction))
                        self.assertIsNone(describe(current,target,-direction))
                    self.assertIsNone(describe(dict(first,total_us=1),second,1))

    def test_native_delta_dialog_and_gate_both_languages(self):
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
                            def main():return (wb.index,wb.segments,wb.page_no,tuple(wb.cursors),wb.cycle_marker,wb.cycle_previous,wb.current_view().lo,wb.current_view().hi,wb.display_profile())
                            def mini():return (p.result,p.preview_bounds,p.cursor_us,p.cursor2_us,p.cycle_focus_key,p.cycle_index)
                            def dialog(step,answer,mutate=None,visual=False):
                                # Inspect the actual X11 Tk messagebox and invoke its real button.
                                name=str(wb.window)+'.__tk__messagebox';observed=[];problems=[];deadline=time.monotonic()+5
                                def interact():
                                    if not int(root.tk.call('winfo','exists',name)) or not int(root.tk.call('winfo','ismapped',name)):
                                        if time.monotonic()<deadline:root.after(20,interact);return
                                        problems.append(AssertionError('Dialog not mapped'));root.tk.call('set','tk::Priv(button)','no');return
                                    try:
                                        text=root.tk.call(name+'.msg','cget','-text');observed.append(text)
                                        tr=lang=='TR';current='Mevcut' if tr else 'Current';target='Hedef' if tr else 'Target'
                                        one='4→6→9 tick\nHIGH 200 / LOW 300 / T 500 µs\nHIGH/T 40.00%';two='9→14→17 tick\nHIGH 500 / LOW 300 / T 800 µs\nHIGH/T 62.50%'
                                        self.assertIn(f'{current} {1 if step==1 else 2}/2: '+(one if step==1 else two),text)
                                        self.assertIn(f'{target} {2 if step==1 else 1}/2: '+(two if step==1 else one),text)
                                        header='Nominal fark (hedef − mevcut)' if tr else 'Nominal difference (target − current)'
                                        unit='yüzde puan' if tr else 'percentage points'
                                        sign='+' if step==1 else '-'
                                        self.assertIn(f'{header}\nHIGH {sign}300 / LOW 0 / T {sign}300 µs\nHIGH/T {sign}22.50 {unit}',text)
                                        self.assertIn('P1 | CH1',text);self.assertIn(str(a),text);self.assertIn('SHA256',text);self.assertIn('A/B',text)
                                        self.assertIn('nominal',text);self.assertIsNone(wb.worker)
                                        w=int(root.tk.call('winfo','width',name));h=int(root.tk.call('winfo','height',name));x=int(root.tk.call('winfo','rootx',name));y=int(root.tk.call('winfo','rooty',name))
                                        self.assertLessEqual(w,800);self.assertLessEqual(h,600);self.assertGreaterEqual(x,0);self.assertGreaterEqual(y,0)
                                        self.assertLessEqual(x+w,root.winfo_screenwidth());self.assertLessEqual(y+h,root.winfo_screenheight())
                                        if visual and os.environ.get('R46_VISUAL_DIR'):
                                            from PIL import ImageGrab
                                            ImageGrab.grab(bbox=(x,y,x+w,y+h)).save(Path(os.environ['R46_VISUAL_DIR'])/f'R46-{lang}.png')
                                        if mutate:mutate()
                                    except BaseException as exc:problems.append(exc)
                                    finally:root.tk.call(name+'.'+('no' if problems else answer),'invoke')
                                root.after(80,interact);buttons[step].invoke()
                                if problems:raise problems[0]
                                self.assertEqual(len(observed),1);idle()
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(report)):p.open_button.invoke();idle()
                            show();wb.cycle_fit_buttons['high'].invoke();root.update();old=main();old_mini=mini()
                            self.assertIsNotNone(wb.cycle_previous)
                            with patch.object(inspection,'prepare_neighbor_navigation',side_effect=AssertionError('Decline started worker')):
                                dialog(1,'no',visual=True)
                            self.assertEqual(main(),old);self.assertEqual(mini(),old_mini)
                            dialog(1,'yes');self.assertEqual(wb.cursors,[9,17]);self.assertIsNone(wb.cycle_previous)
                            dialog(-1,'yes');self.assertEqual(wb.cursors,[4,9]);self.assertEqual(p.cycle_index,0)
                            self.assertGreaterEqual(wb.canvas.winfo_height(),150)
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
