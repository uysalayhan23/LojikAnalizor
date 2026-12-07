import csv
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from gui_la05 import ProtocolWorkbench
from pulse_panel import PulsePanel
from pulse_search import ScanCancelled
from test_la08_integration import write_trace


class PageGuiTests(unittest.TestCase):
    def setUp(self):
        try:self.root=tk.Tk()
        except tk.TclError as exc:self.skipTest(str(exc))
        self.errors=[];self.root.report_callback_exception=lambda *e:self.errors.append(e)
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'trace.jsonl'
        write_trace(self.path,[(i,i+1,255 if i%2 else 0) for i in range(300)])

    def tearDown(self):
        if hasattr(self,'root'):
            for timer in self.root.tk.call('after','info'):self.root.tk.call('after','cancel',timer)
            self.root.destroy();self.assertFalse(self.errors)

    def wait(self,p):
        deadline=time.monotonic()+5
        while p.job is not None and time.monotonic()<deadline:
            self.root.update();time.sleep(.01)
        self.assertIsNone(p.job)

    def panel(self,lang):
        parent=tk.Toplevel(self.root);wb=ProtocolWorkbench(parent,language=lang);wb.load(self.path)
        win=tk.Toplevel(parent);p=PulsePanel(win,wb);self.root.update()
        p.run.invoke();self.wait(p);self.assertGreater(p.result['matches'],2000)
        return p

    def test_next_previous_direct_and_navigation(self):
        for lang in ('TR','EN'):
            p=self.panel(lang);snap=p.result
            p.next_page.invoke();self.wait(p)
            self.assertEqual(p.result_page_no,2);self.assertEqual(len(p.visible_hits),1000)
            self.assertIn('1001–2000',p.page_info.cget('text'))
            p.prev_page.invoke();self.wait(p);self.assertEqual(p.visible_hits,snap['hits'])
            p.channel.set('1');p.page_text.set('3');p.jump_page.invoke();self.wait(p)
            self.assertEqual(p.result_page_no,3);self.assertEqual(len(p.visible_hits),snap['matches']-2000)
            self.assertIs(p.result,snap);self.assertEqual(str(p.next_page.cget('state')),'disabled')
            dest=self.path.with_name(lang+'.csv')
            with patch('pulse_panel.filedialog.asksaveasfilename',return_value=str(dest)):p.save.invoke()
            with dest.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),1000);self.assertEqual(int(rows[0]['start_tick']),snap['hits'][0][4])
            p.page_text.set('999');p.jump_page.invoke();self.assertEqual(p.result_page_no,3)
            self.assertIn(p.t('Geçersiz sonuç sayfası','Invalid result page'),p.info.cget('text'))
            hit=p.visible_hits[-1];p.table.selection_set(str(len(p.visible_hits)-1))
            (p.end if lang=='TR' else p.go).invoke();self.root.update()
            self.assertEqual(p.wb.page_no,hit[3] if lang=='TR' else hit[2]);self.assertEqual(p.wb.channel.get(),hit[0])
            self.assertEqual(p.wb.cursors,[max(hit[4],p.wb.segments[0][0]),min(hit[5],p.wb.segments[-1][1])]);self.assertFalse(p.win.winfo_exists())

    def test_cancel_then_source_change_keeps_page(self):
        p=self.panel('EN');snap=p.result;old=p.visible_hits
        def slow(index,snapshot,page,cancelled,progress):
            progress(1,3,100)
            while not cancelled():time.sleep(.005)
            raise ScanCancelled()
        with patch('pulse_panel.result_page',side_effect=slow):
            p.next_page.invoke();deadline=time.monotonic()+4
            while 'recording page 1/3' not in p.info.cget('text') and time.monotonic()<deadline:self.root.update();time.sleep(.01)
            self.assertIn('recording page 1/3',p.info.cget('text'));p.stop.set();self.wait(p)
        self.assertEqual(p.info.cget('text'),'Cancelled');self.assertIs(p.visible_hits,old);self.assertIs(p.result,snap)
        with self.path.open('ab') as f:f.write(b' ')
        p.next_page.invoke();self.wait(p);self.assertIn('Recording changed',p.info.cget('text'))
        self.assertEqual(p.result_page_no,1);self.assertIs(p.visible_hits,old);p.close()

    def test_close_during_page(self):
        p=self.panel('TR')
        def slow(index,snapshot,page,cancelled,progress):
            while not cancelled():time.sleep(.005)
            raise ScanCancelled()
        with patch('pulse_panel.result_page',side_effect=slow):
            p.next_page.invoke();p.close();deadline=time.monotonic()+4
            while p.win.winfo_exists() and time.monotonic()<deadline:self.root.update();time.sleep(.01)
        self.assertFalse(p.win.winfo_exists());self.assertIsNone(p.job)

if __name__=='__main__':unittest.main()
