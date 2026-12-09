"""R32 recorded edges in the selected half-open interval, native readout."""
import json
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch
from event_core import Event, BASE, CHANGE, HEART, LOST, event_row
from session_index import SessionIndex
import gui_la05
import wave_bookmarks as memory
import wave_pair_compare as comparison
import wave_pair_report as reporting
import wave_pair_report_review as inspection
import wave_pair_preview as preview
from test_wave_pair_compare import rows
import test_wave_pair_compare_integration as native


class ObservedEdgeTests(unittest.TestCase):
    def test_real_edges_half_open_and_lost(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder); a,b,c,d=rows(base)
            def model(name, ref, target):
                path=base/name; reporting.report(comparison.compare(ref,target),path)
                return inspection.inspect_report(path)['preview']
            full=model('full.json',a,b); original=repr(full)
            result=preview.inspect_edges(full,-650,350)
            def summary(p):
                return tuple((ch['rising'],ch['falling'],ch['first_edge'],ch['last_edge']) for ch in p['channels'])
            self.assertEqual(summary(result['panels'][0]),((1,0,(4,0,1),(4,0,1)),(1,0,(7,300,1),(7,300,1))))
            self.assertEqual(summary(result['panels'][1]),((1,1,(10,-400,0),(14,0,1)),(1,1,(10,-400,0),(17,300,1))))
            reverse=preview.inspect_edges(full,350,-650)
            self.assertEqual(reverse['signed_us'],-1000); self.assertEqual([summary(p) for p in reverse['panels']],[summary(p) for p in result['panels']])
            self.assertFalse(result['panels'][0]['continuous']); self.assertTrue(result['panels'][1]['continuous'])
            # Left fit boundary is a true recorded edge; right endpoint excluded.
            boundary=preview.inspect_edges(full,-1000,-700)['panels'][1]
            self.assertEqual(summary(boundary),((1,0,(4,-1000,1),(4,-1000,1)),(0,0,None,None)))
            self.assertEqual(summary(preview.inspect_edges(full,0,0)['panels'][0]),((0,0,None,None),(0,0,None,None)))
            index=SessionIndex(a['path']); same=memory.capture(index,0,index.page(0),4,10,0,0,1,0)
            unique=preview.inspect_edges(model('same.json',same,b),0,350)
            self.assertFalse(unique['comparable']); self.assertEqual(len(unique['panels'][0]['channels']),1)
            self.assertEqual(unique['panels'][0]['channels'][0]['roles'],'AB')
            path=base/'lost.jsonl'
            events=[Event(BASE,1,0),Event(CHANGE,4,1),Event(CHANGE,7,129),Event(HEART,9,129),Event(CHANGE,10,0),Event(LOST,13,255)]
            path.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA04',period_us=100)]+[dict(event_row(e),sequence=i) for i,e in enumerate(events)]))+'\n')
            index=SessionIndex(path); lost=memory.capture(index,0,index.page(0),4,7,0,7,1,1)
            terminal=model('lost-report.json',lost,c)
            coverage=preview.inspect_edges(terminal,0,1000)['panels'][0]
            self.assertEqual(summary(coverage),((1,0,(4,0,1),(4,0,1)),(1,0,(7,300,1),(7,300,1))))
            self.assertEqual(coverage['lost_us'],400); self.assertFalse(coverage['continuous'])
            self.assertEqual(summary(preview.inspect_edges(terminal,600,1000)['panels'][0]),((0,0,None,None),(0,0,None,None)))
            self.assertFalse(preview.inspect_edges(terminal,0,600)['panels'][0]['continuous'])
            for bad in (True,0.5,full['hi'],full['lo']-1):
                with self.assertRaises(ValueError): preview.inspect_edges(full,0,bad)
            self.assertEqual(repr(full),original)

    def test_independent_la02_blocks_never_bridge(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder); _,b,_,_=rows(base)
            path=base/'blocks.jsonl'
            blocks=(bytes([255])*1024, bytes([0])*4+bytes([1])*3+bytes([129])*1017)
            records=[dict(type='session',version='LA02')]+[dict(type='frame',nominal_period_us=100,samples_hex=x.hex()) for x in blocks]
            path.write_text('\n'.join(map(json.dumps,records))+'\n')
            index=SessionIndex(path)
            ref=memory.capture(index,1,index.page(1),4,7,0,7,1,1)
            report=base/'blocks-report.json'; reporting.report(comparison.compare(ref,b),report)
            model=inspection.inspect_report(report)['preview']
            self.assertEqual(model['panels'][0]['transitions'],((0,4,1,1),(300,7,128,129)))
            first=preview.inspect_edges(model,-400,1)['panels'][0]
            self.assertTrue(first['continuous']); self.assertEqual(first['channels'][0]['rising'],1)
            self.assertEqual(first['channels'][0]['falling'],0); self.assertEqual(first['channels'][1]['falling'],0)
            self.assertEqual(first['channels'][0]['first_edge'],(4,0,1))

    def test_native_edge_readout_both_languages(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder); a,b,_,_=rows(base)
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
                            p=wb.pair_report_review
                            def state(): return (wb.index,wb.segments,wb.cursors[:],wb.active_jump,wb.display_profile(),wb.current_view().lo,wb.current_view().hi)
                            before=state(); self.assertFalse(p.edge_detail.winfo_manager())
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(path)): p.open_button.invoke(); wait()
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=moved): p.source_buttons[1].invoke()
                            p.verify_button.invoke(); wait(); self.root.update()
                            p.set_cursor(-650); self.assertFalse(p.edge_detail.winfo_manager())
                            p.set_cursor(350,1); label=p.edge_detail['text']
                            self.assertIn('Ref A CH1 | ↑ 1 / ↓ 0',label)
                            self.assertIn('↑ tick 4 (+0 µs)',label)
                            self.assertIn('↓ tick 10 (-400 µs)',label)
                            self.assertIn('↑ tick 17 (+300 µs)',label)
                            self.assertIn('alt sınır (eksik)' if lang=='TR' else 'lower bound (incomplete)',label)
                            self.assertIn('tam kapsama' if lang=='TR' else 'full coverage',label)
                            p.preview_buttons['in'].invoke(); p.preview_buttons['left'].invoke(); self.root.update()
                            self.assertEqual(p.edge_detail['text'],label); p.preview_buttons['fit'].invoke()
                            p.set_cursor(-650,1); self.assertEqual(p.edge_detail['text'].count('↑ 0 / ↓ 0'),4)
                            p.set_cursor(-900); p.set_cursor(-800,1); self.assertIn('UNKNOWN',p.edge_detail['text'])
                            p.set_cursor(-650); p.set_cursor(350,1); self.assertEqual(state(),before)
                            with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True): p.navigation_buttons[1].invoke(); wait()
                            self.assertEqual(p.edge_detail['text'],label); self.assertEqual(str(wb.index.path),moved)
                            p.set_cursor(None,1); self.assertFalse(p.edge_detail.winfo_manager()); self.assertFalse(p.edge_detail['text'])
                            p.set_cursor(350,1); source=Path(a['path']); source.write_bytes(original[source]+b' ')
                            try:
                                p.set_cursor(300,1); self.assertIsNone(p.result); self.assertFalse(p.edge_detail.winfo_manager()); self.assertFalse(p.edge_detail['text'])
                            finally: source.write_bytes(original[source])
                            self.assertGreaterEqual(wb.canvas.winfo_height(),150); self.assertLessEqual(wb.section_view.winfo_height(),200)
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
