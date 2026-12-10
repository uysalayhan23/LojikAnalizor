"""P4 targeted acceptance: selected multi-tool evidence and safe publication."""
import json
import os
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
import gui_la05
import service_report as report
from pulse_search import ScanCancelled
from test_protocol_center import fixture as protocol_fixture,CONFIGS
from test_industrial_timing import fixture as industrial_fixture
import protocol_center as protocol
import industrial_timing as industrial
import signal_triage as triage


class ServiceTests(unittest.TestCase):
    def test_selected_sources_and_atomic_exports(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);a=d/'bus.jsonl';b=d/'machine.jsonl';i=protocol_fixture(a);j=industrial_fixture(b)
            original={p:p.read_bytes() for p in (a,b)};seg=i.page(0);args=(seg[0][0],seg[-1][1],2,1,1,1)
            row=triage.inspect(seg,*args)['rows'][0];basket=[]
            item=report.triage_item(i,0,args,'channel',row);self.assertTrue(report.add(basket,item));self.assertFalse(report.add(basket,item))
            p=protocol.scan_all(i,CONFIGS);e=next(e for e in protocol.entries(p) if e['nack']);report.add(basket,report.protocol_item(i,p,e))
            r=industrial.scan(j,3,3,3,3,True,3,5);e=next(e for e in r['rows'] if e['status']=='unknown');report.add(basket,report.industrial_item(j,r,e))
            self.assertEqual(len(basket),3);self.assertIsNone(basket[-1]['evidence']['nominal_delay_us']);self.assertFalse(any(x['role']=='response' for x in basket[-1]['points']))
            with self.assertRaises(ValueError):report.triage_item(i,0,args,'channel',dict(row,edges=99999))
            out=d/'report.json';report.export(basket,out,'json','Case <A>','<script>unsafe</script>');data=json.loads(out.read_text());self.assertEqual(data['findings'],basket)
            html=d/'report.html';report.export(basket,html,'html','Case <A>','<script>unsafe</script>');self.assertIn('&lt;script&gt;',html.read_text());self.assertNotIn('<script>',html.read_text())
            with self.assertRaises(FileExistsError):report.export(basket,out,'json')
            with self.assertRaises(FileExistsError):report.export(basket,a,'json')
            with self.assertRaises(ScanCancelled):report.export(basket,d/'cancel.json','json',cancelled=lambda:True)
            self.assertFalse((d/'cancel.json').exists())
            b.write_bytes(original[b]+b' ')
            with self.assertRaises(ValueError):report.export(basket,d/'stale.json','json')
            self.assertFalse((d/'stale.json').exists());b.write_bytes(original[b]);self.assertEqual({p:p.read_bytes() for p in original},original)
            self.assertFalse(list(d.glob('*.partial')))

    def test_native_selected_basket_both_languages(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);a=d/'bus.jsonl';b=d/'machine.jsonl';protocol_fixture(a);industrial_fixture(b)
            original={p:p.read_bytes() for p in (a,b)};root=tk.Tk();app=gui_la05.LA05App(root);errors=[];callbacks=[]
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
                            wb.window.geometry('800x600+0+0');wb.load(str(a));root.update();wb.section_buttons['diagnostics'].invoke();root.update();self.assertTrue(wb.service_report_button.winfo_ismapped())
                            p=wb.signal_triage();root.update();p.table.selection_set(p.table.get_children()[0]);p.report_button.invoke();p.report_button.invoke();self.assertEqual(len(wb.service_findings),1)
                            p.tabs.select(p.hits.master);root.update();p.hits.selection_set(p.hits.get_children()[0]);p.report_button.invoke();p.close()
                            p=wb.protocol_center();root.update();p.enabled['SPI'].set(True);p.enabled['I2C'].set(True);p.enabled['UART'].set(True);p.duplex.set(True);p.baud.set('500');p.start();wait(lambda:p.job is None);root.update()
                            p.group.current(3);p.render();p.table.selection_set(next(iter(p.items)));p.detail();p.report_button.invoke();p.close()
                            wb.load(str(b));root.update();p=wb.industrial_timing();root.update();p.dwell.set('3');p.minimum.set('3');p.maximum.set('5');p.start();wait(lambda:p.job is None);root.update();p.table.selection_set(next(i for i,e in p.items.items() if e['status']=='unknown'));p.detail();p.report_button.invoke();p.close()
                            self.assertEqual([x['tool'] for x in wb.service_findings],['P1','P1','P2','P3']);before=tuple(wb.cursors)
                            p=wb.service_report();root.update();self.assertEqual(len(p.table.get_children()),4);self.assertEqual((p.window.winfo_width(),p.window.winfo_height()),(760,550));p.table.selection_set('3');p.detail();root.update();self.assertIn('unknown',p.details.get('1.0','end'));self.assertIn(wb.service_findings[3]['source']['sha256'],p.details.get('1.0','end'))
                            if os.environ.get('SERVICE_VISUAL_DIR'):
                                from PIL import ImageGrab
                                x,y=p.window.winfo_rootx(),p.window.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+760,y+550)).save(Path(os.environ['SERVICE_VISUAL_DIR'])/f'P4-{lang}.png')
                            p.table.selection_set('1');p.detail();p.remove_button.invoke();self.assertEqual(len(p.items),3)
                            p.title.set('Service '+lang);p.note.insert('1.0','Operator note <not evidence>')
                            for fmt,button in (('json',p.json_button),('html',p.html_button)):
                                dest=d/f'{lang}.{fmt}'
                                with patch('service_report_gui.filedialog.asksaveasfilename',return_value=str(dest)):button.invoke();wait(lambda:p.job is None);root.update()
                                self.assertTrue(dest.exists(),p.status['text']);self.assertIn('SHA256',p.status['text'])
                            self.assertEqual(len(json.loads((d/f'{lang}.json').read_text())['findings']),3)
                            if os.environ.get('SERVICE_VISUAL_DIR'):
                                for fmt in ('json','html'):(Path(os.environ['SERVICE_VISUAL_DIR'])/f'P4-example-{lang}.{fmt}').write_bytes((d/f'{lang}.{fmt}').read_bytes())
                            a.write_bytes(original[a]+b' ')
                            try:
                                dest=d/f'stale-{lang}.json'
                                with patch('service_report_gui.filedialog.asksaveasfilename',return_value=str(dest)):p.json_button.invoke();wait(lambda:p.job is None);root.update()
                                self.assertFalse(dest.exists())
                            finally:a.write_bytes(original[a])
                            p.close();self.assertEqual(tuple(wb.cursors),before);self.assertEqual({f:f.read_bytes() for f in original},original);self.assertFalse(callbacks,callbacks)
                        except BaseException as exc:errors.append(exc)
                        finally:wb.close()
                    with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):root.nametowidget(root.cget('menu')).invoke(1)
                    if errors:raise errors[0]
            finally:app.close();root.update()
