"""Focused acceptance of P3 pattern/response evidence and the actual LA05 panel."""
import json
import os
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
import gui_la05
from diagnostic_jump import prepare
from industrial_timing import scan, location
from pulse_search import ScanCancelled
from session_index import SessionIndex
from test_wave_pair_focus_report import write_events


def fixture(path):
    events=[(i,128*((i-1)%2)) for i in range(1,131)]
    events.extend((150+t,s) for t,s in [(1,0),(4,3),(8,7),(9,0),(12,3),(17,7),(18,0),(20,3),(24,0),(30,3),(33,0),(34,3),(37,7),(39,0),(40,3)])
    write_events(path,events);return SessionIndex(str(path))


class IndustrialTests(unittest.TestCase):
    def test_observed_pattern_response_statistics_and_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'machine.jsonl';idx=fixture(path);original=path.read_bytes()
            r=scan(idx,3,3,3,3,True,3,5)
            self.assertEqual(r['counts'],dict(within=1,early=1,missing=1,unknown=1,overlap=2))
            self.assertEqual((r['stats']['n'],r['stats']['min'],r['stats']['max'],r['stats']['mean'],r['stats']['stddev']),(2,2,3,2.5,.5))
            self.assertEqual([row['delay'] for row in r['rows'] if row['delay'] is not None],[2,3])
            self.assertEqual(r['events']['trigger'],6);self.assertEqual(r['events']['unmatched'],1)
            self.assertTrue(all(e['point'][0]>0 for e in r['timeline']))
            self.assertEqual([e['point'][1] for e in r['timeline']],sorted(e['point'][1] for e in r['timeline']))
            for row in r['rows']:
                for key in ('entry','trigger','response'):
                    if row[key] is None:
                        with self.assertRaises(ValueError):location(idx,r,row,key)
                    else:
                        j=location(idx,r,row,key);self.assertEqual((j.page,j.tick,j.state),row[key]);prepare(j)
            for e in r['timeline']:prepare(location(idx,r,e,'point'))
            limited=scan(idx,3,3,3,3,True,3,5,limit=1);self.assertEqual(limited['counts'],r['counts']);self.assertEqual(limited['stats'],r['stats']);self.assertEqual((len(limited['rows']),len(limited['timeline'])),(1,1))
            with self.assertRaises(ValueError):scan(idx,7,3,3,3)
            with self.assertRaises(ScanCancelled):scan(idx,cancelled=lambda:True)
            j=location(idx,r,r['rows'][0],'trigger');path.write_bytes(original+b' ')
            with self.assertRaises(ValueError):prepare(j)
            # Actual separate LA02 blocks: no pairing across local tick reset.
            path=Path(tmp)/'blocks.jsonl';blocks=[bytes([0]*1021+[3]*3),bytes([3]+[7]*1023)]
            path.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA02')]+[dict(type='frame',nominal_period_us=100,samples_hex=b.hex()) for b in blocks]))+'\n')
            r=scan(SessionIndex(str(path)),3,3,1,3,True,0,5)
            self.assertEqual(r['counts']['unknown'],1);self.assertEqual(r['stats']['n'],0);self.assertEqual(r['boundary_matches'],1);self.assertEqual(r['events']['unmatched'],1)
            # Real edge and qualification simultaneous; deadline included; early response before proof is unmatched.
            path=Path(tmp)/'edges.jsonl';write_events(path,[(1,0),(4,7),(8,0),(10,3),(11,7),(12,3),(15,7),(16,0)])
            with patch.object(SessionIndex,'PAGE',2):
                idx=SessionIndex(str(path));r=scan(idx,3,3,1,3,True,0,5)
                self.assertEqual([x['delay'] for x in r['rows']],[0,1]);self.assertEqual(r['events']['unmatched'],1)
                r=scan(idx,3,3,3,3,True,0,3)
                self.assertEqual(r['stats']['n'],1);self.assertEqual(r['rows'][-1]['delay'],3);self.assertEqual(r['events']['unmatched'],2)
                self.assertEqual(r['rows'][-1]['trigger'][1],12);prepare(location(idx,r,r['rows'][-1],'trigger'))
            path=Path(tmp)/'falling.jsonl';write_events(path,[(1,4),(4,5),(7,1),(10,0)])
            r=scan(SessionIndex(str(path)),3,1,2,3,False,0,4)
            self.assertEqual(r['counts']['within'],1);self.assertEqual(r['rows'][0]['delay'],2)
            path=Path(tmp)/'lost.jsonl';write_events(path,[(1,0),(4,3),(6,1),(8,3),(12,3^8)],lost=True)
            r=scan(SessionIndex(str(path)),3,3,3,3,True,0,10)
            self.assertEqual(r['short'],1);self.assertEqual(r['counts']['unknown'],1);self.assertEqual(r['coverage'],'lost')

    def test_native_both_languages(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'machine.jsonl';fixture(path);original=path.read_bytes();root=tk.Tk();app=gui_la05.LA05App(root);errors=[];callbacks=[]
            root.report_callback_exception=lambda *args:callbacks.append(args[1])
            def wait(cond):
                deadline=time.monotonic()+7
                while not cond():
                    if time.monotonic()>deadline:raise AssertionError('Native timeout')
                    root.update();time.sleep(.01)
            try:
                for lang in ('TR','EN'):
                    app.lang.set(lang);app.rebuild();root.update();real=gui_la05.ProtocolWorkbench
                    def factory(*args):
                        wb=real(*args);wb.window.after(40,lambda:exercise(wb));return wb
                    def exercise(wb):
                        try:
                            wb.window.geometry('800x600+0+0');wb.load(str(path));root.update();wb.section_buttons['diagnostics'].invoke();root.update()
                            self.assertTrue(wb.industrial_button.winfo_ismapped());self.assertTrue(wb.triage_button.winfo_ismapped());self.assertTrue(wb.protocol_center_button.winfo_ismapped())
                            from industrial_timing_gui import open_industrial
                            panels=[]
                            def launch(owner):
                                p=open_industrial(owner);panels.append(p);return p
                            with patch('industrial_timing_gui.open_industrial',side_effect=launch):wb.industrial_button.invoke()
                            p=panels[0];root.update()
                            def run(p):
                                p.dwell.set('3');p.minimum.set('3');p.maximum.set('5');p.run_button.invoke();wait(lambda:p.job is None);root.update();self.assertIsNotNone(p.snapshot,p.summary['text'])
                            run(p);self.assertEqual(len(p.items),6);self.assertIn('250.0',p.stats['text']);self.assertEqual((p.window.winfo_width(),p.window.winfo_height()),(760,550))
                            for button in (p.run_button,p.cancel_button,*p.jumps.values()):self.assertGreaterEqual(button.winfo_width(),button.winfo_reqwidth())
                            p.filter.current(4);p.render();self.assertEqual(len(p.items),1);p.table.selection_set(next(iter(p.items)));p.detail();self.assertEqual(str(p.jumps['response']['state']),'disabled');self.assertIn('UNKNOWN',p.details.get('1.0','end'))
                            p.filter.current(0);p.render();p.table.selection_set(next(i for i,e in p.items.items() if e['status']=='within'));p.detail();root.update();self.assertIn(p.snapshot['sha256'],p.details.get('1.0','end'))
                            if os.environ.get('INDUSTRIAL_VISUAL_DIR'):
                                from PIL import ImageGrab
                                x,y=p.window.winfo_rootx(),p.window.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+760,y+550)).save(Path(os.environ['INDUSTRIAL_VISUAL_DIR'])/f'P3-{lang}.png')
                            p.group.current(1);p.change_group();p.filter.current(2);p.render();self.assertEqual(len(p.items),6);p.table.selection_set(next(iter(p.items)));p.detail();root.update()
                            if os.environ.get('INDUSTRIAL_VISUAL_DIR'):
                                from PIL import ImageGrab
                                ImageGrab.grab(bbox=(x,y,x+760,y+550)).save(Path(os.environ['INDUSTRIAL_VISUAL_DIR'])/f'P3-{lang}-timeline.png')
                            e=p.selected();before=tuple(wb.cursors);p.jumps['trigger'].invoke();root.update();self.assertEqual(tuple(wb.cursors),before);self.assertEqual((wb.pending_jump.page,wb.pending_jump.tick),e['point'][:2]);wb.jump_apply.invoke();wait(lambda:wb.worker is None);root.update();self.assertEqual(wb.cursors[0],e['point'][1]);self.assertEqual(wb.page_no,e['point'][0]);self.assertIsNone(wb.pending_jump)
                            p=wb.industrial_timing();root.update();run(p);p.table.selection_set(next(i for i,e in p.items.items() if e['response']));p.detail();e=p.selected();p.jumps['response'].invoke();root.update();self.assertEqual((wb.pending_jump.page,wb.pending_jump.tick),e['response'][:2]);wb.discard_jump()
                            p=wb.industrial_timing();root.update();run(p);p.table.selection_set(next(iter(p.items)));p.detail();path.write_bytes(original+b' ')
                            try:p.jumps['entry'].invoke();self.assertIsNone(wb.pending_jump);self.assertTrue(p.window.winfo_exists())
                            finally:path.write_bytes(original);p.close()
                            self.assertEqual(path.read_bytes(),original);self.assertFalse(callbacks,callbacks)
                        except BaseException as exc:errors.append(exc)
                        finally:wb.close()
                    with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):root.nametowidget(root.cget('menu')).invoke(1)
                    if errors:raise errors[0]
            finally:app.close();root.update()
