import json
import tempfile
import unittest
from pathlib import Path
from session_index import SessionIndex
from protocol_core import uart
from event_core import BASE, CHANGE, STOP, Event, event_row
from test_protocol_core import serial

class WindowTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name)/'trace.jsonl'
    def trace(self):
        states=[v | ((i%2)<<7) for i,v in enumerate(serial([85]))]
        events=[Event(BASE,1,states[0])]
        events.extend(Event(CHANGE,i+1,v) for i,v in enumerate(states[1:],1))
        events.append(Event(STOP,len(states)+1,states[-1]))
        rows=[{'type':'session','version':'LA04','period_us':100}]
        rows.extend(dict(event_row(e),sequence=i) for i,e in enumerate(events))
        self.p.write_text('\n'.join(map(json.dumps,rows))+'\n')
    def test_uart_cross_page(self):
        self.trace();idx=SessionIndex(self.p)
        self.assertEqual(len(idx.offsets),2)
        self.assertFalse(uart(idx.page(0),baud=500)[0])
        rows,issues=uart(idx.window(0,2),baud=500)
        self.assertEqual([r['byte'] for r in rows],[85]);self.assertFalse(issues)
    def test_window_bounds(self):
        self.trace();idx=SessionIndex(self.p)
        for a,n in [(-1,1),(0,0),(0,33),(0,3),(True,1),(0,True)]:
            with self.assertRaises(ValueError):idx.window(a,n)
    def test_no_block_join(self):
        row={'type':'frame','nominal_period_us':100,'samples_hex':'00'*1024}
        self.p.write_text('\n'.join(map(json.dumps,[{'type':'session','version':'LA02'},row,row]))+'\n')
        idx=SessionIndex(self.p)
        self.assertEqual(len(idx.window(0,1)),1024)
        with self.assertRaises(ValueError):idx.window(0,2)
    def test_duplicate_header(self):
        self.p.write_text('{"type":"session","version":"LA04","period_us":100,"period_us":100}\n')
        with self.assertRaises(ValueError):SessionIndex(self.p)
    def test_inconsistent_time(self):
        self.trace();rows=self.p.read_text().splitlines();r=json.loads(rows[3]);r['nominal_time_us']+=1;rows[3]=json.dumps(r)
        self.p.write_text('\n'.join(rows)+'\n');idx=SessionIndex(self.p)
        self.assertIsNotNone(idx.error);self.assertIsNone(idx.terminal);self.assertEqual(idx.count,1)
    def test_nonfinite(self):
        self.p.write_text('{"type":"session","version":"LA04","period_us":100,"note":NaN}\n')
        with self.assertRaises(ValueError):SessionIndex(self.p)
    def test_real_window_control(self):
        import tkinter as tk
        from unittest.mock import patch
        from gui_la05 import ProtocolWorkbench
        from decoder_gui import DecoderPanel
        self.trace()
        try:root=tk.Tk()
        except tk.TclError as exc:self.skipTest(str(exc))
        errors=[];root.report_callback_exception=lambda *e:errors.append(e)
        result={}
        try:
            w=ProtocolWorkbench(root,language='TR');root.update();w.load(self.p)
            w.decode_pages.set('2')
            def panel(win,trace,lang,provenance):
                p=DecoderPanel(win,trace,lang,provenance);p.baud.set('500');p.decode()
                result['text']=p.output.get('1.0','end');result['provenance']=provenance
                win.after(20,win.destroy);return p
            with patch('gui_la05.DecoderPanel',side_effect=panel):w.decode_page()
            self.assertIn('"byte": 85',result['text']);self.assertIn('pages 1–2',result['provenance'])
            self.assertFalse(errors)
        finally:
            for aid in root.tk.call('after','info'):root.after_cancel(aid)
            root.destroy()
