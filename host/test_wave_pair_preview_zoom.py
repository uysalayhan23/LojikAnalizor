"""R28 shared viewport clipping and actual LA05 memory controls."""
import json
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch
from event_core import Event, BASE, CHANGE, LOST, event_row
from session_index import SessionIndex
import diagnostic_jump
import gui_la05
from wave_display_profile import DisplayProfile
import wave_bookmarks as memory
import wave_pair_compare as comparison
import wave_pair_report as reporting
import wave_pair_report_review as inspection
import wave_pair_preview as preview
from test_wave_pair_compare import rows
import test_wave_pair_compare_integration as native


class PreviewZoomTests(unittest.TestCase):
    def test_shared_window_real_lost_and_bounds(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); a,b,c,d = rows(base)
            path = base/'lost.jsonl'
            events = [Event(BASE,1,0), Event(CHANGE,4,1), Event(CHANGE,7,129), Event(CHANGE,10,0), Event(LOST,13,0)]
            path.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA04',period_us=100)] + [dict(event_row(e),sequence=i) for i,e in enumerate(events)]))+'\n')
            index = SessionIndex(path)
            lost = memory.capture(index,0,index.page(0),4,7,0,7,1,1)
            report = base/'report.json'; reporting.report(comparison.compare(lost,c),report)
            model = inspection.inspect_report(report)['preview']
            fit = (model['lo'],model['hi']); self.assertEqual(fit,(-300,1600))
            original = repr(model)
            bounds = fit
            for _ in range(20): bounds = preview.adjust(model,bounds,'in')
            self.assertEqual(bounds[1]-bounds[0],100)
            for _ in range(60): bounds = preview.adjust(model,bounds,'right')
            self.assertEqual(bounds,(1500,1600))
            self.assertEqual(preview.window(model,bounds)['panels'][0]['gaps'],(bounds,))
            self.assertFalse(preview.window(model,bounds)['panels'][0]['runs'])
            for _ in range(60): bounds = preview.adjust(model,bounds,'left')
            self.assertEqual(bounds,(-300,-200))
            for _ in range(20): bounds = preview.adjust(model,bounds,'out')
            self.assertEqual(bounds,fit)
            clipped = preview.window(model,(250,800))
            self.assertEqual(clipped['panels'][0]['runs'],((250,300,1),(300,600,129)))
            self.assertEqual(clipped['panels'][0]['gaps'],((600,800),))
            self.assertTrue(clipped['panels'][0]['lost'])
            self.assertEqual(preview.window(model,fit),model)
            self.assertEqual(repr(model),original)
            for bad in ((-301,0),(0,0),(0,1601),(False,100)):
                with self.assertRaises(ValueError): preview.window(model,bad)
            with self.assertRaises(ValueError): preview.adjust(model,fit,'unknown')

    def test_native_shared_zoom_both_languages(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); a,b,_,d = rows(base)
            report = base/'report.json'; reporting.report(comparison.compare(a,b),report)
            unlike = base/'unlike.json'; reporting.report(comparison.compare(a,d),unlike)
            moved = str(Path(b['path']).rename(base/'moved.jsonl'))
            original = {p:p.read_bytes() for p in base.iterdir()}
            self.root = tk.Tk(); app = gui_la05.LA05App(self.root); callbacks=[]
            self.root.report_callback_exception=lambda *args:callbacks.append(args[1])
            try:
                for lang in ('TR','EN'):
                    app.lang.set(lang); app.rebuild(); self.root.update()
                    errors=[]; real=gui_la05.ProtocolWorkbench
                    def factory(*args):
                        wb=real(*args); wb.window.after(60,lambda:exercise(wb)); return wb
                    def exercise(wb):
                        try:
                            wb.window.geometry('800x600'); wb.load(a['path']); self.root.update()
                            wb.section_buttons['memory'].invoke(); self.root.update()
                            wait=lambda: native.PairComparisonIntegrationTests.wait(self,lambda:wb.worker is None)
                            jump=diagnostic_jump.Jump(a['path'],a['sha256'],0,4,255,1,1,1,'first')
                            wb.stage_jump(jump); wb.jump_apply.invoke(); wait()
                            profile=DisplayProfile(('Saat','','','','','','','Çıkış'),(True,False,False,False,False,False,False,False))
                            wb.apply_display_profile(profile); wb.wave_buttons['in'].invoke()
                            p=wb.pair_report_review; cv=p.preview_canvas
                            def state(): return (wb.index,wb.segments,wb.cursors[:],wb.active_jump,wb.display_profile(),wb.current_view().lo,wb.current_view().hi)
                            before=state()
                            def open_report(path):
                                with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(path)):
                                    p.open_button.invoke(); wait()
                                self.root.update()
                            def act(name): p.preview_buttons[name].invoke(); self.root.update()
                            self.assertFalse(p.preview_tools.winfo_manager())
                            open_report(report); self.assertIsNone(p.result)
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=moved): p.source_buttons[1].invoke()
                            p.verify_button.invoke(); wait(); self.root.update()
                            self.assertEqual(p.preview_bounds,(-1000,600)); saved=p.result
                            self.assertIn('disabled',str(p.preview_buttons['out']['state']))
                            act('in'); self.assertEqual(p.preview_bounds,(-600,200))
                            self.assertEqual(len(cv.find_withtag('edge')),2)
                            x=lambda tag:cv.coords(cv.find_withtag(tag)[0])[0]
                            self.assertAlmostEqual(x('marker00')-x('axis0'),x('marker10')-x('axis1'))
                            act('right'); self.assertEqual(p.preview_bounds,(-200,600))
                            self.assertFalse(cv.find_withtag('marker11'))
                            self.assertTrue(cv.find_withtag('marker01'))
                            self.assertIn('800 µs',p.preview_range['text'])
                            act('left'); self.assertEqual(p.preview_bounds,(-600,200))
                            act('out'); self.assertEqual(p.preview_bounds,(-1000,600))
                            act('in'); act('fit'); self.assertEqual(p.preview_bounds,(-1000,600))
                            self.assertIs(p.result,saved); self.assertEqual(state(),before)
                            act('in'); bounds=p.preview_bounds
                            with patch('wave_bookmark_gui.messagebox.askyesno',return_value=False): p.navigation_buttons[1].invoke()
                            self.assertEqual(p.preview_bounds,bounds); self.assertEqual(state(),before)
                            with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True): p.navigation_buttons[1].invoke(); wait()
                            self.assertEqual(p.preview_bounds,bounds); self.assertEqual(str(wb.index.path),moved)
                            self.assertEqual(wb.cursors,[14,7]); self.assertEqual(wb.display_profile(),profile)
                            after=state()
                            for width,height in ((800,600),(1024,720)):
                                wb.window.geometry(f'{width}x{height}'); self.root.update()
                                self.assertGreaterEqual(wb.canvas.winfo_height(),150)
                                self.assertLessEqual(wb.section_view.winfo_height(),min(200,height//3))
                            source=Path(a['path']); source.write_bytes(original[source]+b' ')
                            try:
                                act('in'); self.assertIsNone(p.result); self.assertFalse(cv.find_all()); self.assertIsNone(p.preview_bounds)
                            finally: source.write_bytes(original[source])
                            self.assertEqual(state(),after)
                            open_report(unlike)
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=moved): p.source_buttons[1].invoke()
                            p.verify_button.invoke(); wait(); self.assertIsNotNone(p.result); act('in')
                            labels=[cv.itemcget(i,'text') for i in cv.find_all() if cv.type(i)=='text']
                            self.assertTrue(any(('kıyas yok' if lang=='TR' else 'no comparison') in label for label in labels))
                            p.clear_button.invoke(); self.assertFalse(cv.find_all()); self.assertFalse(p.preview_tools.winfo_manager())
                            self.assertEqual(wb.bookmarks,[]); self.assertEqual(wb.review_policies,{})
                            self.assertEqual({f:f.read_bytes() for f in original},original); self.assertFalse(callbacks,callbacks)
                        except BaseException as exc: errors.append(exc)
                        finally: wb.close()
                    with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):
                        self.root.nametowidget(self.root.cget('menu')).invoke(1)
                    if errors: raise errors[0]
                    self.assertIsNone(self.root.grab_current()); self.assertFalse(callbacks,callbacks)
            finally:
                app.close(); native.PairComparisonIntegrationTests.wait(self,lambda:not native.PairComparisonIntegrationTests.exists(self))


if __name__ == '__main__': unittest.main()
