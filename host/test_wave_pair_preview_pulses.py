"""R33 complete recorded pulses, gap exclusion, and native readout."""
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


class PulseTests(unittest.TestCase):
    def test_complete_pulses_and_extrema(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder); a,b,c,d=rows(base)
            def model(name,ref,target):
                path=base/name; reporting.report(comparison.compare(ref,target),path)
                return inspection.inspect_report(path)['preview']
            full=model('full.json',a,b); original=repr(full)
            result=preview.inspect_pulses(full,-650,350)
            def counts(panel):
                return tuple((ch['high_pulses']['count'],ch['low_pulses']['count']) for ch in panel['channels'])
            self.assertEqual(counts(result['panels'][0]),((0,0),(0,0)))
            self.assertEqual(counts(result['panels'][1]),((0,1),(0,1)))
            self.assertEqual(result['panels'][1]['channels'][0]['low_pulses']['shortest'],(10,14,400))
            self.assertEqual(result['panels'][1]['channels'][1]['low_pulses']['longest'],(10,17,700))
            self.assertEqual(result['panels'][0]['channels'][0]['high_pulses']['shortest'],None)
            reverse=preview.inspect_pulses(full,350,-650)
            self.assertEqual(reverse['signed_us'],-1000)
            self.assertEqual([p['channels'] for p in reverse['panels']],[p['channels'] for p in result['panels']])
            self.assertEqual(counts(preview.inspect_pulses(full,-1000,-400)['panels'][1]),((0,0),(0,0)))
            left=preview.inspect_pulses(full,-1000,-399)['panels'][1]
            self.assertEqual(left['channels'][0]['high_pulses']['pulses'],((4,10,600),))
            self.assertEqual(left['channels'][1]['high_pulses']['pulses'],((7,10,300),))
            self.assertEqual(counts(preview.inspect_pulses(full,0,0)['panels'][1]),((0,0),(0,0)))
            index=SessionIndex(a['path']); same=memory.capture(index,0,index.page(0),4,10,0,0,1,0)
            unique=preview.inspect_pulses(model('same.json',same,c),0,700)
            self.assertFalse(unique['comparable']); self.assertEqual(len(unique['panels'][0]['channels']),1)
            self.assertEqual(unique['panels'][0]['channels'][0]['roles'],'AB')
            self.assertEqual(unique['panels'][0]['channels'][0]['high_pulses']['pulses'],((4,10,600),))
            path=base/'varied.jsonl'
            events=[Event(BASE,1,0),Event(CHANGE,4,1),Event(HEART,5,1),Event(CHANGE,6,0),Event(CHANGE,9,1),Event(CHANGE,14,0),Event(CHANGE,17,1),Event(CHANGE,19,0),Event(CHANGE,21,128),Event(STOP,25,128)]
            path.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA04',period_us=100)]+[dict(event_row(e),sequence=i) for i,e in enumerate(events)]))+'\n')
            index=SessionIndex(path); varied=memory.capture(index,0,index.page(0),4,21,0,7,1,1)
            stats=preview.inspect_pulses(model('varied-report.json',varied,b),0,1900)['panels'][0]['channels'][0]
            self.assertEqual(stats['high_pulses']['pulses'],((4,6,200),(9,14,500),(17,19,200)))
            self.assertEqual(stats['high_pulses']['shortest'],(4,6,200)); self.assertEqual(stats['high_pulses']['longest'],(9,14,500))
            self.assertEqual(stats['low_pulses']['pulses'],((6,9,300),(14,17,300)))
            for bad in (True,0.5,full['hi'],full['lo']-1):
                with self.assertRaises(ValueError): preview.inspect_pulses(full,0,bad)
            self.assertEqual(repr(full),original)

    def test_gap_lost_and_page_exclusion(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder); a,b,c,_=rows(base)
            def model(name,ref,target):
                path=base/name; reporting.report(comparison.compare(ref,target),path)
                return inspection.inspect_report(path)['preview']
            full=model('full.json',a,b)
            # Synthetic gap fixture: the two recorded edges exist, but coverage between them is missing.
            panel=full['panels'][1]; runs=[]
            for l,r,state in panel['runs']:
                if l < -200 and r > -100:
                    runs.extend(((l,-200,state),(-100,r,state)))
                else: runs.append((l,r,state))
            gap_model=dict(full,panels=(full['panels'][0],dict(panel,runs=tuple(runs),gaps=((-200,-100),))))
            gap=preview.inspect_pulses(gap_model,-650,350)['panels'][1]
            self.assertEqual(gap['missing_us'],100); self.assertFalse(gap['continuous'])
            self.assertEqual([ch['low_pulses']['count'] for ch in gap['channels']],[0,0])
            path=base/'lost.jsonl'
            events=[Event(BASE,1,0),Event(CHANGE,4,1),Event(CHANGE,7,129),Event(CHANGE,10,0),Event(LOST,13,255)]
            path.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA04',period_us=100)]+[dict(event_row(e),sequence=i) for i,e in enumerate(events)]))+'\n')
            index=SessionIndex(path); lost=memory.capture(index,0,index.page(0),4,7,0,7,1,1)
            terminal=preview.inspect_pulses(model('lost-report.json',lost,c),0,1000)['panels'][0]
            self.assertEqual(terminal['lost_us'],400)
            self.assertEqual([ch['high_pulses']['count'] for ch in terminal['channels']],[0,0])
            path=base/'blocks.jsonl'
            blocks=(bytes([255])*1024,bytes([0])*4+bytes([1])*3+bytes([129])*3+bytes([0])*1014)
            path.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA02')]+[dict(type='frame',nominal_period_us=100,samples_hex=x.hex()) for x in blocks]))+'\n')
            index=SessionIndex(path); row=memory.capture(index,1,index.page(1),4,7,0,7,1,1)
            block=preview.inspect_pulses(model('blocks-report.json',row,c),-300,700)['panels'][0]
            self.assertEqual(block['channels'][0]['high_pulses']['pulses'],((4,10,600),))
            self.assertEqual(block['channels'][1]['high_pulses']['pulses'],((7,10,300),))
            self.assertEqual([ch['low_pulses']['count'] for ch in block['channels']],[0,0])

    def test_native_pulse_readout_both_languages(self):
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
                            before=state(); self.assertFalse(p.pulse_detail.winfo_manager())
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(path)): p.open_button.invoke(); wait()
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=moved): p.source_buttons[1].invoke()
                            p.verify_button.invoke(); wait(); self.root.update()
                            p.set_cursor(-650); self.assertFalse(p.pulse_detail.winfo_manager())
                            p.set_cursor(350,1); label=p.pulse_detail['text']
                            self.assertIn('Ref A CH1',label)
                            self.assertIn('LOW n=1 | min 400 µs (tick 10→14) | max 400 µs (tick 10→14)',label)
                            self.assertIn('LOW n=1 | min 700 µs (tick 10→17) | max 700 µs (tick 10→17)',label)
                            self.assertIn('HIGH n=0 | min UNKNOWN | max UNKNOWN',label)
                            self.assertIn('eksik kapsama' if lang=='TR' else 'incomplete coverage',label)
                            self.assertIn('tam kapsama' if lang=='TR' else 'full coverage',label)
                            p.preview_buttons['in'].invoke(); p.preview_buttons['left'].invoke(); self.root.update()
                            self.assertEqual(p.pulse_detail['text'],label); p.preview_buttons['fit'].invoke()
                            p.set_cursor(-650,1); self.assertEqual(p.pulse_detail['text'].count('n=0 | min UNKNOWN | max UNKNOWN'),8)
                            p.set_cursor(-900); p.set_cursor(-800,1); self.assertIn('UNKNOWN',p.pulse_detail['text'])
                            p.set_cursor(-650); p.set_cursor(350,1); self.assertEqual(state(),before)
                            with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True): p.navigation_buttons[1].invoke(); wait()
                            self.assertEqual(p.pulse_detail['text'],label); self.assertEqual(str(wb.index.path),moved)
                            p.set_cursor(None,1); self.assertFalse(p.pulse_detail.winfo_manager()); self.assertFalse(p.pulse_detail['text'])
                            p.set_cursor(350,1); source=Path(a['path']); source.write_bytes(original[source]+b' ')
                            try:
                                p.set_cursor(300,1); self.assertIsNone(p.result); self.assertFalse(p.pulse_detail.winfo_manager()); self.assertFalse(p.pulse_detail['text'])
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
