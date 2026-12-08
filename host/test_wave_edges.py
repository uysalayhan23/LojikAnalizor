"""R43-R10 new edge navigation and real Workbench measurement acceptance."""
import json
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from event_core import Event, BASE, CHANGE, HEART, LOST, event_row
from pulse_search import fingerprint
from wave_edges import EdgeIndex
from timing_core import metrics
from test_cycle_step_report_integration import recording
import diagnostic_jump
import gui_la05
import test_la08_r43_root as helper


class EdgeTests(unittest.TestCase):
    wait=helper.RootChainTests.wait

    def test_observed_edges_and_safe_intervals(self):
        n=2**60
        e=EdgeIndex([(n,n+2,0),(n+2,n+4,1),(n+4,n+6,3),(n+6,n+8,2),(n+8,n+10,3),
                     (n+12,n+14,0),(n+14,n+16,1)])
        self.assertEqual(e.choices(n,0),((n+2,1),(n+6,0),(n+8,1)))
        self.assertEqual(e.choices(n,1),((n+4,1),))
        self.assertEqual(e.nearest(n+4,0,None,n,n+10),(n+2,1))
        self.assertIsNone(e.nearest(n+11,0,None,n,n+16))
        self.assertIsNone(e.adjacent(n+8,0,None,1));self.assertIsNone(e.adjacent(n+12,0,None,-1))
        self.assertIsNone(e.at(n+12,0));self.assertIsNone(e.at(n+16,0))
        self.assertEqual(e.interval(n+2,n+6,0),dict(ticks=4,us=400,edges=2,kind='high',first=1,last=0))
        self.assertEqual(e.interval(n+6,n+8,0)['kind'],'low')
        self.assertEqual(e.interval(n+8,n+2,0)['kind'],'period')
        self.assertEqual(e.interval(n+1,n+8,0)['kind'],'span')
        self.assertEqual(metrics(e.measurement_block(n+2,n+8),0,n+2,n+8)['period_us'],600)
        with self.assertRaises(ValueError):e.interval(n+8,n+14,0)
        self.assertEqual(e.interval(n+14,n+16,0)['kind'],'span')

    def test_native_edge_controls_both_languages(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        x=recording(p/'target',[(4,6)]*40);original=x.path.read_bytes()
        old=p/'blocks';old.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA02')]+[dict(type='frame',nominal_period_us=100,samples_hex=bytes([v]*1024).hex()) for v in (0,255)]))+'\n')
        lost=p/'lost';es=[Event(BASE,1,0),Event(CHANGE,20,255),Event(HEART,30,255),Event(LOST,100,0)]
        lost.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA04',period_us=100)]+[dict(event_row(e),sequence=i) for i,e in enumerate(es)]))+'\n')
        self.root=tk.Tk();app=gui_la05.LA05App(self.root);callbacks=[];self.root.report_callback_exception=lambda *a:callbacks.append(a[1])
        try:
            for lang in ('TR','EN'):
                app.lang.set(lang);app.rebuild();self.root.update();errors=[];real=gui_la05.ProtocolWorkbench
                def factory(*args):
                    wb=real(*args);wb.window.after(60,lambda:exercise(wb));return wb
                def exercise(wb):
                    try:
                        self.assertEqual(str(wb.edge_buttons[1]['state']),'disabled');wb.load(str(x.path));self.root.update()
                        j=diagnostic_jump.Jump(str(x.path.resolve()),fingerprint(x,lambda:False),0,6,255,1,1,1,'first')
                        wb.stage_jump(j);wb.jump_apply.invoke();self.wait(lambda:wb.worker is None)
                        self.assertEqual(wb.active_jump,j);v=wb.current_view();raw=wb.segments
                        for _ in range(3):wb.wave_buttons['in'].invoke()
                        self.assertEqual(v.span,16);self.assertEqual(wb.cursors,[6,7])
                        def select(widget,i):widget.current(i);widget.event_generate('<<ComboboxSelected>>');self.root.update()
                        select(wb.edge_cursor,1);select(wb.edge_polarity,2);wb.edge_buttons[1].invoke()
                        self.assertEqual(wb.cursors,[6,12]);self.assertIn('HIGH 6 tick',wb.info['text']);self.assertIn('Δt=600 µs',wb.info['text']);self.assertTrue(wb.canvas.find_withtag('edge_A'));self.assertTrue(wb.canvas.find_withtag('edge_B'))
                        select(wb.edge_polarity,1);wb.edge_buttons[1].invoke();self.assertEqual(wb.cursors,[6,16]);self.assertIn('Tek periyot' if wb.tr else 'One period',wb.info['text']);self.assertIn('Δt=1000 µs',wb.info['text'])
                        wb.edge_buttons[1].invoke();self.assertEqual(wb.cursors,[6,26]);self.assertIn('Aralık' if wb.tr else 'Span',wb.info['text']);self.assertEqual(v.span,16);self.assertTrue(v.lo<=26<v.hi);self.assertEqual(wb.active_jump,j)
                        wb.edge_buttons[-1].invoke();self.assertEqual(wb.cursors,[6,16]);wb.wave_buttons['focus'].invoke();self.assertTrue(wb.canvas.find_withtag('diagnostic_jump'))
                        select(wb.edge_mode,1);select(wb.edge_polarity,0);w=wb.canvas.winfo_width()-80
                        wb.canvas.event_generate('<Button-1>',x=65+round(w*(9-v.lo)/v.span),y=45);self.root.update();self.assertEqual(wb.cursors[0],6)
                        select(wb.edge_polarity,2);wb.canvas.event_generate('<Button-1>',x=65+round(w*(9-v.lo)/v.span),y=45);self.root.update();self.assertEqual(wb.cursors[0],12);self.assertIn('LOW 4 tick',wb.info['text'])
                        wb.channel.set(8);wb.draw();self.assertEqual(str(wb.edge_buttons[1]['state']),'disabled');before=wb.cursors[:];wb.canvas.event_generate('<Button-1>',x=65+w//2,y=45);self.root.update();self.assertEqual(wb.cursors,before)
                        select(wb.edge_mode,0);wb.canvas.event_generate('<Button-1>',x=65+w//2,y=45);self.root.update();self.assertEqual(wb.cursors[0],v.lo+v.span//2);self.assertIs(wb.segments,raw);self.assertEqual(x.path.read_bytes(),original)
                        wb.channel.set(1);wb.load(str(old));self.root.update();self.assertEqual(str(wb.edge_buttons[1]['state']),'disabled');wb.move(1);self.assertEqual(str(wb.edge_buttons[-1]['state']),'disabled');self.assertFalse(wb.canvas.find_withtag('edge_marker'))
                        wb.load(str(lost));self.root.update();select(wb.edge_cursor,0);select(wb.edge_polarity,0);wb.edge_buttons[1].invoke();self.assertEqual(wb.cursors[0],20);self.assertEqual(str(wb.edge_buttons[1]['state']),'disabled');self.assertEqual(wb.current_view().end,30)
                    except BaseException as exc:errors.append(exc)
                    finally:wb.close()
                with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):self.root.nametowidget(self.root.cget('menu')).invoke(1)
                if errors:raise errors[0]
                self.assertFalse(callbacks,callbacks);self.assertIsNone(self.root.grab_current())
        finally:
            app.close();self.wait(lambda:not helper.exists(self.root))


if __name__=='__main__':unittest.main()
