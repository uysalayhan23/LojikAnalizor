"""R22 real LA05 root integration acceptance, no substitute product classes."""
from pathlib import Path
import tempfile
import threading
import time
import tkinter as tk
import unittest
from unittest.mock import patch
import gui_la05
import wave_service as service
import diagnostic_jump
from wave_display_profile import DisplayProfile
from test_wave_pair_compare import rows


class PairComparisonIntegrationTests(unittest.TestCase):
    def wait(self, condition):
        deadline = time.monotonic() + 8
        while not condition():
            if time.monotonic() >= deadline: self.fail('Native UI timeout')
            self.root.update(); time.sleep(.01)
        try: self.root.update()
        except tk.TclError: pass

    def exists(self):
        try: return bool(self.root.winfo_exists())
        except tk.TclError: return False

    def test_real_native_two_saved_pairs(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); observations = rows(base); a,b,c,d = observations
            original = {Path(r['path']):Path(r['path']).read_bytes() for r in observations}
            saved = base/'memory.json'; service.export(observations,saved)
            self.root = tk.Tk(); app = gui_la05.LA05App(self.root); callbacks = []
            self.root.report_callback_exception = lambda *args:callbacks.append(args[1])
            try:
                for lang in ('TR','EN'):
                    app.lang.set(lang); app.rebuild(); self.root.update()
                    errors = []; real = gui_la05.ProtocolWorkbench
                    def factory(*args):
                        wb = real(*args); wb.window.after(60,lambda:exercise(wb)); return wb
                    def exercise(wb):
                        try:
                            def idle(): self.wait(lambda:wb.worker is None)
                            def select(w,i): w.current(i); w.event_generate('<<ComboboxSelected>>'); self.root.update()
                            wb.window.geometry('800x600'); wb.load(a['path']); self.root.update()
                            j=diagnostic_jump.Jump(a['path'],a['sha256'],0,4,255,1,1,1,'first')
                            wb.stage_jump(j); wb.jump_apply.invoke(); idle()
                            profile=DisplayProfile(('Saat','','','','','','','Çıkış'),(True,False,False,False,False,False,False,False))
                            wb.apply_display_profile(profile); wb.wave_buttons['in'].invoke()
                            v=wb.current_view(); before=(wb.index,wb.segments,wb.cursors[:],v.lo,v.hi,wb.active_jump)
                            wb.section_buttons['memory'].invoke(); self.root.update()
                            with patch('wave_bookmark_gui.filedialog.askopenfilename',return_value=str(saved)):
                                wb.bookmark_buttons['import'].invoke(); idle()
                            self.assertEqual(wb.bookmarks,observations); panel=wb.pair_compare
                            self.assertIn('disabled',str(panel.run['state']))
                            select(panel.choices[0],0); select(panel.choices[1],1)
                            panel.run.invoke(); idle(); self.assertEqual(panel.result['delta_us'],-1000)
                            self.assertIn('-1000 µs',panel.detail['text'])
                            for identity,r in zip(panel.identities,(a,b)):
                                self.assertIn(r['path'],identity.get()); self.assertIn(r['sha256'],identity.get())
                            self.assertEqual((wb.index,wb.segments,wb.cursors,v.lo,v.hi,wb.active_jump),before)
                            self.assertEqual(wb.display_profile(),profile); self.assertEqual(wb.review_policies,{})
                            self.assertGreaterEqual(wb.canvas.winfo_height(),150)
                            with patch('wave_bookmark_gui.messagebox.askyesno',return_value=False): panel.open_buttons[1].invoke()
                            self.assertEqual(Path(wb.index.path),Path(a['path'])); self.assertEqual(wb.active_jump,j)
                            with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True): panel.open_buttons[1].invoke(); idle()
                            self.assertEqual(Path(wb.index.path),Path(b['path'])); self.assertEqual(wb.cursors,[14,7])
                            self.assertEqual(wb.bookmark_selection(),b); self.assertIsNone(wb.active_jump)
                            self.assertEqual(wb.display_profile(),profile)
                            select(panel.choices[1],3); self.assertIsNone(panel.result)
                            panel.run.invoke(); idle(); self.assertFalse(panel.result['comparable']); self.assertIsNone(panel.result['delta_us'])
                            select(panel.choices[1],2); panel.run.invoke(); idle(); self.assertEqual(panel.result['delta_us'],1000)
                            current=(wb.index,wb.segments,wb.cursors[:]); path=Path(a['path']); path.write_bytes(original[path]+b' ')
                            try:
                                panel.open_buttons[0].invoke(); self.assertIsNone(panel.result)
                                self.assertEqual((wb.index,wb.segments,wb.cursors),current)
                                panel.run.invoke(); idle(); self.assertIsNone(panel.result)
                            finally: path.write_bytes(original[path])
                            self.assertEqual(wb.bookmarks,observations); self.assertEqual(wb.review_policies,{})
                            self.assertEqual({p:p.read_bytes() for p in original},original)
                            self.assertFalse(callbacks,callbacks)
                        except BaseException as exc: errors.append(exc)
                        finally: wb.close()
                    with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):
                        self.root.nametowidget(self.root.cget('menu')).invoke(1)
                    if errors: raise errors[0]
                    self.assertIsNone(self.root.grab_current()); self.assertFalse(callbacks,callbacks)
            finally:
                app.close(); self.wait(lambda:not self.exists())


    def test_native_bounded_memory_layout_and_cancel(self):
        # New R22 panel extends the R19 memory section, not the root window.
        import wave_pair_compare as comparison
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); observations = rows(base)
            saved = base/'memory.json'; service.export(observations, saved)
            self.root = tk.Tk(); app = gui_la05.LA05App(self.root); callbacks = []
            self.root.report_callback_exception = lambda *args: callbacks.append(args[1])
            try:
                for lang in ('TR', 'EN'):
                    app.lang.set(lang); app.rebuild(); self.root.update()
                    errors = []; real = gui_la05.ProtocolWorkbench
                    def factory(*args):
                        wb = real(*args); wb.window.after(60, lambda: exercise(wb)); return wb
                    def exercise(wb):
                        try:
                            wb.load(observations[0]['path']); self.root.update()
                            wb.section_buttons['memory'].invoke(); self.root.update()
                            with patch('wave_bookmark_gui.filedialog.askopenfilename', return_value=str(saved)):
                                wb.bookmark_buttons['import'].invoke(); self.wait(lambda: wb.worker is None)
                            panel = wb.pair_compare
                            for w, i in zip(panel.choices, (0, 1)):
                                w.current(i); w.event_generate('<<ComboboxSelected>>')
                            panel.run.invoke(); self.wait(lambda: wb.worker is None)
                            snapshot = panel.result; self.assertEqual(snapshot['delta_us'], -1000)
                            for width, height in ((800, 600), (1024, 720)):
                                wb.window.geometry(f'{width}x{height}'); self.root.update()
                                wb.section_view.yview_moveto(1); self.root.update()
                                self.assertAlmostEqual(wb.section_view.yview()[1], 1)
                                self.assertGreaterEqual(wb.canvas.winfo_height(), 150)
                                self.assertLessEqual(wb.section_view.winfo_height(), min(200, height//3))
                                self.assertTrue(panel.detail.winfo_ismapped())
                                bottom = wb.section_view.winfo_rooty()+wb.section_view.winfo_height()
                                self.assertLessEqual(panel.detail.winfo_rooty()+panel.detail.winfo_height(), bottom+2)
                                for key in ('edges','review','evidence','diagnostics','memory'):
                                    wb.section_buttons[key].invoke(); self.root.update()
                                    self.assertEqual(wb.section_active, key)
                                    self.assertGreaterEqual(wb.canvas.winfo_height(), 150)
                                    self.assertEqual(sum(f.winfo_ismapped() for f in wb.section_frames.values()), 1)
                                self.assertIs(panel.result, snapshot)
                                self.assertEqual(panel.selected(), tuple(observations[:2]))
                            # Synchronize inside the real comparison worker, then cancel.
                            old = (wb.index, wb.segments, wb.cursors[:], wb.active_jump)
                            entered = threading.Event(); real_fp = comparison.fingerprint
                            def controlled(index, cancelled):
                                entered.set()
                                if not wb.stop.wait(3): raise RuntimeError('Cancellation fixture timeout')
                                return real_fp(index, cancelled)
                            with patch.object(comparison, 'fingerprint', side_effect=controlled):
                                panel.run.invoke(); self.wait(entered.is_set)
                                self.assertIn('disabled', str(panel.run['state']))
                                self.assertTrue(all('disabled' in str(w['state']) for w in panel.choices))
                                wb.stop.set(); self.wait(lambda: wb.worker is None)
                            self.assertIsNone(panel.result)
                            self.assertIn('İptal' if lang=='TR' else 'Cancelled', wb.status['text'])
                            self.assertEqual((wb.index, wb.segments, wb.cursors, wb.active_jump), old)
                            self.assertTrue(all('disabled' in str(w['state']) for w in panel.open_buttons))
                            self.assertEqual(wb.bookmarks, observations)
                            self.assertFalse(callbacks, callbacks)
                        except BaseException as exc: errors.append(exc)
                        finally: wb.close()
                    with patch.object(gui_la05, 'ProtocolWorkbench', side_effect=factory):
                        self.root.nametowidget(self.root.cget('menu')).invoke(1)
                    if errors: raise errors[0]
                    self.assertIsNone(self.root.grab_current()); self.assertFalse(callbacks, callbacks)
            finally:
                app.close(); self.wait(lambda: not self.exists())


if __name__=='__main__': unittest.main()
