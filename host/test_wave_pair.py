"""R43-R11 independent A/B edge selection and signed recorded delay."""
import json
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from event_core import Event, BASE, CHANGE, HEART, LOST, STOP, event_row
from session_index import SessionIndex
from pulse_search import fingerprint
from wave_edges import EdgeIndex
import diagnostic_jump
import gui_la05
import test_la08_r43_root as helper


class PairTests(unittest.TestCase):
    wait=helper.RootChainTests.wait

    def test_signed_pair_and_continuity(self):
        n=2**60
        e=EdgeIndex([(n,n+2,0),(n+2,n+4,1),(n+4,n+6,3),(n+6,n+8,0),(n+10,n+12,0),(n+12,n+14,2)])
        self.assertEqual(e.pair(n+2,n+4,0,1,1,1),dict(ticks=2,us=200,kind='after',a=1,b=1))
        self.assertEqual(e.pair(n+4,n+2,1,0)['us'],-200)
        self.assertEqual(e.pair(n+6,n+6,0,1,0,0)['kind'],'same_tick')
        self.assertEqual(e.pair(n+6,n+6,0,0)['kind'],'same_edge')
        for args in ((n+2,n+12,0,1),(n+2,n+4,0,1,0,1),(n+3,n+4,0,1),(n+2,n+8,0,1),(n+10,n+12,0,1)):
            with self.assertRaises(ValueError):e.pair(*args)

    def test_native_independent_and_shared_modes(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        path=p/'pair.jsonl';es=[Event(BASE,1,0)]
        for t,s in ((4,1),(7,3),(10,0),(14,1),(17,3),(20,0),(24,1),(27,3),(30,0),(40,0)):
            es.append(Event(CHANGE if s!=es[-1].state else HEART,t,s))
        es.append(Event(STOP,41,0))
        path.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA04',period_us=100)]+[dict(event_row(e),sequence=i) for i,e in enumerate(es)]))+'\n')
        index=SessionIndex(path);original=path.read_bytes()
        lost=p/'lost.jsonl';lost.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA04',period_us=100)]+[dict(event_row(e),sequence=i) for i,e in enumerate(es[:4]+[Event(LOST,40,0)])]))+'\n')
        old=p/'blocks';old.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA02')]+[dict(type='frame',nominal_period_us=100,samples_hex=bytes([v]*1024).hex()) for v in (0,255)]))+'\n')
        self.root=tk.Tk();app=gui_la05.LA05App(self.root);callbacks=[];self.root.report_callback_exception=lambda *a:callbacks.append(a[1])
        try:
            for lang in ('TR','EN'):
                app.lang.set(lang);app.rebuild();self.root.update();errors=[];real=gui_la05.ProtocolWorkbench
                def factory(*args):
                    wb=real(*args);wb.window.after(60,lambda:exercise(wb));return wb
                def exercise(wb):
                    try:
                        wb.load(str(path));self.root.update();self.assertEqual(wb.pair_mode.current(),0);self.assertEqual(str(wb.pair_channels[0]['state']),'disabled')
                        j=diagnostic_jump.Jump(str(path.resolve()),fingerprint(index,lambda:False),0,4,255,1,1,1,'first');wb.stage_jump(j);wb.jump_apply.invoke();self.wait(lambda:wb.worker is None)
                        self.assertEqual(wb.cursors,[4,5]);v=wb.current_view();raw=wb.segments
                        def select(w,i):w.current(i);w.event_generate('<<ComboboxSelected>>');self.root.update()
                        select(wb.edge_cursor,1);select(wb.edge_polarity,2);wb.edge_buttons[1].invoke();self.assertIn('HIGH 6 tick',wb.info['text']);self.assertEqual(wb.pair_info['text'],'')
                        select(wb.pair_mode,1);select(wb.pair_polarities[0],1);select(wb.pair_polarities[1],1)
                        self.assertNotIn('B−A=',wb.pair_info['text']);self.assertEqual(str(wb.edge_polarity['state']),'disabled')
                        wb.edge_buttons[-1].invoke();self.assertEqual(wb.cursors,[4,7]);self.assertIn('+300 µs',wb.pair_info['text'])
                        for _ in range(2):wb.wave_buttons['in'].invoke()
                        span=v.span;self.assertTrue(wb.canvas.find_withtag('edge_A'));self.assertTrue(wb.canvas.find_withtag('edge_B'))
                        a=wb.canvas.coords(wb.canvas.find_withtag('edge_A')[0]);b=wb.canvas.coords(wb.canvas.find_withtag('edge_B')[0]);self.assertGreater(b[1],a[1])
                        select(wb.edge_cursor,0);wb.edge_buttons[1].invoke();self.assertEqual(wb.cursors,[14,7]);self.assertIn('-700 µs',wb.pair_info['text']);self.assertEqual(v.span,span)
                        select(wb.pair_polarities[0],2);wb.edge_buttons[-1].invoke();self.assertEqual(wb.cursors,[10,7]);self.assertIn('-300 µs',wb.pair_info['text'])
                        select(wb.edge_cursor,1);select(wb.pair_polarities[1],2);wb.edge_buttons[1].invoke();self.assertEqual(wb.cursors,[10,10]);self.assertIn('+0 µs',wb.pair_info['text']);self.assertIn('Aynı gözlenen tick' if wb.tr else 'Same observed tick',wb.pair_info['text'])
                        self.assertIn('kanıtı değil' if wb.tr else 'not proof',wb.pair_info['text']);self.assertEqual(wb.active_jump,j)
                        select(wb.pair_channels[1],0);self.assertIn('Aynı kenar' if wb.tr else 'Same edge',wb.pair_info['text']);select(wb.pair_channels[1],1)
                        wb.wave_buttons['fit'].invoke();select(wb.edge_mode,1);select(wb.pair_polarities[0],1);select(wb.pair_polarities[1],1);w=wb.canvas.winfo_width()-80
                        wb.canvas.event_generate('<Button-1>',x=65+round(w*(4-v.lo)/v.span),y=40);self.root.update();wb.canvas.event_generate('<Button-3>',x=65+round(w*(7-v.lo)/v.span),y=40);self.root.update();self.assertEqual(wb.cursors,[4,7]);self.assertIn('+300 µs',wb.pair_info['text'])
                        select(wb.pair_channels[1],7);self.assertNotIn('B−A=',wb.pair_info['text']);self.assertEqual(str(wb.edge_buttons[1]['state']),'disabled')
                        select(wb.pair_mode,0);self.assertEqual(wb.pair_info['text'],'');self.assertEqual(str(wb.edge_polarity['state']),'readonly');self.assertIs(wb.segments,raw);self.assertEqual(path.read_bytes(),original)
                        wb.load(str(old));select(wb.pair_mode,1);self.assertNotIn('B−A=',wb.pair_info['text']);wb.move(1);self.assertNotIn('B−A=',wb.pair_info['text'])
                        wb.load(str(lost));self.assertEqual(wb.current_view().end,10);self.assertNotIn('B−A=',wb.pair_info['text'])
                    except BaseException as exc:errors.append(exc)
                    finally:wb.close()
                with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):self.root.nametowidget(self.root.cget('menu')).invoke(1)
                if errors:raise errors[0]
                self.assertFalse(callbacks,callbacks);self.assertIsNone(self.root.grab_current())
        finally:
            app.close();self.wait(lambda:not helper.exists(self.root))


if __name__=='__main__':unittest.main()
