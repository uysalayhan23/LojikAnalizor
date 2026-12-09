"""R23 targeted evidence publication and real LA05 memory workflow."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import threading
import tkinter as tk
import unittest
from unittest.mock import patch
import gui_la05
import wave_pair_compare as comparison
import wave_pair_report as reporting
import wave_service as service
from pulse_search import ScanCancelled
from test_wave_pair_compare import rows
import test_wave_pair_compare_integration as native


class ReportTests(unittest.TestCase):
    def test_exact_evidence_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); a,b,c,d = rows(base)
            a = service.annotate(a,'Çıkış','=not a formula')
            for i,(ref,target,delta) in enumerate(((a,b,-1000),(b,a,1000),(a,d,None))):
                snapshot = comparison.compare(ref,target); path = base/f'{i}.json'
                name,digest = reporting.report(snapshot,path)
                raw = path.read_bytes(); data = json.loads(raw)
                self.assertEqual((name,digest),(str(path),hashlib.sha256(raw).hexdigest()))
                self.assertEqual(data['schema'],reporting.SCHEMA)
                self.assertEqual((data['comparable'],data['delta_us']),(delta is not None,delta))
                for key,row in (('reference',ref),('candidate',target)):
                    e = data[key]
                    self.assertEqual((e['source_path'],e['source_sha256'],e['nominal_us'],e['page_1based']), (row['path'],row['sha256'],row['us'],row['page']+1))
                    self.assertEqual((e['a_tick'],e['b_tick'],e['a_channel_1based'],e['b_channel_1based']), (row['a'],row['b'],row['ca']+1,row['cb']+1))
                    self.assertEqual(e['note'],row.get('note',''))
                with self.assertRaises(FileExistsError): reporting.report(snapshot,path)
                self.assertEqual(path.read_bytes(),raw)
                with self.assertRaises(ValueError): service.read(path)
            self.assertEqual(a['sha256'],b['sha256']); self.assertNotEqual(a['path'],b['path'])

    def test_fail_closed_and_publication_race(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); a,b,_,_ = rows(base); snap = comparison.compare(a,b)
            dest = base/'report.json'; source = Path(a['path']); original = source.read_bytes()
            with self.assertRaises(ValueError): reporting.report(dict(snap,delta_us=0),dest)
            with self.assertRaises(ScanCancelled): reporting.report(snap,dest,lambda:True)
            source.write_bytes(original+b' ')
            with self.assertRaises(ValueError): reporting.report(snap,dest)
            source.write_bytes(original)
            real = reporting.fingerprint; n = 0
            def change(index, stop):
                nonlocal n
                digest = real(index,stop); n += 1
                if n==2: source.write_bytes(original+b' ')
                return digest
            with patch.object(reporting,'fingerprint',side_effect=change):
                with self.assertRaises(ValueError): reporting.report(snap,dest)
            source.write_bytes(original)
            self.assertFalse(dest.exists())
            real_link = os.link
            def conflict(src,dst):
                Path(dst).write_bytes(b'existing'); real_link(src,dst)
            with patch.object(reporting.os,'link',side_effect=conflict):
                with self.assertRaises(FileExistsError): reporting.report(snap,dest)
            self.assertEqual(dest.read_bytes(),b'existing')
            self.assertFalse(list(base.glob('*.partial')))

    def test_native_report_both_languages(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); observations = rows(base); a,b,_,d = observations
            saved = base/'memory.json'; service.export(observations,saved)
            original = {Path(r['path']):Path(r['path']).read_bytes() for r in observations}
            self.root = tk.Tk(); app = gui_la05.LA05App(self.root); callbacks = []
            self.root.report_callback_exception = lambda *args: callbacks.append(args[1])
            try:
                for lang in ('TR','EN'):
                    app.lang.set(lang); app.rebuild(); self.root.update()
                    errors = []; real = gui_la05.ProtocolWorkbench
                    def factory(*args):
                        wb = real(*args); wb.window.after(60,lambda:exercise(wb)); return wb
                    def exercise(wb):
                        try:
                            idle = lambda: native.PairComparisonIntegrationTests.wait(self,lambda:wb.worker is None)
                            wb.window.geometry('800x600'); wb.load(a['path']); self.root.update()
                            wb.section_buttons['memory'].invoke(); self.root.update()
                            with patch('wave_bookmark_gui.filedialog.askopenfilename',return_value=str(saved)):
                                wb.bookmark_buttons['import'].invoke(); idle()
                            panel = wb.pair_compare
                            self.assertIn('disabled',str(panel.report_button['state']))
                            for w,i in zip(panel.choices,(0,1)):
                                w.current(i); w.event_generate('<<ComboboxSelected>>')
                            panel.run.invoke(); idle()
                            before = (wb.index,wb.segments,wb.cursors[:],wb.active_jump,wb.display_profile(),wb.current_view().lo,wb.current_view().hi)
                            def export(path):
                                with patch('wave_pair_compare_gui.filedialog.asksaveasfilename',return_value=str(path)):
                                    panel.report_button.invoke(); idle()
                            dest = base/(lang+'.json'); export(dest)
                            raw = dest.read_bytes(); self.assertEqual(json.loads(raw)['delta_us'],-1000)
                            self.assertIn(hashlib.sha256(raw).hexdigest(),wb.status['text'])
                            export(dest); self.assertEqual(dest.read_bytes(),raw); self.assertIsNone(panel.result)
                            panel.choices[1].current(3); panel.choices[1].event_generate('<<ComboboxSelected>>')
                            panel.run.invoke(); idle(); other = base/(lang+'-different.json'); export(other)
                            self.assertIsNone(json.loads(other.read_bytes())['delta_us'])
                            entered = threading.Event(); real_fp = reporting.fingerprint
                            def controlled(index,stop):
                                entered.set()
                                if not wb.stop.wait(3): raise RuntimeError('Cancellation fixture timeout')
                                return real_fp(index,stop)
                            cancelled = base/(lang+'-cancel.json')
                            with patch.object(reporting,'fingerprint',side_effect=controlled), patch('wave_pair_compare_gui.filedialog.asksaveasfilename',return_value=str(cancelled)):
                                panel.report_button.invoke(); native.PairComparisonIntegrationTests.wait(self,entered.is_set)
                                self.assertIn('disabled',str(panel.report_button['state']))
                                wb.stop.set(); idle()
                            self.assertFalse(cancelled.exists()); self.assertIsNone(panel.result)
                            panel.run.invoke(); idle(); source = Path(a['path']); source.write_bytes(original[source]+b' ')
                            try:
                                stale = base/(lang+'-stale.json'); export(stale)
                                self.assertFalse(stale.exists()); self.assertIsNone(panel.result)
                            finally: source.write_bytes(original[source])
                            self.assertEqual((wb.index,wb.segments,wb.cursors,wb.active_jump,wb.display_profile(),wb.current_view().lo,wb.current_view().hi),before)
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
                app.close(); native.PairComparisonIntegrationTests.wait(self,lambda:not native.PairComparisonIntegrationTests.exists(self))


if __name__ == '__main__': unittest.main()
