"""R24 strict read-only report inspection and native memory acceptance."""
import hashlib
import json
from pathlib import Path
import tempfile
import threading
import tkinter as tk
import unittest
from unittest.mock import patch
import gui_la05
import diagnostic_jump
import wave_service as service
from wave_display_profile import DisplayProfile
import wave_pair_compare as comparison
import wave_pair_report as reporting
import wave_pair_report_review as inspection
from pulse_search import ScanCancelled
from test_wave_pair_compare import rows
import test_wave_pair_compare_integration as native


class ReportReviewTests(unittest.TestCase):
    def test_original_reports_and_strict_schema(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); a,b,_,d = rows(base)
            for i,(ref,target,delta) in enumerate(((a,b,-1000),(b,a,1000),(a,d,None))):
                path = base/f'{i}.json'; reporting.report(comparison.compare(ref,target),path)
                raw = path.read_bytes(); result = inspection.inspect_report(path)
                self.assertEqual(result['sha256'],hashlib.sha256(raw).hexdigest())
                self.assertEqual(result['comparison']['delta_us'],delta)
                self.assertEqual(result['comparison']['rows'],(ref,target))
                self.assertEqual(path.read_bytes(),raw)
            data = json.loads((base/'0.json').read_bytes())
            for key,value in (('comparable',1),('delta_us',-1000.0),('delta_us',0),('extra',None),('scope','safe')):
                with self.subTest(key=key,value=value), self.assertRaises(ValueError):
                    inspection.decode(json.dumps(dict(data,**{key:value})).encode())
            for key,value in (('page_1based',True),('a_channel_1based',9),('source_path','relative.jsonl'),('source_sha256','bad'),('note','bad\n'),('nominal_us',3),('a_edge','both')):
                with self.subTest(key=key,value=value), self.assertRaises(ValueError):
                    inspection.decode(json.dumps(dict(data,reference=dict(data['reference'],**{key:value}))).encode())
            for raw in (b'{"schema":1,"schema":2}',b'{"delta_us":NaN}',b'\xff',b' '* (inspection.MAX_BYTES+1)):
                with self.assertRaises(ValueError): inspection.decode(raw)

    def test_tampered_edges_sources_and_report_race(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); a,b,_,_ = rows(base)
            path = base/'report.json'; reporting.report(comparison.compare(a,b),path)
            raw = path.read_bytes(); data = json.loads(raw)
            # Internally consistent timing claim, but no actual edge at tick 5.
            fake = dict(data,reference=dict(data['reference'],a_tick=5,signed_ticks=2,nominal_us=200),delta_us=-900)
            path.write_text(json.dumps(fake))
            with self.assertRaises(ValueError): inspection.inspect_report(path)
            path.write_text(json.dumps(dict(data,reference=dict(data['reference'],record_version='LA03'))))
            with self.assertRaises(ValueError): inspection.inspect_report(path)
            path.write_bytes(raw); source = Path(a['path']); original = source.read_bytes()
            source.rename(base/'moved.jsonl')
            with self.assertRaisesRegex(ValueError,'Reference source unavailable'): inspection.inspect_report(path)
            (base/'moved.jsonl').rename(source)
            source.write_bytes(original+b' ')
            with self.assertRaises(ValueError): inspection.inspect_report(path)
            source.write_bytes(original)
            real = comparison.compare
            def change(*args):
                result = real(*args); path.write_bytes(raw+b' '); return result
            with patch.object(comparison,'compare',side_effect=change), self.assertRaisesRegex(ValueError,'Report changed'):
                inspection.inspect_report(path)
            path.write_bytes(raw)
            with self.assertRaises(ScanCancelled): inspection.inspect_report(path,lambda:True)
            self.assertEqual(source.read_bytes(),original)

    def test_native_read_only_both_languages(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); a,b,_,d = rows(base)
            paths = [base/'verified.json',base/'different.json']
            for path,target in zip(paths,(b,d)): reporting.report(comparison.compare(a,target),path)
            bad = base/'bad.json'; bad.write_text('{}')
            saved = base/'memory.json'; service.export([a,b],saved)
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
                            wb.apply_display_profile(DisplayProfile(('Saat','','','','','','','Çıkış'),(True,False,False,False,False,False,False,False)))
                            wb.wave_buttons['in'].invoke()
                            p=wb.pair_report_review; old=(wb.index,wb.segments,wb.cursors[:],wb.active_jump,wb.display_profile(),wb.current_view().lo,wb.current_view().hi)
                            def read(path):
                                with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(path)):
                                    p.open_button.invoke(); wait()
                            read(paths[0]); self.assertEqual(p.result['comparison']['delta_us'],-1000)
                            self.assertIn(hashlib.sha256(original[paths[0]]).hexdigest(),p.entries[0].get())
                            self.assertIn(a['path'],p.entries[1].get()); self.assertIn(b['sha256'],p.entries[2].get())
                            self.assertTrue(all(str(e['state'])=='readonly' for e in p.entries))
                            self.assertGreaterEqual(wb.canvas.winfo_height(),150)
                            read(paths[1]); self.assertIsNone(p.result['comparison']['delta_us'])
                            read(bad); self.assertIsNone(p.result); self.assertTrue(all(not e.get() for e in p.entries))
                            self.assertIn('doğrulanamadı' if lang=='TR' else 'failed',p.detail['text'])
                            entered=threading.Event(); real_compare=comparison.compare
                            def controlled(ref,target,stop):
                                entered.set()
                                if not wb.stop.wait(3): raise RuntimeError('Cancellation fixture timeout')
                                return real_compare(ref,target,stop)
                            with patch.object(comparison,'compare',side_effect=controlled), patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(paths[0])):
                                p.open_button.invoke(); native.PairComparisonIntegrationTests.wait(self,entered.is_set)
                                self.assertIn('disabled',str(p.open_button['state'])); wb.stop.set(); wait()
                            self.assertIsNone(p.result); self.assertIn('iptal' if lang=='TR' else 'cancelled',p.detail['text'])
                            read(paths[0]); p.clear_button.invoke(); self.assertIsNone(p.result)
                            self.assertEqual((wb.index,wb.segments,wb.cursors,wb.active_jump,wb.display_profile(),wb.current_view().lo,wb.current_view().hi),old)
                            self.assertEqual(wb.bookmarks,[]); self.assertEqual(wb.review_policies,{})
                            self.assertIsNone(wb.pair_compare.result)
                            with patch('wave_bookmark_gui.filedialog.askopenfilename',return_value=str(saved)):
                                wb.bookmark_buttons['import'].invoke(); wait()
                            panel=wb.pair_compare
                            for w,i in zip(panel.choices,(0,1)):
                                w.current(i); w.event_generate('<<ComboboxSelected>>')
                            panel.run.invoke(); wait(); selected=panel.result
                            self.assertEqual(selected['delta_us'],-1000)
                            read(paths[0]); self.assertIs(panel.result,selected)
                            self.assertEqual(wb.bookmarks,[a,b]); self.assertEqual(panel.selected(),(a,b))
                            self.assertEqual((wb.index,wb.segments,wb.cursors,wb.active_jump,wb.display_profile(),wb.current_view().lo,wb.current_view().hi),old)
                            self.assertFalse(callbacks,callbacks)
                            self.assertEqual({f:f.read_bytes() for f in original},original)
                        except BaseException as exc: errors.append(exc)
                        finally: wb.close()
                    with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):
                        self.root.nametowidget(self.root.cget('menu')).invoke(1)
                    if errors: raise errors[0]
                    self.assertIsNone(self.root.grab_current()); self.assertFalse(callbacks,callbacks)
            finally:
                app.close(); native.PairComparisonIntegrationTests.wait(self,lambda:not native.PairComparisonIntegrationTests.exists(self))


if __name__ == '__main__': unittest.main()
