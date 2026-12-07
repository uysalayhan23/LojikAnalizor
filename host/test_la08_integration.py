"""LA08 regression: malformed JSONL and real Tk launcher/workbench integration."""
import json
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from session_index import SessionIndex
from event_core import Event,BASE,CHANGE,STOP,event_row
from test_protocol_core import serial,segments
from gui_la05 import LA05App,ProtocolWorkbench
from decoder_gui import DecoderPanel


def write_trace(path,trace):
    events=[Event(BASE,trace[0][0]+1,trace[0][2])]
    events.extend(Event(CHANGE,a+1,v) for a,b,v in trace[1:])
    events.append(Event(STOP,trace[-1][1]+1,trace[-1][2]))
    with path.open('w',encoding='utf-8') as f:
        f.write(json.dumps({'type':'session','version':'LA04','period_us':100})+'\n')
        for i,e in enumerate(events):
            row=event_row(e);row['sequence']=i
            f.write(json.dumps(row)+'\n')

class MalformedTests(unittest.TestCase):
    def test_non_object_header(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'record.jsonl'
            for value in ([],None,12,'text'):
                p.write_text(json.dumps(value)+'\n')
                with self.assertRaises(ValueError):SessionIndex(p)
    def test_non_object_row(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'record.jsonl'
            write_trace(p,[(0,5,0),(5,10,1)])
            good=p.read_text().splitlines()
            for value in ([],None,12,'text'):
                p.write_text('\n'.join(good[:3]+[json.dumps(value)])+'\n')
                idx=SessionIndex(p)
                self.assertIsNotNone(idx.error)
                self.assertIsNone(idx.terminal)
                self.assertEqual(idx.page(0),[(1,6,0)])
    def test_trailing_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'record.jsonl';write_trace(p,[(0,5,0),(5,10,1)])
            with p.open('a') as f:f.write('broken\n')
            idx=SessionIndex(p)
            self.assertIsNotNone(idx.error)
            self.assertIsNone(idx.terminal)
            self.assertEqual(idx.page(0),[(1,6,0),(6,11,1)])

class IntegratedTests(unittest.TestCase):
    def setUp(self):
        try:self.root=tk.Tk()
        except tk.TclError as exc:self.skipTest(str(exc))
        self.errors=[]
        self.root.report_callback_exception=lambda *e:self.errors.append(e)
        self.app=LA05App(self.root);self.root.update()
    def tearDown(self):
        if hasattr(self,'root'):
            for aid in self.root.tk.call('after','info'):
                self.root.after_cancel(aid)
            self.root.destroy()
            self.assertFalse(self.errors)
    def test_launcher_demo_language(self):
        self.app.demo();self.root.update()
        self.assertTrue(self.app.canvas.find_all())
        self.assertIn('Frekans',self.app.metrics.cget('text'))
        self.app.lang.set('EN');self.app.rebuild();self.root.update()
        self.assertIn('Frequency',self.app.metrics.cget('text'))
        self.assertEqual(len(self.app.frame.samples),1024)
    def test_real_menu_opens_workbench_and_decoder(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'uart.jsonl';write_trace(p,segments(serial([0x55])))
            state={}
            def open_workbench(window,port,language):
                obj=ProtocolWorkbench(window,port,language);state['workbench']=obj
                obj.load(p);window.update_idletasks()
                self.assertTrue(obj.canvas.find_all());self.assertEqual(obj.index.terminal,STOP)
                def open_decoder():
                    def build_decoder(win,trace,lang,provenance):
                        panel=DecoderPanel(win,trace,lang,provenance)
                        panel.baud.set('500');panel.decode()
                        state['decoded']=panel.output.get('1.0','end')
                        win.after(30,win.destroy)
                        return panel
                    try:
                        with patch('gui_la05.DecoderPanel',side_effect=build_decoder):obj.decode_page()
                        state['restored']=window.grab_current()==window
                    finally:obj.close()
                window.after(30,open_decoder)
                return obj
            with patch('gui_la05.ProtocolWorkbench',side_effect=open_workbench):
                menu=self.root.nametowidget(self.root.cget('menu'));menu.invoke(1)
            self.assertIn('"byte": 85',state['decoded']);self.assertTrue(state['restored'])
            self.assertIsNone(self.root.grab_current())
    def test_navigation_changed_file(self):
        win=tk.Toplevel(self.root);obj=ProtocolWorkbench(win,language='EN')
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'record.jsonl';write_trace(p,[(i,i+1,i%2) for i in range(260)])
            obj.load(p);self.assertEqual(obj.page_label.cget('text'),'1/3')
            obj.move(1);self.assertEqual(obj.page_label.cget('text'),'2/3')
            with p.open('a') as f:f.write('\n')
            obj.move(1);self.assertIsNone(obj.index)
            self.assertIn('Recording changed',obj.status.cget('text'))
        win.destroy()

if __name__=='__main__':unittest.main()
