"""R26 source-verified navigation from an inspected report, without memory import."""
from pathlib import Path
import tempfile
import threading
import tkinter as tk
import unittest
from unittest.mock import patch
import gui_la05
import diagnostic_jump
from wave_display_profile import DisplayProfile
import wave_pair_compare as comparison
import wave_pair_report as reporting
import wave_pair_report_review as inspection
from pulse_search import ScanCancelled
from test_wave_pair_compare import rows
import test_wave_pair_compare_integration as native


class ReportNavigationTests(unittest.TestCase):
    def test_reverified_navigation_and_stale_non_target(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); a,b,_,d = rows(base)
            path = base/'report.json'; reporting.report(comparison.compare(a,b),path)
            moved = Path(b['path']).rename(base/'moved.jsonl')
            result = inspection.inspect_report(path,replacements=(None,str(moved)))
            for role, row in enumerate((a,dict(b,path=str(moved)))):
                fresh,i,index,segments = inspection.prepare_navigation(result,role)
                self.assertEqual(i,role); self.assertEqual(fresh['comparison']['rows'][role],row)
                self.assertEqual(str(index.path),row['path']); self.assertEqual(segments,index.page(row['page']))
                self.assertEqual(fresh['original_rows'],(a,b)); self.assertEqual(fresh['sha256'],result['sha256'])
            raw = moved.read_bytes(); moved.write_bytes(raw+b' ')
            with self.assertRaises(ValueError): inspection.prepare_navigation(result,0)
            moved.write_bytes(raw)
            report_raw = path.read_bytes(); path.write_bytes(report_raw+b' ')
            with self.assertRaises(ValueError): inspection.prepare_navigation(result,1)
            path.write_bytes(report_raw)
            with self.assertRaises(ScanCancelled): inspection.prepare_navigation(result,1,lambda:True)
            with self.assertRaises(ValueError): inspection.prepare_navigation(result,True)
            unlike = base/'unlike.json'
            # Restore the original candidate path for producing a different-group report.
            moved.rename(Path(b['path'])); reporting.report(comparison.compare(a,d),unlike)
            fresh,role,index,segments = inspection.prepare_navigation(inspection.inspect_report(unlike),1)
            self.assertIsNone(fresh['comparison']['delta_us']); self.assertEqual(fresh['comparison']['rows'][role],d)

    def test_native_report_navigation_both_languages(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); a,b,_,_ = rows(base)
            path = base/'report.json'; reporting.report(comparison.compare(a,b),path)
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
                            wb.apply_display_profile(profile)
                            p=wb.pair_report_review
                            def state():
                                return (wb.index,wb.segments,wb.cursors[:],wb.active_jump,wb.display_profile(),wb.current_view().lo,wb.current_view().hi)
                            self.assertTrue(all('disabled' in str(x['state']) for x in p.navigation_buttons))
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(path)):
                                p.open_button.invoke(); wait()
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=moved): p.source_buttons[1].invoke()
                            p.verify_button.invoke(); wait(); self.assertIsNotNone(p.result)
                            with patch('wave_bookmark_gui.messagebox.askyesno',return_value=False) as confirm:
                                p.navigation_buttons[0].invoke(); wait(); confirm.assert_not_called()
                            self.assertEqual(wb.cursors,[4,7]); self.assertEqual(wb.active_jump,jump)
                            self.assertEqual(wb.display_profile(),profile)
                            before=state(); snapshot=p.result
                            with patch('wave_bookmark_gui.messagebox.askyesno',return_value=False) as confirm:
                                p.navigation_buttons[1].invoke(); confirm.assert_called_once()
                            self.assertEqual(state(),before); self.assertIs(p.result,snapshot)
                            entered=threading.Event(); actual=inspection.prepare_navigation
                            def controlled(result,role,stop):
                                entered.set()
                                if not wb.stop.wait(3): raise RuntimeError('Cancellation fixture timeout')
                                return actual(result,role,stop)
                            with patch.object(inspection,'prepare_navigation',side_effect=controlled), patch('wave_bookmark_gui.messagebox.askyesno',return_value=True):
                                p.navigation_buttons[1].invoke(); native.PairComparisonIntegrationTests.wait(self,entered.is_set)
                                self.assertTrue(all('disabled' in str(x['state']) for x in p.navigation_buttons))
                                wb.stop.set(); wait()
                            self.assertEqual(state(),before); self.assertIsNone(p.result)
                            p.verify_button.invoke(); wait()
                            with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True): p.navigation_buttons[1].invoke(); wait()
                            self.assertEqual(str(wb.index.path),moved); self.assertEqual(wb.cursors,[14,7]); self.assertEqual(wb.page_no,0)
                            self.assertEqual([x.current() for x in wb.pair_channels],[0,7]); self.assertEqual([x.current() for x in wb.pair_polarities],[1,1])
                            self.assertIsNone(wb.active_jump); self.assertEqual(wb.display_profile(),profile)
                            self.assertEqual(p.result['original_rows'],(a,b)); self.assertEqual(p.result['effective_paths'][1],moved)
                            before=state(); Path(a['path']).write_bytes(original[Path(a['path'])]+b' ')
                            try:
                                p.navigation_buttons[1].invoke(); wait(); self.assertIsNone(p.result); self.assertEqual(state(),before)
                            finally: Path(a['path']).write_bytes(original[Path(a['path'])])
                            p.verify_button.invoke(); wait()
                            path.write_bytes(original[path]+b' ')
                            try:
                                with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True): p.navigation_buttons[0].invoke(); wait()
                                self.assertIsNone(p.result); self.assertEqual(state(),before)
                            finally: path.write_bytes(original[path])
                            p.verify_button.invoke(); wait()
                            # Change the non-target source after the worker returns but before UI installation.
                            real_prepare=inspection.prepare_navigation
                            def late_change(*args):
                                value=real_prepare(*args); Path(moved).write_bytes(original[Path(moved)]+b' '); return value
                            try:
                                with patch.object(inspection,'prepare_navigation',side_effect=late_change), patch('wave_bookmark_gui.messagebox.askyesno',return_value=True):
                                    p.navigation_buttons[0].invoke(); wait()
                                self.assertIsNone(p.result); self.assertEqual(state(),before)
                            finally: Path(moved).write_bytes(original[Path(moved)])
                            self.assertEqual(wb.bookmarks,[]); self.assertEqual(wb.review_policies,{})
                            self.assertEqual({f:f.read_bytes() for f in original},original)
                            self.assertGreaterEqual(wb.canvas.winfo_height(),150); self.assertFalse(callbacks,callbacks)
                        except BaseException as exc: errors.append(exc)
                        finally: wb.close()
                    with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):
                        self.root.nametowidget(self.root.cget('menu')).invoke(1)
                    if errors: raise errors[0]
                    self.assertIsNone(self.root.grab_current()); self.assertFalse(callbacks,callbacks)
            finally:
                app.close(); native.PairComparisonIntegrationTests.wait(self,lambda:not native.PairComparisonIntegrationTests.exists(self))


if __name__ == '__main__': unittest.main()
