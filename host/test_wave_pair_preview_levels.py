"""R31 recorded level durations, unique physical channels and native display."""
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


class LevelTests(unittest.TestCase):
    def test_nominal_levels_and_missing_coverage(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); a,b,c,d = rows(base)
            def model(name, ref, candidate):
                path = base/name; reporting.report(comparison.compare(ref,candidate),path)
                return inspection.inspect_report(path)['preview']
            full = model('full.json',a,b); original = repr(full)
            result = preview.inspect_levels(full,-650,350)
            expected = ((350,300,350,(350,650)),(50,600,350,(50,650)),
                        (600,400,0,(600,1000)),(300,700,0,(300,1000)))
            actual = tuple((ch['high_us'],ch['low_us'],ch['unknown_us'],ch['high_ratio'])
                           for panel in result['panels'] for ch in panel['channels'])
            self.assertEqual(actual,expected)
            reverse = preview.inspect_levels(full,350,-650)
            self.assertEqual(reverse['signed_us'],-1000)
            self.assertEqual([p['channels'] for p in reverse['panels']],[p['channels'] for p in result['panels']])
            self.assertFalse(result['panels'][0]['continuous']); self.assertTrue(result['panels'][1]['continuous'])
            index = SessionIndex(a['path']); same = memory.capture(index,0,index.page(0),4,10,0,0,1,0)
            single = preview.inspect_levels(model('single.json',same,b),0,350)
            self.assertFalse(single['comparable'])
            self.assertEqual(len(single['panels'][0]['channels']),1)
            self.assertEqual(single['panels'][0]['channels'][0]['roles'],'AB')
            self.assertEqual(single['panels'][0]['channels'][0]['high_ratio'],(350,350))
            path=base/'lost.jsonl'
            events=[Event(BASE,1,0),Event(CHANGE,4,1),Event(CHANGE,7,129),Event(CHANGE,10,0),Event(LOST,13,0)]
            path.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA04',period_us=100)]+[dict(event_row(e),sequence=i) for i,e in enumerate(events)]))+'\n')
            index=SessionIndex(path); lost=memory.capture(index,0,index.page(0),4,7,0,7,1,1)
            terminal=model('lost.json',lost,c)
            for first,second in ((-299,599),(0,600),(300,1000),(700,900),(0,0),(700,700)):
                v=preview.inspect_levels(terminal,first,second)
                for panel in v['panels']:
                    for ch in panel['channels']:
                        self.assertEqual(ch['high_us']+ch['low_us'],panel['observed_us'])
                        self.assertEqual(ch['gap_us']+ch['lost_us'],ch['unknown_us'])
                        self.assertEqual(ch['high_us']+ch['low_us']+ch['unknown_us'],v['span_us'])
                        self.assertEqual(ch['high_ratio'],(ch['high_us'],panel['observed_us']) if panel['observed_us'] else None)
            endpoint=preview.inspect_levels(terminal,0,600)['panels'][0]
            self.assertFalse(endpoint['continuous']); self.assertTrue(endpoint['endpoint_unknown'])
            self.assertEqual(endpoint['channels'][0]['high_ratio'],(600,600))
            partial=preview.inspect_levels(terminal,300,1000)['panels'][0]['channels'][1]
            self.assertEqual((partial['high_us'],partial['low_us'],partial['lost_us'],partial['high_ratio']),(300,0,400,(300,300)))
            self.assertIsNone(preview.inspect_levels(terminal,700,900)['panels'][0]['channels'][0]['high_ratio'])
            for bad in (True,0.5,full['hi'],full['lo']-1):
                with self.assertRaises(ValueError): preview.inspect_levels(full,0,bad)
            self.assertEqual(repr(full),original)

    def test_native_level_readout_both_languages(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder); a,b,_,d=rows(base)
            path=base/'report.json'; reporting.report(comparison.compare(a,b),path)
            index=SessionIndex(a['path']); same=memory.capture(index,0,index.page(0),4,10,0,0,1,0)
            unlike=base/'single.json'; reporting.report(comparison.compare(same,b),unlike)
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
                            p=wb.pair_report_review
                            def state(): return (wb.index,wb.segments,wb.cursors[:],wb.active_jump,wb.display_profile(),wb.current_view().lo,wb.current_view().hi)
                            before=state()
                            def open_report(report):
                                with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(report)): p.open_button.invoke(); wait()
                                with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=moved): p.source_buttons[1].invoke()
                                p.verify_button.invoke(); wait(); self.root.update()
                            self.assertFalse(p.level_detail.winfo_manager()); open_report(path)
                            p.set_cursor(-650); self.assertFalse(p.level_detail.winfo_manager())
                            p.set_cursor(350,1); label=p.level_detail['text']
                            self.assertIn('HIGH 350 / LOW 300 / UNKNOWN 350 µs | 53.85%',label)
                            self.assertIn('HIGH 50 / LOW 600 / UNKNOWN 350 µs | 7.69%',label)
                            self.assertIn('HIGH 600 / LOW 400 / UNKNOWN 0 µs | 60.00%',label)
                            self.assertIn('HIGH 300 / LOW 700 / UNKNOWN 0 µs | 30.00%',label)
                            self.assertIn('eksik kapsama' if lang=='TR' else 'incomplete coverage',label)
                            self.assertIn('tam kapsama' if lang=='TR' else 'full coverage',label)
                            self.assertIn('GAP 350 µs',p.interval_detail['text'])
                            p.preview_buttons['in'].invoke(); p.preview_buttons['left'].invoke(); self.root.update()
                            self.assertEqual(p.level_detail['text'],label)
                            p.preview_buttons['fit'].invoke(); self.assertEqual(p.level_detail['text'],label)
                            p.set_cursor(-650,1); self.assertEqual(p.level_detail['text'].count('| UNKNOWN |'),4)
                            p.set_cursor(-900); p.set_cursor(-800,1)
                            self.assertIn('HIGH 0 / LOW 0 / UNKNOWN 100 µs | UNKNOWN',p.level_detail['text'])
                            p.set_cursor(-650); p.set_cursor(350,1); self.assertEqual(state(),before)
                            with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True): p.navigation_buttons[1].invoke(); wait()
                            self.assertEqual(p.level_detail['text'],label); self.assertEqual(str(wb.index.path),moved)
                            p.set_cursor(None,1); self.assertFalse(p.level_detail.winfo_manager()); self.assertFalse(p.level_detail['text'])
                            open_report(unlike); p.set_cursor(0); p.set_cursor(350,1)
                            self.assertFalse(p.result['preview']['comparable']); self.assertEqual(p.level_detail['text'].count('Ref AB CH1'),1)
                            self.assertNotIn('Ref B CH1',p.level_detail['text'])
                            source=Path(a['path']); source.write_bytes(original[source]+b' ')
                            try:
                                p.set_cursor(300,1); self.assertIsNone(p.result); self.assertFalse(p.level_detail.winfo_manager()); self.assertFalse(p.level_detail['text'])
                            finally: source.write_bytes(original[source])
                            self.assertGreaterEqual(wb.canvas.winfo_height(),150)
                            self.assertLessEqual(wb.section_view.winfo_height(),200)
                            self.assertEqual(wb.bookmarks,[]); self.assertEqual(wb.review_policies,{})
                            self.assertEqual({f:f.read_bytes() for f in original},original); self.assertFalse(callbacks,callbacks)
                        except BaseException as exc: errors.append(exc)
                        finally: wb.close()
                    with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory): self.root.nametowidget(self.root.cget('menu')).invoke(1)
                    if errors: raise errors[0]
                    self.assertIsNone(self.root.grab_current()); self.assertFalse(callbacks,callbacks)
            finally:
                app.close(); native.PairComparisonIntegrationTests.wait(self,lambda:not native.PairComparisonIntegrationTests.exists(self))


if __name__ == '__main__': unittest.main()
