"""R29 shared nominal cursor, recorded held-state readout and native interaction."""
import json
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch
from event_core import Event, BASE, CHANGE, LOST, event_row
from session_index import SessionIndex
import gui_la05
import diagnostic_jump
from wave_display_profile import DisplayProfile
import wave_bookmarks as memory
import wave_pair_compare as comparison
import wave_pair_report as reporting
import wave_pair_report_review as inspection
import wave_pair_preview as preview
from test_wave_pair_compare import rows
import test_wave_pair_compare_integration as native


class PreviewCursorTests(unittest.TestCase):
    def test_recorded_tick_levels_and_unknown(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); a,b,c,d = rows(base)
            path = base/'lost.jsonl'
            events = [Event(BASE,1,0), Event(CHANGE,4,1), Event(CHANGE,7,129), Event(CHANGE,10,0), Event(LOST,13,0)]
            path.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA04',period_us=100)] + [dict(event_row(e),sequence=i) for i,e in enumerate(events)]))+'\n')
            index = SessionIndex(path)
            lost = memory.capture(index,0,index.page(0),4,7,0,7,1,1)
            report = base/'report.json'; reporting.report(comparison.compare(lost,c),report)
            model = inspection.inspect_report(report)['preview']; original = repr(model)
            for pos,tick,nominal,levels in ((-300,1,-300,(0,0)),(-1,3,-100,(0,0)),(0,4,0,(1,0)),(299,6,200,(1,0)),(300,7,300,(1,1)),(599,9,500,(1,1)),(600,None,None,(None,None)),(1300,None,None,(None,None))):
                with self.subTest(pos=pos):
                    ref,cand = preview.read_cursor(model,pos)
                    self.assertEqual((ref['tick'],ref['nominal_us'],ref['levels']),(tick,nominal,levels))
                    self.assertEqual(ref['channels'],(1,8)); self.assertEqual(ref['page'],1)
            for bad in (True,1.5,1600,-301):
                with self.assertRaises(ValueError): preview.read_cursor(model,bad)
            for width in (580,800,1024):
                for role in (0,1):
                    left,right=preview.plot_limits(width,role)
                    self.assertEqual(preview.cursor_at(width,(-1000,600),(left+right)/2,90),-200)
                    self.assertEqual(preview.cursor_at(width,(-1000,600),right,90),599)
                    self.assertIsNone(preview.cursor_at(width,(-1000,600),left,50))
                self.assertIsNone(preview.cursor_at(width,(-1000,600),0,90))
            self.assertEqual(repr(model),original)

    def test_native_shared_cursor_both_languages(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); a,b,_,d = rows(base)
            report=base/'report.json'; reporting.report(comparison.compare(a,b),report)
            unlike=base/'unlike.json'; reporting.report(comparison.compare(a,d),unlike)
            moved=str(Path(b['path']).rename(base/'moved.jsonl'))
            original={p:p.read_bytes() for p in base.iterdir()}
            self.root=tk.Tk(); app=gui_la05.LA05App(self.root); callbacks=[]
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
                                with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(path)): p.open_button.invoke(); wait()
                                with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=moved): p.source_buttons[1].invoke()
                                p.verify_button.invoke(); wait(); self.root.update()
                            self.assertFalse(p.cursor_tools.winfo_manager())
                            open_report(report); self.assertIsNotNone(p.result)
                            self.assertIsNone(p.cursor_us); self.assertFalse(cv.find_withtag('shared_cursor'))
                            def click(role,pos,event='<Button-1>'):
                                lo,hi=p.preview_bounds; l,r=preview.plot_limits(cv.winfo_width(),role)
                                x=round(l+(pos-lo)*(r-l)/(hi-lo))
                                cv.event_generate(event,x=x,y=90); self.root.update()
                            click(0,-800); self.assertAlmostEqual(p.cursor_us,-800,delta=10)
                            self.assertIn('UNKNOWN',p.cursor_detail['text'])
                            click(1,150,'<B1-Motion>'); self.assertAlmostEqual(p.cursor_us,150,delta=10)
                            self.assertIn('tick 5 (+100 µs)',p.cursor_detail['text']); self.assertIn('tick 15 (+100 µs)',p.cursor_detail['text'])
                            self.assertIn('A CH1=1 / B CH8=0',p.cursor_detail['text'])
                            self.assertIn('A CH1=1 / B CH8=0',p.cursor_detail['text'])
                            self.assertEqual(len(cv.find_withtag('shared_cursor')),2)
                            offsets=[cv.coords(cv.find_withtag(f'cursor{i}')[0])[0]-preview.plot_limits(cv.winfo_width(),i)[0] for i in (0,1)]
                            self.assertAlmostEqual(*offsets)
                            pos=p.cursor_us; p.cursor_buttons[-1].invoke(); self.assertEqual(p.cursor_us,pos-100)
                            p.cursor_buttons[1].invoke(); self.assertEqual(p.cursor_us,pos)
                            p.preview_buttons['in'].invoke(); p.preview_buttons['left'].invoke(); self.root.update()
                            self.assertEqual(p.cursor_us,pos); self.assertFalse(cv.find_withtag('shared_cursor'))
                            self.assertIn('pencere dışında' if lang=='TR' else 'outside window',p.cursor_detail['text'])
                            p.preview_buttons['fit'].invoke(); self.assertEqual(len(cv.find_withtag('shared_cursor')),2)
                            self.assertEqual(state(),before)
                            with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True): p.navigation_buttons[1].invoke(); wait()
                            self.assertEqual(p.cursor_us,pos); self.assertEqual(str(wb.index.path),moved); self.assertEqual(wb.display_profile(),profile)
                            after=state()
                            source=Path(a['path']); source.write_bytes(original[source]+b' ')
                            try:
                                p.cursor_buttons[1].invoke(); self.assertIsNone(p.result); self.assertIsNone(p.cursor_us); self.assertFalse(cv.find_all())
                            finally: source.write_bytes(original[source])
                            self.assertEqual(state(),after)
                            open_report(unlike); self.assertIsNone(p.cursor_us); p.cursor_buttons[1].invoke()
                            self.assertIsNotNone(p.cursor_us); self.assertFalse(p.result['preview']['comparable'])
                            p.cursor_buttons[0].invoke(); self.assertIsNone(p.cursor_us); self.assertFalse(cv.find_withtag('shared_cursor'))
                            p.clear_button.invoke(); self.assertFalse(p.cursor_tools.winfo_manager())
                            self.assertEqual(wb.bookmarks,[]); self.assertEqual(wb.review_policies,{})
                            self.assertEqual({f:f.read_bytes() for f in original},original); self.assertFalse(callbacks,callbacks)
                            self.assertGreaterEqual(wb.canvas.winfo_height(),150)
                        except BaseException as exc: errors.append(exc)
                        finally: wb.close()
                    with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory): self.root.nametowidget(self.root.cget('menu')).invoke(1)
                    if errors: raise errors[0]
                    self.assertIsNone(self.root.grab_current()); self.assertFalse(callbacks,callbacks)
            finally:
                app.close(); native.PairComparisonIntegrationTests.wait(self,lambda:not native.PairComparisonIntegrationTests.exists(self))


if __name__ == '__main__': unittest.main()
