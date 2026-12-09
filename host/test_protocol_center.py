"""One product acceptance: existing engines, shared filters and verified LA05 jump."""
import os
import tempfile
import time
import unittest
from pathlib import Path
import tkinter as tk
from unittest.mock import patch
import gui_la05
from protocol_center import scan_all,entries,select,location
from diagnostic_jump import prepare
from pulse_search import ScanCancelled
from session_index import SessionIndex
from test_wave_pair_focus_report import write_events

CONFIGS=(('SPI',(0,1,2,3),0,False,300),('I2C',(4,5),0,False,300),('UART',(6,),0,False,500))


def fixture(path):
    spi=[4]*40
    def spi_word(tx,rx,half=30):
        spi.extend([0]*30)
        for i in range(7,-1,-1):
            state=((tx>>i)&1)*2+((rx>>i)&1)*8
            spi.extend([state]*half+[state|1]*half+[state]*half)
        spi.extend([4]*40)
    spi_word(0xA5,0x69);spi_word(0x01,0x02,5)
    i2c=[3]*40
    def i2c_word(values):
        i2c.extend([1]*30+[0]*30)
        for value,ack in values:
            for bit in [(value>>i)&1 for i in range(7,-1,-1)]+[int(not ack)]:
                d=bit*2;i2c.extend([d]*30+[d|1]*30+[d]*30)
        i2c.extend([0]*30+[1]*30+[3]*40)
    i2c_word([(0xA0,True),(0x5A,False)])
    i2c_word([(0xA1,True),(0x69,False)])
    i2c.extend([1]*30+[0]*30) # incomplete final transaction
    uart=[1]*40
    def uart_word(value,stop):
        for bit in [0]+[(value>>i)&1 for i in range(8)]+[stop]:uart.extend([bit]*20)
        uart.extend([1]*40)
    uart_word(0x41,1);uart_word(0,0);uart_word(0x69,1)
    count=max(map(len,(spi,i2c,uart)));spi.extend([4]*(count-len(spi)));i2c.extend([i2c[-1]]*(count-len(i2c)));uart.extend([1]*(count-len(uart)))
    states=[a|(b<<4)|(c<<6) for a,b,c in zip(spi,i2c,uart)]
    changes=[(i+1,s) for i,s in enumerate(states) if i==0 or states[i-1]!=s]
    write_events(path,changes)
    return SessionIndex(str(path))


class CenterTests(unittest.TestCase):
    def test_shared_engines_filters_and_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'mixed.jsonl';idx=fixture(path);original=path.read_bytes()
            snap=scan_all(idx,CONFIGS);rows=entries(snap)
            self.assertEqual(set(snap['results']),{'SPI','I2C','UART'})
            self.assertEqual([r['complete'] for r in snap['results'].values()],[1,2,2])
            self.assertTrue(all(r['issue_count']>=1 for r in snap['results'].values()))
            self.assertEqual(len(select(rows,byte=0x69)),3)
            self.assertEqual(len(select(rows,'I2C','nack',address=0x50)),2)
            self.assertEqual(len(select(rows,'UART','warning',warning='framing')),1)
            self.assertEqual(len(select(rows,group='data')),5)
            self.assertEqual(select(rows,group='warning',byte=0x69),[])
            self.assertEqual(select(rows,'SPI',byte=0x69)[0]['raw']['mosi'],[0xA5])
            self.assertEqual(select(rows,'SPI',byte=0x69)[0]['raw']['miso'],[0x69])
            for row in rows:
                jump=location(idx,snap,row);self.assertEqual(prepare(jump)[0].signature,idx.signature)
            for row in select(rows,group='data'):
                j=location(idx,snap,row,True);self.assertEqual((j.page,j.tick),row['end']);prepare(j)
            with self.assertRaises(ValueError):location(idx,snap,select(rows,group='warning')[0],True)
            short=scan_all(idx,CONFIGS,limit=1);self.assertEqual(sum(len(r['rows']) for r in short['results'].values()),3);self.assertEqual(sum(r['matches'] for r in short['results'].values()),5)
            with self.assertRaises(ScanCancelled):scan_all(idx,CONFIGS,cancelled=lambda:True)
            with self.assertRaises(ValueError):scan_all(idx,CONFIGS+CONFIGS)
            with self.assertRaises(ValueError):select(rows,byte=256)
            j=location(idx,snap,rows[0]);path.write_bytes(original+b' ')
            with self.assertRaises(ValueError):location(idx,snap,rows[0])
            with self.assertRaises(ValueError):prepare(j)

    def test_native_both_languages(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'mixed.jsonl';fixture(path);original=path.read_bytes();root=tk.Tk();app=gui_la05.LA05App(root);errors=[];callbacks=[]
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
                            wb.window.geometry('800x600+0+0');wb.load(str(path));root.update();wb.section_buttons['diagnostics'].invoke();root.update();self.assertTrue(wb.protocol_center_button.winfo_ismapped());self.assertTrue(wb.triage_button.winfo_ismapped())
                            from protocol_center_gui import open_center
                            panels=[]
                            def launch(owner):
                                p=open_center(owner);panels.append(p);return p
                            with patch('protocol_center_gui.open_center',side_effect=launch):wb.protocol_center_button.invoke()
                            p=panels[0];root.update()
                            for v in p.enabled.values():v.set(True)
                            p.duplex.set(True);p.baud.set('500');p.run_button.invoke();wait(lambda:p.job is None);root.update();self.assertIsNotNone(p.snapshot,p.summary['text']);self.assertEqual(len(select(p.records,group='data')),5)
                            self.assertEqual((p.window.winfo_width(),p.window.winfo_height()),(760,550));self.assertGreaterEqual(p.filter_button.winfo_width(),p.filter_button.winfo_reqwidth())
                            p.byte.set('69');p.filter_button.invoke();self.assertEqual(len(p.items),3)
                            p.byte.set('');p.group.current(3);p.address.set('50');p.render();self.assertEqual(len(p.items),2)
                            item=next(iter(p.items));p.table.selection_set(item);p.detail();self.assertIn('NACK',p.details.get('1.0','end'));self.assertIn(p.snapshot['sha256'],p.details.get('1.0','end'))
                            if os.environ.get('CENTER_VISUAL_DIR'):
                                from PIL import ImageGrab
                                p.group.current(0);p.address.set('');p.render();p.table.selection_set(next(i for i,e in p.items.items() if e['nack']));p.detail();root.update();x,y=p.window.winfo_rootx(),p.window.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+760,y+550)).save(Path(os.environ['CENTER_VISUAL_DIR'])/f'P2-{lang}.png')
                            p.group.current(2);p.protocol.current(3);p.warning.set('framing');p.render();self.assertEqual(len(p.items),1)
                            p.protocol.current(2);p.warning.set('kesilmiş' if lang=='TR' else 'truncated');p.render();self.assertEqual(len(p.items),1)
                            item=next(iter(p.items));e=p.items[item];self.assertGreater(e['page'],0);p.table.selection_set(item);p.detail();self.assertEqual(str(p.end_jump['state']),'disabled');before=tuple(wb.cursors);p.start_jump.invoke();root.update();self.assertEqual(tuple(wb.cursors),before);self.assertEqual((wb.pending_jump.page,wb.pending_jump.tick),(e['page'],e['tick']));wb.jump_apply.invoke();wait(lambda:wb.worker is None);root.update();self.assertEqual(wb.cursors[0],e['tick']);self.assertEqual(wb.page_no,e['page']);self.assertIsNone(wb.pending_jump)
                            p=wb.protocol_center();root.update();p.baud.set('500');p.run_button.invoke();wait(lambda:p.job is None);root.update();item=next(i for i,e in p.items.items() if e['group']=='data');p.table.selection_set(item);p.detail();e=p.items[item];p.end_jump.invoke();root.update();self.assertEqual((wb.pending_jump.page,wb.pending_jump.tick),e['end']);wb.discard_jump();self.assertIsNone(wb.pending_jump)
                            p=wb.protocol_center();root.update();p.baud.set('500');p.run_button.invoke();wait(lambda:p.job is None);root.update();p.table.selection_set(next(iter(p.items)));p.detail();path.write_bytes(original+b' ')
                            try:p.start_jump.invoke();self.assertIsNone(wb.pending_jump);self.assertTrue(p.window.winfo_exists())
                            finally:path.write_bytes(original);p.close()
                            self.assertEqual(path.read_bytes(),original);self.assertFalse(callbacks,callbacks)
                        except BaseException as exc:errors.append(exc)
                        finally:wb.close()
                    with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):root.nametowidget(root.cget('menu')).invoke(1)
                    if errors:raise errors[0]
            finally:app.close();root.update()
