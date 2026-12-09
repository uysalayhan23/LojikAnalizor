"""R27 actual source preview, missing observations and native read-only display."""
import json
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch
from event_core import Event, BASE, CHANGE, LOST, event_row
from session_index import SessionIndex
from pulse_search import ScanCancelled
import gui_la05
import wave_bookmarks as memory
import wave_pair_compare as comparison
import wave_pair_report as reporting
import wave_pair_report_review as inspection
import wave_pair_preview as preview
from test_wave_pair_compare import rows
import test_wave_pair_compare_integration as native


class PreviewTests(unittest.TestCase):
    def test_real_common_scale_and_lost_boundary(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); a,b,c,d = rows(base)
            path = base/'lost.jsonl'
            events = [Event(BASE,1,0), Event(CHANGE,4,1), Event(CHANGE,7,129), Event(CHANGE,10,0), Event(LOST,13,0)]
            path.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA04',period_us=100)] + [dict(event_row(e),sequence=i) for i,e in enumerate(events)]))+'\n')
            index = SessionIndex(path)
            lost = memory.capture(index,0,index.page(0),4,7,0,7,1,1)
            report = base/'report.json'; reporting.report(comparison.compare(lost,c),report)
            result = inspection.inspect_report(report); model = result['preview']
            self.assertEqual((model['lo'],model['hi']),(-300,1600))
            first,second = model['panels']
            self.assertTrue(first['lost']); self.assertEqual(first['observed_end'],600)
            self.assertEqual(first['gaps'],((600,1600),))
            # LOST excludes the preceding-to-LOST interval, but tick 7 is a real edge only if a later observation exists.
            self.assertEqual(first['runs'],((-300,0,0),(0,300,1),(300,600,129)))
            self.assertFalse(second['lost'])
            for p in model['panels']:
                for l,r,_ in p['runs']:
                    self.assertTrue(all(r<=g0 or l>=g1 for g0,g1 in p['gaps']))
            other = base/'other.json'; reporting.report(comparison.compare(a,b),other)
            model = inspection.inspect_report(other)['preview']
            self.assertEqual((model['lo'],model['hi']),(-1000,600))
            self.assertEqual([p['row']['us'] for p in model['panels']],[300,-700])
            self.assertFalse(inspection.inspect_report(self.make_report(base/'unlike.json',a,d))['preview']['comparable'])
            moved=Path(b['path']).rename(base/'moved.jsonl')
            result=inspection.inspect_report(other,replacements=(None,str(moved)))
            self.assertEqual(result['preview']['panels'][1]['row']['path'],str(moved))
            with self.assertRaises(ScanCancelled): preview.build(result['comparison'],lambda:True)
            moved.write_bytes(moved.read_bytes()+b' ')
            with self.assertRaises(ValueError): preview.build(result['comparison'])

    @staticmethod
    def make_report(path,a,b):
        reporting.report(comparison.compare(a,b),path); return path

    def test_native_preview_both_languages(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); a,b,_,d = rows(base)
            report=self.make_report(base/'report.json',a,b); unlike=self.make_report(base/'unlike.json',a,d)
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
                            p=wb.pair_report_review; cv=p.preview_canvas
                            wait=lambda: native.PairComparisonIntegrationTests.wait(self,lambda:wb.worker is None)
                            before=(wb.index,wb.segments,wb.cursors[:],wb.active_jump,wb.display_profile(),wb.current_view().lo,wb.current_view().hi)
                            def open_report(path):
                                with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(path)):
                                    p.open_button.invoke(); wait()
                                self.root.update()
                            self.assertFalse(cv.find_withtag('trace'))
                            open_report(report)
                            self.assertTrue(cv.find_withtag('trace'))
                            x=lambda tag:cv.coords(cv.find_withtag(tag)[0])[0]
                            self.assertAlmostEqual(x('marker00')-x('axis0'),x('marker10')-x('axis1'))
                            self.assertAlmostEqual((x('marker01')-x('marker00'))/(x('marker10')-x('marker11')),3/7)
                            for width,height in ((800,600),(1024,720)):
                                wb.window.geometry(f'{width}x{height}'); self.root.update()
                                self.assertGreaterEqual(wb.canvas.winfo_height(),150)
                                self.assertLessEqual(wb.section_view.winfo_height(),min(200,height//3))
                                self.assertAlmostEqual(x('marker00')-x('axis0'),x('marker10')-x('axis1'))
                            open_report(unlike)
                            labels=[cv.itemcget(i,'text') for i in cv.find_all() if cv.type(i)=='text']
                            self.assertTrue(any(('kıyas yok' if lang=='TR' else 'no comparison') in x for x in labels))
                            p.clear_button.invoke(); self.assertFalse(cv.find_all())
                            open_report(report)
                            self.assertEqual((wb.index,wb.segments,wb.cursors,wb.active_jump,wb.display_profile(),wb.current_view().lo,wb.current_view().hi),before)
                            self.assertEqual(wb.bookmarks,[]); self.assertEqual(wb.review_policies,{})
                            self.assertEqual({f:f.read_bytes() for f in original},original)
                            self.assertFalse(callbacks,callbacks)
                        except BaseException as exc: errors.append(exc)
                        finally: wb.close()
                    with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):
                        self.root.nametowidget(self.root.cget('menu')).invoke(1)
                    if errors: raise errors[0]
                    self.assertIsNone(self.root.grab_current()); self.assertFalse(callbacks,callbacks)
            finally:
                app.close(); native.PairComparisonIntegrationTests.wait(self,lambda:not native.PairComparisonIntegrationTests.exists(self))


if __name__ == '__main__': unittest.main()
