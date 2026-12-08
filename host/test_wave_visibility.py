"""R43-R20 native channel visibility, real row geometry and hidden measurements."""
import json
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from event_core import Event, BASE, CHANGE, HEART, STOP, event_row
from session_index import SessionIndex
from pulse_search import fingerprint
from gui import COLORS
import diagnostic_jump
import gui_la05
import test_la08_r43_root as helper


class VisibilityTests(unittest.TestCase):
    wait=helper.RootChainTests.wait

    def test_native_visibility_and_measurement_both_languages(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)/'channels.jsonl'
        events=[Event(BASE,1,0),Event(CHANGE,4,1),Event(CHANGE,7,129),Event(CHANGE,10,0),Event(CHANGE,14,1),Event(CHANGE,17,129),Event(CHANGE,20,0),Event(HEART,30,0),Event(STOP,31,0)]
        p.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA04',period_us=100)]+[dict(event_row(e),sequence=i) for i,e in enumerate(events)]))+'\n')
        original=p.read_bytes();index=SessionIndex(p)
        self.root=tk.Tk();app=gui_la05.LA05App(self.root);callbacks=[];self.root.report_callback_exception=lambda *a:callbacks.append(a[1])
        try:
            for lang in ('TR','EN'):
                app.lang.set(lang);app.rebuild();self.root.update();errors=[];real=gui_la05.ProtocolWorkbench
                def factory(*args):
                    wb=real(*args);wb.window.after(60,lambda:exercise(wb));return wb
                def exercise(wb):
                    try:
                        def idle():self.wait(lambda:wb.worker is None)
                        def select(w,i):w.current(i);w.event_generate('<<ComboboxSelected>>');self.root.update()
                        def click(bit):wb.visibility_buttons[bit].invoke();self.root.update()
                        def tags(bit):return wb.canvas.find_withtag(f'channel_{bit+1}')
                        def label(bit):return next(i for i in tags(bit) if wb.canvas.type(i)=='text')
                        def amplitude(bit):
                            ys=[y for i in tags(bit) if wb.canvas.type(i)=='line' for y in wb.canvas.coords(i)[1::2]]
                            return max(ys)-min(ys)
                        def marker(name):return wb.canvas.find_withtag('edge_'+name)
                        def mouse(which,tick,y):
                            w=wb.canvas.winfo_width()-80
                            wb.canvas.event_generate('<Button-1>' if which==0 else '<Button-3>',x=65+round(w*(tick-v.lo)/v.span),y=y);self.root.update()
                        wb.window.geometry('800x600');wb.load(str(p));self.root.update()
                        self.assertEqual(wb.visible_bits(),tuple(range(8)))
                        j=diagnostic_jump.Jump(str(p.resolve()),fingerprint(index,lambda:False),0,4,255,1,1,1,'first');wb.stage_jump(j);wb.jump_apply.invoke();idle()
                        wb.section_buttons['edges'].invoke();self.root.update();v=wb.current_view();raw=wb.segments;edges=wb.edge_index
                        select(wb.pair_mode,1);select(wb.pair_channels[1],7);select(wb.edge_mode,1);select(wb.pair_polarities[0],1);select(wb.pair_polarities[1],1)
                        wb.target.set(8);wb.cursors=[4,7];wb.draw();self.root.update()
                        self.assertIn('+300 µs',wb.pair_info['text']);self.assertIn('[81]',wb.info['text']);self.assertTrue(marker('A'));self.assertTrue(marker('B'))
                        wb.wave_buttons['in'].invoke();self.root.update();self.assertLess(v.span,v.total)
                        before_amp=amplitude(0);before_font=wb.canvas.itemcget(label(0),'font');before_span=(v.lo,v.hi)
                        for bit in range(1,7):click(bit)
                        self.assertEqual(wb.visible_bits(),(0,7));self.assertEqual((v.lo,v.hi),before_span);self.assertIs(wb.segments,raw);self.assertIs(wb.edge_index,edges)
                        self.assertGreater(amplitude(0),2*before_amp);self.assertNotEqual(wb.canvas.itemcget(label(0),'font'),before_font)
                        for bit in range(8):self.assertEqual(bool(tags(bit)),bit in (0,7))
                        for bit in (0,7):self.assertEqual(wb.canvas.itemcget(label(bit),'text'),f'CH{bit+1}');self.assertEqual(wb.canvas.itemcget(label(bit),'fill'),COLORS[bit])
                        h=wb.canvas.winfo_height()-45;row=h/2
                        self.assertAlmostEqual(wb.canvas.coords(marker('A')[0])[1]+4,22+row*.2,places=4)
                        self.assertAlmostEqual(wb.canvas.coords(marker('B')[0])[1]+4,22+row*1.2,places=4)
                        self.assertIn('CH 2/8',wb.canvas.itemcget(wb.canvas.find_withtag('coverage')[0],'text'))
                        click(7);self.assertEqual(wb.visible_bits(),(0,));self.assertFalse(marker('B'));self.assertTrue(wb.canvas.find_withtag('cursor_B'));self.assertIn('+300 µs',wb.pair_info['text']);self.assertIn('B CH8',wb.pair_info['text']);self.assertIn('Gizli:' if wb.tr else 'Hidden:',wb.pair_info['text'])
                        self.assertIn('disabled',str(wb.visibility_buttons[0]['state']));click(0);self.assertEqual(wb.visible_bits(),(0,))
                        self.assertEqual(wb.edge_channel(1),7);select(wb.edge_cursor,1);wb.edge_buttons[1].invoke();self.assertEqual(wb.cursors,[4,17]);self.assertIn('+1300 µs',wb.pair_info['text'])
                        wb.wave_buttons['fit'].invoke();mouse(1,7,40);self.assertEqual(wb.cursors,[4,7]);self.assertEqual(wb.edge_channel(1),7)
                        mouse(1,17,10);self.assertEqual(wb.cursors,[4,7]);mouse(1,17,wb.canvas.winfo_height()-4);self.assertEqual(wb.cursors,[4,7])
                        wb.section_buttons['memory'].invoke();self.root.update();wb.bookmark_buttons['add'].invoke();idle();self.assertEqual(wb.bookmarks[0]['cb'],7);self.assertEqual(wb.bookmarks[0]['us'],300)
                        wb.bookmark_buttons['restore'].invoke();idle();self.assertEqual(wb.visible_bits(),(0,));self.assertEqual(wb.cursors,[4,7]);self.assertEqual(wb.active_jump,j);self.assertIn('[81]',wb.info['text'])
                        wb.section_buttons['edges'].invoke();self.root.update();wb.show_all_button.invoke();self.root.update();self.assertEqual(wb.visible_bits(),tuple(range(8)));self.assertTrue(marker('B'));self.assertNotIn('Gizli:' if wb.tr else 'Hidden:',wb.pair_info['text'])
                        # Shared measurements also retain hidden selected channels; all channels restore explicitly.
                        select(wb.pair_mode,0);click(0);self.assertEqual(wb.channel.get(),1);self.assertEqual(wb.target.get(),8);self.assertIn('Gizli:' if wb.tr else 'Hidden:',wb.info['text']);self.assertIn('CH1',wb.info['text']);self.assertIn('CH8 Δrise=300.000 µs',wb.info['text']);self.assertIn('Δt=300 µs',wb.info['text'])
                        wb.show_all_button.invoke();self.root.update();self.assertEqual(wb.visible_bits(),tuple(range(8)));self.assertTrue(all(tags(i) for i in range(8)))
                        self.assertEqual(p.read_bytes(),original);self.assertGreaterEqual(wb.canvas.winfo_height(),150)
                    except BaseException as exc:errors.append(exc)
                    finally:wb.close()
                with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):self.root.nametowidget(self.root.cget('menu')).invoke(1)
                if errors:raise errors[0]
                self.assertFalse(callbacks,callbacks);self.assertIsNone(self.root.grab_current())
        finally:
            app.close();self.wait(lambda:not helper.exists(self.root))


if __name__=='__main__':unittest.main()
