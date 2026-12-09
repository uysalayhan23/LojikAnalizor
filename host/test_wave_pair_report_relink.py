"""R25 explicit role-specific, read-only source relocation acceptance."""
import hashlib
from pathlib import Path
import tempfile
import threading
import tkinter as tk
import unittest
from unittest.mock import patch
import gui_la05
import wave_pair_compare as comparison
import wave_pair_report as reporting
import wave_pair_report_review as inspection
from pulse_search import ScanCancelled
from test_wave_pair_compare import rows
import test_wave_pair_compare_integration as native


class RelinkTests(unittest.TestCase):
    def test_moved_sources_preserve_original_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); a,b,_,d = rows(base)
            reports = []
            for i,(ref,target,delta) in enumerate(((a,b,-1000),(b,a,1000),(a,d,None),(b,d,None))):
                path = base/f'{i}.json'; reporting.report(comparison.compare(ref,target),path)
                reports.append((path,path.read_bytes(),ref,target,delta))
            moved = {r['path']:str(Path(r['path']).rename(base/('moved-'+Path(r['path']).name))) for r in (a,b)}
            originals = {p:p.read_bytes() for p in base.iterdir()}
            for path,raw,ref,target,delta in reports:
                paths = (moved[ref['path']],moved[target['path']])
                result = inspection.inspect_report(path,replacements=paths,expected_sha256=hashlib.sha256(raw).hexdigest())
                self.assertEqual(result['original_rows'],(ref,target))
                self.assertEqual(result['effective_paths'],paths)
                self.assertEqual(result['comparison']['rows'],(dict(ref,path=paths[0]),dict(target,path=paths[1])))
                self.assertEqual(result['comparison']['delta_us'],delta)
                self.assertEqual(result['sha256'],hashlib.sha256(raw).hexdigest())
                self.assertEqual(result['data']['reference']['source_path'],ref['path'])
            self.assertEqual({p:p.read_bytes() for p in base.iterdir()},originals)

    def test_relink_fail_closed_and_pinned_report(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); a,b,_,_ = rows(base)
            path = base/'report.json'; reporting.report(comparison.compare(a,b),path)
            raw = path.read_bytes(); digest = hashlib.sha256(raw).hexdigest()
            moved = Path(a['path']).rename(base/'moved.jsonl'); source = moved.read_bytes()
            valid = (str(moved),None)
            result = inspection.inspect_report(path,replacements=valid,expected_sha256=digest)
            self.assertEqual(result['comparison']['delta_us'],-1000)
            for replacement in (('relative.jsonl',None),(str(base/'missing.jsonl'),None),(b['path'],None),(str(moved),str(moved)),(str(moved),)):
                with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                    inspection.inspect_report(path,replacements=replacement)
            moved.write_bytes(source+b' ')
            with self.assertRaises(ValueError): inspection.inspect_report(path,replacements=valid)
            with self.assertRaises(ValueError): inspection.check_live(result)
            moved.write_bytes(source)
            path.write_bytes(raw+b' ')
            with self.assertRaisesRegex(ValueError,'Report changed since selection'):
                inspection.inspect_report(path,replacements=valid,expected_sha256=digest)
            path.write_bytes(raw)
            with self.assertRaises(ScanCancelled): inspection.inspect_report(path,lambda:True,replacements=valid)
            self.assertEqual(moved.read_bytes(),source); self.assertEqual(path.read_bytes(),raw)

    def test_native_explicit_relink_both_languages(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); a,b,_,_ = rows(base)
            path = base/'report.json'; reporting.report(comparison.compare(a,b),path)
            other = base/'other.json'; reporting.report(comparison.compare(b,a),other)
            moved = [str(Path(r['path']).rename(base/('moved-'+Path(r['path']).name))) for r in (a,b)]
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
                            wb.window.geometry('800x600'); wb.load(moved[0]); self.root.update()
                            wb.section_buttons['memory'].invoke(); self.root.update()
                            wait=lambda: native.PairComparisonIntegrationTests.wait(self,lambda:wb.worker is None)
                            p=wb.pair_report_review
                            old=(wb.index,wb.segments,wb.cursors[:],wb.active_jump,wb.display_profile(),wb.current_view().lo,wb.current_view().hi)
                            def open_report(report):
                                with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(report)):
                                    p.open_button.invoke(); wait()
                            def choose(role,source):
                                with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=source):
                                    p.source_buttons[role].invoke()
                            self.assertIn('disabled',str(p.verify_button['state']))
                            open_report(path); self.assertIsNone(p.result)
                            self.assertIn(hashlib.sha256(original[path]).hexdigest(),p.selected_report.get())
                            choose(0,moved[0]); choose(1,moved[1]); self.assertIsNone(p.result)
                            self.assertIn('Bekliyor' if lang=='TR' else 'Pending',p.source_entries[0].get())
                            p.verify_button.invoke(); wait()
                            self.assertEqual(p.result['comparison']['delta_us'],-1000)
                            self.assertIn(a['path'],p.entries[1].get()); self.assertIn(moved[0],p.source_entries[0].get())
                            self.assertIn('Doğrulandı' if lang=='TR' else 'Verified',p.source_entries[0].get())
                            previous=p.result; choose(0,''); self.assertIs(p.result,previous)
                            choose(1,moved[0]); p.verify_button.invoke(); wait(); self.assertIsNone(p.result)
                            self.assertTrue(all(not e.get() for e in p.entries))
                            choose(1,moved[1]); p.verify_button.invoke(); wait(); self.assertIsNotNone(p.result)
                            entered=threading.Event(); real_compare=comparison.compare
                            def controlled(ref,target,stop):
                                entered.set()
                                if not wb.stop.wait(3): raise RuntimeError('Cancellation fixture timeout')
                                return real_compare(ref,target,stop)
                            with patch.object(comparison,'compare',side_effect=controlled):
                                p.verify_button.invoke(); native.PairComparisonIntegrationTests.wait(self,entered.is_set)
                                self.assertTrue(all('disabled' in str(w['state']) for w in (*p.source_buttons,p.reset_button,p.verify_button)))
                                wb.stop.set(); wait()
                            self.assertIsNone(p.result)
                            p.verify_button.invoke(); wait(); self.assertIsNotNone(p.result)
                            open_report(other); self.assertEqual(p.replacements,[None,None]); self.assertIsNone(p.result)
                            choose(0,moved[1]); choose(1,moved[0]); p.verify_button.invoke(); wait()
                            self.assertEqual(p.result['comparison']['delta_us'],1000)
                            p.reset_button.invoke(); self.assertIsNone(p.result); self.assertEqual(p.replacements,[None,None])
                            p.clear_button.invoke(); self.assertIsNone(p.selection); self.assertFalse(p.selected_report.get())
                            self.assertEqual(wb.bookmarks,[]); self.assertEqual(wb.review_policies,{})
                            self.assertEqual((wb.index,wb.segments,wb.cursors,wb.active_jump,wb.display_profile(),wb.current_view().lo,wb.current_view().hi),old)
                            self.assertGreaterEqual(wb.canvas.winfo_height(),150)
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
