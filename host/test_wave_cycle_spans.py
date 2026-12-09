"""R38 page-local observed cycle overlay, with real LA05 and disk fixtures."""
import os
from pathlib import Path
import tempfile
import time
import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import gui_la05
from diagnostic_jump import Jump
from session_index import SessionIndex
from wave_edges import EdgeIndex
from wave_workbench import WaveWorkbench
import wave_bookmarks as memory
import wave_service as service
import wave_pair_compare as comparison
import wave_pair_report as reporting
from test_wave_pair_focus_report import write_events, write_block, select


def fixture(directory):
    a,b=directory/'ref.jsonl',directory/'candidate.jsonl'
    write_events(a,[(1,0),(4,1),(5,3),(6,2),(9,3),(14,2),(17,3)])
    write_block(b,[(20,1),(21,3),(22,2),(23,3),(24,2),(27,3)])
    # Two independent frames with identical ticks and bytes: identity is not time alone.
    with b.open('ab') as f:f.write(b.read_bytes().splitlines(keepends=True)[1])
    ia,ib=SessionIndex(str(a)),SessionIndex(str(b))
    assert ia.error is None and ib.error is None and len(ib.offsets)==2
    rows=(service.annotate(memory.capture(ia,0,ia.page(0),4,17,0,0,1,1),'ref','synthetic LA04'),
          service.annotate(memory.capture(ib,0,ib.page(0),20,27,0,0,1,1),'candidate','synthetic LA02'))
    mem=directory/'memory.json';service.export(rows,mem)
    report=directory/'report.json';reporting.report(comparison.compare(*rows),report)
    return a,b,mem,report,rows


class SpanTests(unittest.TestCase):
    def test_actual_la04_boundary_and_unobserved_spans(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'multi.jsonl'
            write_events(p,[(t,t%2) for t in range(1,134)])
            i=SessionIndex(str(p));self.assertIsNone(i.error);self.assertEqual(len(i.offsets),2)
            self.assertEqual((i.page(0)[-1][1],i.page(1)[0][0]),(129,129))
            def spans(page,ticks):
                return WaveWorkbench.observed_cycle_spans(SimpleNamespace(edge_index=EdgeIndex(i.page(page))),ticks,0)
            self.assertEqual(spans(0,(3,4,5)),((3,4,1,100),(4,5,0,100)))
            self.assertEqual(spans(1,(131,132,133)),((131,132,1,100),(132,133,0,100)))
            for page in (0,1):
                with self.assertRaises(ValueError):spans(page,(127,128,129))
            with self.assertRaises(ValueError):spans(0,(3,6,7))
            broken=SimpleNamespace(edge_index=EdgeIndex([(1,3,0),(3,4,1),(5,6,0),(6,8,1)]))
            with self.assertRaises(ValueError):WaveWorkbench.observed_cycle_spans(broken,(3,5,6),0)

    def test_native_overlay_and_real_frame_boundary_both_languages(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b,mem,report,rows=fixture(Path(tmp));original={p:p.read_bytes() for p in (a,b,mem,report)}
            root=tk.Tk();app=gui_la05.LA05App(root);callbacks=[]
            root.report_callback_exception=lambda *args:callbacks.append(args[1])
            def wait(condition):
                deadline=time.monotonic()+8
                while not condition():
                    if time.monotonic()>deadline:self.fail('Native timeout')
                    root.update();time.sleep(.01)
            try:
                for lang in ('TR','EN'):
                    app.lang.set(lang);app.rebuild();root.update();errors=[];real=gui_la05.ProtocolWorkbench
                    def factory(*args):
                        wb=real(*args);wb.window.after(60,lambda:exercise(wb));return wb
                    def exercise(wb):
                        try:
                            wb.window.geometry('1024x720+0+0');wb.load(str(a));root.update();wb.section_buttons['memory'].invoke();root.update();p=wb.pair_report_review
                            def idle():wait(lambda:wb.worker is None);root.update()
                            def show(role):
                                select(p,(role,1))
                                with patch('wave_pair_report_review_gui.messagebox.askyesno',return_value=True):p.cycle_open_button.invoke();idle()
                                self.assertIsNotNone(wb.cycle_marker)
                            def items(level):return wb.canvas.find_withtag(f'cycle_span_{level}')
                            def verify_lines(spans):
                                v=wb.current_view();left,width=wb.plot_geometry();c=wb.canvas
                                x=lambda t:left+width*(t-v.lo)/v.span
                                for start,end,level,duration in spans:
                                    lo,hi=max(start,v.lo),min(end,v.hi)
                                    if lo>=hi:self.assertFalse(items(level));continue
                                    self.assertEqual(len(items(level)),1)
                                    x1,y1,x2,y2=c.coords(items(level)[0]);self.assertAlmostEqual(x1,x(lo));self.assertAlmostEqual(x2,x(hi))
                                    self.assertEqual(y1,y2);self.assertEqual(c.itemcget(items(level)[0],'fill'),'#4ade80' if level else '#fb923c')
                                    self.assertGreater(x2,x1)
                                    for tag in ('cursor_A','cursor_B','diagnostic_jump'):
                                        for item in c.find_withtag(tag):self.assertLess(c.find_all().index(items(level)[0]),c.find_all().index(item))
                                if any(items(level) for level in (0,1)):
                                    texts=[c.itemcget(i,'text') for i in c.find_withtag('cycle_duration')]
                                    self.assertIn(f'HIGH {spans[0][3]} µs',texts);self.assertIn(f'LOW {spans[1][3]} µs',texts)
                                    self.assertLessEqual(c.bbox('coverage')[2],c.bbox('cycle_duration')[0])
                            with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(report)):p.open_button.invoke();idle()
                            p.set_cursor(-200,0);p.set_cursor(1500,1);root.update();select(p,(0,1));self.assertFalse(wb.canvas.find_withtag('cycle_span'))
                            wb.active_jump=Jump(str(a),rows[0]['sha256'],0,5,255,1,1,1,'first');show(0)
                            m=wb.cycle_marker;spans=((4,6,1,200),(6,9,0,300));self.assertEqual(m['spans'],spans)
                            self.assertTrue(wb.canvas.find_withtag('cycle_middle_diamond'));self.assertTrue(wb.canvas.find_withtag('diagnostic_jump'));verify_lines(spans)
                            for lo,span in ((5,1),(7,1),(5,3),(18,2)):
                                wb.wave_action(lambda v:v.position(lo,span));root.update();verify_lines(spans);self.assertIs(wb.cycle_marker,m)
                            wb.wave_fit();root.update();verify_lines(spans)
                            wb.channel_visibility[0].set(False);wb.change_visibility(0);root.update();self.assertFalse(wb.canvas.find_withtag('cycle_span'));self.assertIs(wb.cycle_marker,m)
                            wb.show_all_channels();root.update();verify_lines(spans)
                            # 800px footer remains disjoint and durations are full even when clipped.
                            wb.window.geometry('800x600');root.update();verify_lines(spans)
                            wb.window.geometry('1024x720+0+0');root.update();wb.section_buttons['memory'].invoke();root.update()
                            visual=os.environ.get('R38_VISUAL_DIR')
                            if visual:
                                from PIL import ImageGrab
                                wb.window.lift();root.update();x,y=wb.window.winfo_rootx(),wb.window.winfo_rooty()
                                ImageGrab.grab(bbox=(x,y,x+wb.window.winfo_width(),y+wb.window.winfo_height())).save(Path(visual)/f'R38-{lang}.png')
                            wb.section_buttons['memory'].invoke();root.update()
                            show(1);m=wb.cycle_marker;self.assertEqual(m['page'],0);self.assertEqual(len(wb.index.offsets),2)
                            self.assertEqual(wb.index.page(0),wb.index.page(1));self.assertTrue(wb.canvas.find_withtag('cycle_span'))
                            wb.move(1);root.update();self.assertEqual(wb.page_no,1);self.assertIsNone(wb.cycle_marker);self.assertFalse(wb.canvas.find_withtag('cycle_span'))
                            wb.move(-1);root.update();self.assertEqual(wb.page_no,0);self.assertFalse(wb.canvas.find_withtag('cycle_span'))
                            show(1);b.write_bytes(original[b]+b' ')
                            try:wb.refresh_wave();self.assertFalse(wb.canvas.find_withtag('cycle_span'));self.assertIsNone(wb.cycle_marker)
                            finally:b.write_bytes(original[b])
                            self.assertEqual({p:p.read_bytes() for p in original},original);self.assertEqual(wb.bookmarks,[]);self.assertEqual(wb.review_policies,{})
                            self.assertFalse(callbacks,callbacks)
                        except BaseException as exc:errors.append(exc)
                        finally:wb.close()
                    with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):root.nametowidget(root.cget('menu')).invoke(1)
                    if errors:raise errors[0]
                    self.assertIsNone(root.grab_current());self.assertFalse(callbacks,callbacks)
            finally:
                app.close()
                def closed():
                    try:return not root.winfo_exists()
                    except tk.TclError:return True
                wait(closed)
