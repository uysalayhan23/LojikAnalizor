"""R34 complete rising-to-rising cycles and bounded native ordinal inspection."""
import json
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch
from event_core import Event, BASE, CHANGE, HEART, STOP, LOST, event_row
from session_index import SessionIndex
import gui_la05
import wave_bookmarks as memory
import wave_pair_compare as comparison
import wave_pair_report as reporting
import wave_pair_report_review as inspection
import wave_pair_preview as preview
from test_wave_pair_compare import rows
import test_wave_pair_compare_integration as native


def varied(base, terminal=STOP):
    path=base/'varied.jsonl'
    events=[Event(BASE,1,0),Event(CHANGE,4,1),Event(HEART,5,1),Event(CHANGE,6,0),Event(CHANGE,9,1),Event(CHANGE,14,0),Event(CHANGE,17,1),Event(CHANGE,19,0),Event(CHANGE,21,128),Event(terminal,25,128)]
    path.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA04',period_us=100)]+[dict(event_row(e),sequence=i) for i,e in enumerate(events)]))+'\n')
    index=SessionIndex(path)
    return memory.capture(index,0,index.page(0),4,21,0,7,1,1)


def report_model(path,a,b):
    reporting.report(comparison.compare(a,b),path)
    return inspection.inspect_report(path)['preview']


class CycleTests(unittest.TestCase):
    def test_complete_cycles_extrema_and_bounds(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder); a,b,c,d=rows(base)
            ref=varied(base); model=report_model(base/'r.json',ref,c); original=repr(model)
            v=preview.inspect_cycles(model,0,1900)
            stats=v['panels'][0]['channels'][0]['cycles']
            expected=((4,6,9,200,300,500),(9,14,17,500,300,800))
            self.assertEqual(stats['cycles'],expected)
            self.assertEqual((stats['count'],stats['shortest'],stats['longest']),(2,expected[0],expected[1]))
            self.assertEqual(v['panels'][0]['channels'][1]['cycles'],dict(count=0,cycles=(),shortest=None,longest=None))
            self.assertEqual(preview.inspect_cycles(model,1900,0)['panels'],tuple(dict(p,first=p['second'],second=p['first']) for p in v['panels']))
            for lo,hi,n in ((0,500,0),(0,501,1),(1,1900,1),(500,1300,0),(500,1301,1),(0,0,0)):
                self.assertEqual(preview.inspect_cycles(model,lo,hi)['panels'][0]['channels'][0]['cycles']['count'],n)
            for bad in (True,0.5,model['hi'],model['lo']-1):
                with self.assertRaises(ValueError): preview.inspect_cycles(model,0,bad)
            self.assertEqual(repr(model),original)
            idx=SessionIndex(ref['path']); same=memory.capture(idx,0,idx.page(0),4,17,0,0,1,1)
            single=preview.inspect_cycles(report_model(base/'same.json',same,c),0,1301)
            self.assertFalse(single['comparable']); self.assertEqual(len(single['panels'][0]['channels']),1)
            self.assertEqual(single['panels'][0]['channels'][0]['roles'],'AB')
            self.assertEqual(single['panels'][0]['channels'][0]['cycles']['cycles'],expected)

    def test_gap_lost_and_separate_frames(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder); a,b,c,d=rows(base)
            ref=varied(base); model=report_model(base/'r.json',ref,c)
            panel=model['panels'][0]
            # Inject a gap strictly inside first HIGH; independently complete second cycle survives.
            runs=[]
            for l,r,state in panel['runs']:
                if l<50 and r>150: runs.extend(((l,50,state),(150,r,state)))
                elif l<50<r: runs.append((l,50,state))
                elif l<150<r: runs.append((150,r,state))
                elif r<=50 or l>=150: runs.append((l,r,state))
            gap=dict(model,panels=(dict(panel,runs=tuple(runs),gaps=panel['gaps']+((50,150),)),model['panels'][1]))
            g=preview.inspect_cycles(gap,0,1900)['panels'][0]
            self.assertEqual(g['missing_us'],100); self.assertFalse(g['continuous'])
            self.assertEqual(g['channels'][0]['cycles']['cycles'],((9,14,17,500,300,800),))
            path=base/'lost.jsonl'
            events=[Event(BASE,1,0),Event(CHANGE,4,1),Event(CHANGE,7,129),Event(CHANGE,10,0),Event(CHANGE,14,1),Event(LOST,17,255)]
            path.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA04',period_us=100)]+[dict(event_row(e),sequence=i) for i,e in enumerate(events)]))+'\n')
            idx=SessionIndex(path); lost=memory.capture(idx,0,idx.page(0),4,7,0,7,1,1)
            l=preview.inspect_cycles(report_model(base/'lost.json',lost,c),0,1300)['panels'][0]
            self.assertEqual(l['lost_us'],300); self.assertEqual(l['channels'][0]['cycles']['count'],0)
            path=base/'blocks.jsonl'
            blocks=(bytes([255])*1024,bytes([0])*4+bytes([1])*3+bytes([129])*3+bytes([0])*4+bytes([1])*1010)
            path.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA02')]+[dict(type='frame',nominal_period_us=100,samples_hex=x.hex()) for x in blocks]))+'\n')
            idx=SessionIndex(path); row=memory.capture(idx,1,idx.page(1),4,7,0,7,1,1)
            block=preview.inspect_cycles(report_model(base/'blocks-report.json',row,c),-300,1300)['panels'][0]
            self.assertEqual(block['channels'][0]['cycles']['cycles'],((4,10,14,600,400,1000),))
            self.assertEqual(block['channels'][1]['cycles']['count'],0)

    def test_native_cycle_ordinal_both_languages(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder); _,_,c,_=rows(base); a=varied(base)
            path=base/'report.json'; reporting.report(comparison.compare(a,c),path)
            moved=str(Path(c['path']).rename(base/'moved.jsonl'))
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
                            before=state(); self.assertFalse(p.cycle_detail.winfo_manager())
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(path)): p.open_button.invoke(); wait()
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=moved): p.source_buttons[1].invoke()
                            p.verify_button.invoke(); wait(); self.root.update()
                            p.set_cursor(0); self.assertFalse(p.cycle_tools.winfo_manager())
                            p.set_cursor(1900,1); first=p.cycle_detail['text']
                            self.assertIn('T min 500 µs (tick 4→9) | max 800 µs (tick 9→17)',first)
                            self.assertIn('#1 tick 4→6→9 | HIGH 200 / LOW 300 µs | T 500 µs | HIGH 40.00%',first)
                            self.assertIn('T min UNKNOWN | max UNKNOWN',first)
                            self.assertEqual(p.cycle_position['text'],'1/2')
                            p.cycle_buttons[1].invoke(); second=p.cycle_detail['text']
                            self.assertIn('#2 tick 9→14→17 | HIGH 500 / LOW 300 µs | T 800 µs | HIGH 62.50%',second)
                            self.assertEqual(p.cycle_position['text'],'2/2'); self.assertEqual(str(p.cycle_buttons[1]['state']),'disabled')
                            p.preview_buttons['in'].invoke(); p.preview_buttons['left'].invoke(); self.root.update()
                            self.assertEqual(p.cycle_detail['text'],second); p.preview_buttons['fit'].invoke()
                            self.assertEqual(state(),before)
                            with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True): p.navigation_buttons[1].invoke(); wait()
                            self.assertEqual(p.cycle_detail['text'],second); self.assertEqual(str(wb.index.path),moved)
                            p.cycle_buttons[-1].invoke(); self.assertEqual(p.cycle_detail['text'],first)
                            p.set_cursor(0,1); self.assertEqual(p.cycle_position['text'],'0/0'); self.assertIn('UNKNOWN',p.cycle_detail['text'])
                            p.set_cursor(None,1); self.assertFalse(p.cycle_tools.winfo_manager()); self.assertFalse(p.cycle_detail['text'])
                            p.set_cursor(1900,1); source=Path(a['path']); source.write_bytes(original[source]+b' ')
                            try:
                                p.cycle_buttons[1].invoke(); self.assertIsNone(p.result); self.assertFalse(p.cycle_detail.winfo_manager()); self.assertFalse(p.cycle_detail['text'])
                            finally: source.write_bytes(original[source])
                            self.assertGreaterEqual(wb.canvas.winfo_height(),150); self.assertLessEqual(wb.section_view.winfo_height(),200)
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
