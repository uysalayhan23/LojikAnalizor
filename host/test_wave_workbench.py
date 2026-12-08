"""R43-R9 new viewport and cancellation acceptance; no repeated full chain."""
import json
import tempfile
import threading
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from event_core import Event, BASE, CHANGE, HEART, LOST, event_row
from session_index import SessionIndex
from pulse_search import fingerprint
import diagnostic_jump
import gui_la05
from wave_view import Viewport
from test_cycle_step_report_integration import recording
import test_la08_r43_root as helper


class WaveTests(unittest.TestCase):
    wait=helper.RootChainTests.wait

    def test_interval_geometry_gap_and_integer_snap(self):
        n=2**60
        v=Viewport([(n,n+8,0),(n+12,n+16,255)])
        self.assertEqual(list(v.gaps()),[(n+8,n+12)])
        self.assertIsNone(v.snap(10,16));self.assertEqual(v.snap(16,16),n+15)
        v.zoom(True,n+14);self.assertEqual((v.lo,v.hi),(n+8,n+16))
        v.pan(-10);self.assertEqual((v.lo,v.hi),(n,n+8))
        v.moveto('1');self.assertEqual((v.lo,v.hi),(n+8,n+16))
        v.focus(n+1);self.assertEqual((v.lo,v.hi),(n,n+8))
        for _ in range(10):v.zoom(True,n+1)
        self.assertEqual(v.span,1);self.assertEqual(v.snap(1,1),n+1)
        self.assertIsNone(v.snap(-1,1))

    def test_native_page_zoom_marker_snap_and_cancel(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        x=recording(p/'target',[(4,6)]*40,126)
        # LA02 independent blocks have local ticks, not a shared time axis.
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
                        wb.load(str(x.path));self.root.update();page=1;segments=x.page(page);tick=segments[40][0];raw=segments[40][2]
                        j=diagnostic_jump.Jump(str(x.path.resolve()),fingerprint(x,lambda:False),page,tick,255,raw,1,1,'first')
                        wb.stage_jump(j);wb.jump_apply.invoke();self.wait(lambda:wb.worker is None)
                        self.assertEqual(wb.active_jump,j);self.assertEqual(wb.cursors,[tick,tick+1]);v=wb.current_view();self.assertEqual(v.span,128)
                        raw_page=wb.segments;original_cursors=wb.cursors[:]
                        for _ in range(3):wb.wave_buttons['in'].invoke()
                        self.assertEqual(v.span,16);self.assertTrue(v.lo<=tick<v.hi);self.assertIs(wb.segments,raw_page);self.assertEqual(wb.cursors,original_cursors)
                        for i in range(1,9):self.assertTrue(wb.canvas.find_withtag(f'channel_{i}'))
                        mark=next(i for i in wb.canvas.find_withtag('diagnostic_jump') if wb.canvas.type(i)=='line');px=wb.canvas.coords(mark)[0]
                        self.assertAlmostEqual(px,65+(wb.canvas.winfo_width()-80)*(tick-v.lo)/v.span)
                        w=max(1,wb.canvas.winfo_width()-80);wb.canvas.event_generate('<Button-1>',x=65+round(w*3/16),y=45);self.root.update()
                        self.assertEqual(wb.cursors[0],v.lo+3);self.assertIsNotNone(v.sample(wb.cursors[0]))
                        wb.canvas.event_generate('<Button-3>',x=65+w,y=45);self.root.update();self.assertEqual(wb.cursors[1],v.hi-1)
                        cursors=wb.cursors[:];wb.wave_scroll_command('moveto','1');self.assertEqual(v.hi,v.end);self.assertFalse(wb.canvas.find_withtag('diagnostic_jump'));self.assertEqual(wb.active_jump,j);self.assertEqual(wb.cursors,cursors)
                        wb.wave_buttons['focus'].invoke();self.assertTrue(wb.canvas.find_withtag('diagnostic_jump'));self.assertTrue(v.lo<=tick<v.hi)
                        wb.wave_buttons['fit'].invoke();self.assertEqual((v.lo,v.hi),(v.start,v.end));self.assertIs(wb.segments,raw_page)
                        wb.wave_buttons['in'].invoke();saved=(wb.index,wb.page_no,wb.segments,wb.cursors[:],v.lo,v.hi,wb.active_jump)
                        # Synchronize at the actual hash call, then use production cancellation.
                        entered=threading.Event();real_fp=diagnostic_jump.fingerprint
                        def controlled(index,cancelled):
                            entered.set()
                            if not wb.stop.wait(3):raise RuntimeError('Cancellation fixture timeout')
                            return real_fp(index,cancelled)
                        wb.stage_jump(j)
                        with patch('diagnostic_jump.fingerprint',side_effect=controlled):
                            wb.jump_apply.invoke();self.wait(entered.is_set);wb.stop.set();self.wait(lambda:wb.worker is None)
                        self.assertEqual((wb.index,wb.page_no,wb.segments,wb.cursors,v.lo,v.hi,wb.active_jump),saved);self.assertEqual(wb.pending_jump,j);self.assertIn('İptal' if wb.tr else 'Cancelled',wb.status['text']);wb.jump_discard.invoke()
                        wb.load(str(old));self.root.update();v=wb.current_view();self.assertEqual((v.start,v.end),(0,1024));self.assertEqual(v.sample(0),0);wb.wave_scroll_command('moveto','1');self.assertEqual(v.hi,1024)
                        wb.wave_buttons['in'].invoke();wb.move(1);v=wb.current_view();self.assertEqual((v.lo,v.hi,v.sample(0)),(0,1024,255));self.assertIsNone(wb.active_jump);self.assertIn('independent_blocks',wb.canvas.itemcget(wb.canvas.find_withtag('coverage')[0],'text'))
                        wb.load(str(lost));v=wb.current_view();self.assertEqual((v.start,v.end),(1,30));self.assertIsNone(v.sample(30));self.assertIn('lost',wb.canvas.itemcget(wb.canvas.find_withtag('coverage')[0],'text'))
                        wb.wave_buttons['in'].invoke();wb.wave_scroll_command('moveto','1');self.assertEqual(v.hi,30);self.assertEqual(v.snap(100,100),29)
                    except BaseException as exc:errors.append(exc)
                    finally:wb.close()
                with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):self.root.nametowidget(self.root.cget('menu')).invoke(1)
                if errors:raise errors[0]
                self.assertIsNone(self.root.grab_current());self.assertFalse(callbacks,callbacks)
        finally:
            app.close();self.wait(lambda:not helper.exists(self.root))


if __name__=='__main__':unittest.main()
