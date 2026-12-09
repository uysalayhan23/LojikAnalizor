"""Targeted product acceptance of observed triage and actual LA05 navigation."""
import os
import tempfile
import unittest
from pathlib import Path
import tkinter as tk
from unittest.mock import patch
import gui_la05
from signal_triage import inspect
from test_wave_pair_focus_report import write_events


class TriageTests(unittest.TestCase):
    def test_observation_and_pattern_boundaries(self):
        segments=[(0,2,0),(2,3,1),(3,4,3),(4,5,2),(5,8,3),(8,10,2),(10,11,3),(14,16,3)]
        result=inspect(segments,0,16,2,1,1);row=result['rows'][0]
        self.assertEqual((result['observed'],result['unobserved']),(13,3))
        self.assertEqual((row['cycles'],row['period_limits'],row['frequency'],row['duty']),(2,(3,5),2500,62.5))
        self.assertEqual(result['patterns'],[(2,4,0,'pattern'),(5,8,0,'pattern'),(10,11,0,'pattern')])
        self.assertIn((4,5,1,'short_low'),result['findings']);self.assertEqual(result['rows'][7]['state'],'low')
        self.assertEqual(inspect(segments,3,4)['patterns'],[])
        self.assertEqual(inspect(segments,11,14)['rows'][0]['state'],'unknown')
        self.assertEqual(inspect(segments,0,16,2,3,3)['patterns'],[(3,4,0,'pattern'),(5,8,0,'pattern'),(10,11,0,'pattern')])
        self.assertEqual(inspect(segments,0,16,2,1,1,3)['patterns'],[(5,8,0,'pattern')])
        with self.assertRaises(ValueError):inspect(segments,0,16,2,1,2)

    def test_native_la05_both_languages(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'triage.jsonl';write_events(path,[(1,0),(4,1),(5,3),(6,2),(9,3),(14,2),(17,3),(18,1)])
            original=path.read_bytes();root=tk.Tk();app=gui_la05.LA05App(root);errors=[];callbacks=[]
            root.report_callback_exception=lambda *args:callbacks.append(args[1])
            try:
                for lang in ('TR','EN'):
                    app.lang.set(lang);app.rebuild();root.update();real=gui_la05.ProtocolWorkbench
                    def factory(*args):
                        wb=real(*args);wb.window.after(40,lambda:exercise(wb));return wb
                    def exercise(wb):
                        try:
                            wb.window.geometry('800x600+0+0');wb.load(str(path));root.update();wb.section_buttons['diagnostics'].invoke();root.update()
                            self.assertTrue(wb.triage_button.winfo_ismapped())
                            v=wb.current_view();v.position(14,3);wb.draw();old=tuple(wb.cursors)
                            from signal_triage_gui import open_triage
                            panels=[]
                            def launch(owner):
                                panel=open_triage(owner);panels.append(panel);return panel
                            with patch('signal_triage_gui.open_triage',side_effect=launch):wb.triage_button.invoke()
                            p=panels[0];root.update();self.assertEqual(len(p.table.get_children()),8)
                            self.assertTrue(p.window.winfo_width()<=800 and p.window.winfo_height()<=600)
                            self.assertGreaterEqual(p.run_button.winfo_width(),p.run_button.winfo_reqwidth())
                            self.assertEqual(int(p.table.item(p.table.get_children()[0],'values')[4]),2)
                            p.scope.current(1);p.run();self.assertEqual(int(p.table.item(p.table.get_children()[0],'values')[4]),0)
                            p.scope.current(0);p.mask.set('03');p.value.set('03');p.run();root.update()
                            hits=[i for i in p.hits.get_children() if p.hits.item(i,'values')[2]=='5'];self.assertTrue(hits)
                            p.dwell.set('2');p.run();root.update();self.assertFalse(any(p.hits.item(i,'values')[2]=='5' and p.hits.item(i,'values')[1]=='—' for i in p.hits.get_children()))
                            p.dwell.set('1');p.run();root.update();hits=[i for i in p.hits.get_children() if p.hits.item(i,'values')[2]=='5'];self.assertTrue(hits)
                            if os.environ.get('TRIAGE_VISUAL_DIR'):
                                from PIL import ImageGrab
                                x,y=p.window.winfo_rootx(),p.window.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+p.window.winfo_width(),y+p.window.winfo_height())).save(Path(os.environ['TRIAGE_VISUAL_DIR'])/f'URUN06-{lang}.png')
                                tabs=p.hits.master.master;tabs.select(p.hits.master);root.update()
                                ImageGrab.grab(bbox=(x,y,x+p.window.winfo_width(),y+p.window.winfo_height())).save(Path(os.environ['TRIAGE_VISUAL_DIR'])/f'URUN06-{lang}-hits.png')
                            p.hits.selection_set(hits[0]);p.focus();root.update();self.assertEqual(tuple(wb.cursors),old);self.assertEqual(v.span,3);self.assertTrue(v.lo<=5<v.hi)
                            p=wb.signal_triage();root.update();i=p.hits.get_children()[0];bounds=p.locations[i];p.hits.selection_set(i);p.focus(True);root.update();self.assertEqual((v.lo,v.hi),bounds);self.assertEqual(tuple(wb.cursors),old)
                            p=wb.signal_triage();root.update();p.hits.selection_set(p.hits.get_children()[0]);before=(v.lo,v.hi);path.write_bytes(original+b' ')
                            try:p.focus();self.assertEqual((v.lo,v.hi),before);self.assertTrue(p.window.winfo_exists())
                            finally:path.write_bytes(original);p.close()
                            self.assertEqual(path.read_bytes(),original);self.assertFalse(callbacks,callbacks)
                        except BaseException as exc:errors.append(exc)
                        finally:wb.close()
                    with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):root.nametowidget(root.cget('menu')).invoke(1)
                    if errors:raise errors[0]
            finally:app.close();root.update()
