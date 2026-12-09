"""R30 dual shared cursors and observed interval acceptance."""
import json
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch
from event_core import Event, BASE, CHANGE, LOST, event_row
from session_index import SessionIndex
import gui_la05
import wave_bookmarks as memory
import wave_pair_compare as comparison
import wave_pair_report as reporting
import wave_pair_report_review as inspection
import wave_pair_preview as preview
from test_wave_pair_compare import rows
import test_wave_pair_compare_integration as native


class IntervalTests(unittest.TestCase):
    def test_observed_interval_and_unknown_endpoints(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); a,b,c,d = rows(base)
            path = base/'lost.jsonl'
            events = [Event(BASE,1,0), Event(CHANGE,4,1), Event(CHANGE,7,129), Event(CHANGE,10,0), Event(LOST,13,0)]
            path.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA04',period_us=100)] + [dict(event_row(e),sequence=i) for i,e in enumerate(events)]))+'\n')
            index = SessionIndex(path); lost = memory.capture(index,0,index.page(0),4,7,0,7,1,1)
            report = base/'report.json'; reporting.report(comparison.compare(lost,c),report)
            model = inspection.inspect_report(report)['preview']; original = repr(model)
            for first,second,observed,gap,lost_us,unknown,continuous in ((-299,599,898,0,0,False,True),(0,600,600,0,0,True,False),(300,1000,300,0,400,True,False),(1000,300,300,0,400,True,False),(700,900,0,0,200,True,False),(0,0,0,0,0,False,False),(700,700,0,0,0,True,False)):
                with self.subTest(first=first,second=second):
                    result=preview.inspect_interval(model,first,second); ref=result['panels'][0]
                    self.assertEqual(result['signed_us'],second-first)
                    self.assertEqual(result['span_us'],abs(second-first))
                    self.assertEqual((ref['observed_us'],ref['gap_us'],ref['lost_us'],ref['endpoint_unknown'],ref['continuous']),(observed,gap,lost_us,unknown,continuous))
                    self.assertEqual(ref['first'],preview.read_cursor(model,first)[0]); self.assertEqual(ref['second'],preview.read_cursor(model,second)[0])
                    for panel in result['panels']: self.assertEqual(panel['observed_us']+panel['gap_us']+panel['lost_us'],result['span_us'])
            other=base/'other.json'; reporting.report(comparison.compare(a,b),other)
            full=inspection.inspect_report(other)['preview']; r=preview.inspect_interval(full,-650,350)
            self.assertEqual((r['panels'][0]['observed_us'],r['panels'][0]['gap_us']),(650,350))
            self.assertTrue(r['panels'][0]['endpoint_unknown']); self.assertTrue(r['panels'][1]['continuous'])
            self.assertEqual((r['panels'][1]['first']['tick'],r['panels'][1]['second']['tick']),(7,17))
            unlike=base/'unlike.json'; reporting.report(comparison.compare(a,d),unlike)
            self.assertFalse(preview.inspect_interval(inspection.inspect_report(unlike)['preview'],0,100)['comparable'])
            for bad in (True,0.5,1600,-301):
                with self.assertRaises(ValueError): preview.inspect_interval(model,0,bad)
            self.assertEqual(repr(model),original)

    def test_native_dual_cursor_both_languages(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder); a,b,_,d=rows(base)
            path=base/'report.json'; reporting.report(comparison.compare(a,b),path)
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
                            p=wb.pair_report_review; cv=p.preview_canvas
                            def state(): return (wb.index,wb.segments,wb.cursors[:],wb.active_jump,wb.display_profile(),wb.current_view().lo,wb.current_view().hi)
                            before=state()
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(path)): p.open_button.invoke(); wait()
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=moved): p.source_buttons[1].invoke()
                            p.verify_button.invoke(); wait(); self.root.update()
                            self.assertEqual(p.cursor_role.get(),0)
                            p.set_cursor(-650); p.cursor_roles[1].invoke()
                            self.assertEqual(p.cursor_role.get(),1)
                            l,r=preview.plot_limits(cv.winfo_width(),1); lo,hi=p.preview_bounds
                            cv.event_generate('<Button-1>',x=round(l+(350-lo)*(r-l)/(hi-lo)),y=90); self.root.update()
                            self.assertAlmostEqual(p.cursor2_us,350,delta=10); self.assertEqual(p.cursor_us,-650)
                            p.set_cursor(350,1); self.assertEqual(len(cv.find_withtag('second_cursor')),2)
                            self.assertEqual(len(cv.find_withtag('shared_cursor')),2); self.assertEqual(len(cv.find_withtag('interval')),2)
                            self.assertIn('+1000 µs',p.interval_detail['text']); self.assertIn('GAP 350 µs',p.interval_detail['text'])
                            self.assertIn('uç UNKNOWN' if lang=='TR' else 'endpoint UNKNOWN',p.interval_detail['text'])
                            self.assertIn('kesintisiz kapsama' if lang=='TR' else 'continuous coverage',p.interval_detail['text'])
                            self.assertIn('tick 17 (+300 µs)',p.interval_detail['text'])
                            p.cursor_buttons[-1].invoke(); self.assertEqual(p.cursor2_us,250); self.assertEqual(p.cursor_us,-650)
                            p.cursor_buttons[1].invoke(); self.assertEqual(p.cursor2_us,350)
                            p.set_cursor(-650,1); self.assertIn('+0 µs',p.interval_detail['text']); self.assertFalse(cv.find_withtag('interval'))
                            p.set_cursor(-800,1); self.assertIn('-150 µs',p.interval_detail['text'])
                            p.set_cursor(350,1); p.preview_buttons['in'].invoke(); p.preview_buttons['left'].invoke(); self.root.update()
                            self.assertEqual((p.cursor_us,p.cursor2_us),(-650,350)); self.assertFalse(cv.find_withtag('second_cursor'))
                            p.preview_buttons['fit'].invoke(); self.assertEqual(len(cv.find_withtag('second_cursor')),2)
                            self.assertEqual(state(),before)
                            with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True): p.navigation_buttons[1].invoke(); wait()
                            self.assertEqual((p.cursor_us,p.cursor2_us),(-650,350)); self.assertEqual(p.cursor_role.get(),1)
                            self.assertEqual(str(wb.index.path),moved); after=state()
                            p.cursor_buttons[0].invoke(); self.assertIsNone(p.cursor2_us); self.assertEqual(p.cursor_us,-650)
                            p.set_cursor(350,1); source=Path(a['path']); source.write_bytes(original[source]+b' ')
                            try:
                                p.cursor_buttons[1].invoke(); self.assertIsNone(p.result); self.assertIsNone(p.cursor_us); self.assertIsNone(p.cursor2_us); self.assertFalse(cv.find_all())
                            finally: source.write_bytes(original[source])
                            self.assertEqual(state(),after); p.verify_button.invoke(); wait(); self.assertEqual(p.cursor_role.get(),0)
                            self.assertIsNone(p.cursor2_us); self.assertIsNone(p.cursor_us)
                            p.clear_button.invoke(); self.assertFalse(p.interval_detail.winfo_manager())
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
