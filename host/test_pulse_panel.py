"""Real Tk widgets, asynchronous scan, export, navigation and modal integration."""
import csv
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from gui_la05 import ProtocolWorkbench
from pulse_panel import PulsePanel
from test_la08_integration import write_trace


class PanelTests(unittest.TestCase):
    def setUp(self):
        try:self.root=tk.Tk()
        except tk.TclError as exc:self.skipTest(str(exc))
        self.errors=[]
        self.root.report_callback_exception=lambda *e:self.errors.append(e)
        self.d=tempfile.TemporaryDirectory();self.addCleanup(self.d.cleanup)
        self.path=Path(self.d.name)/'pulse.jsonl'
        # CH8 transitions put CH1 pulse across page boundary.
        trace=[(i,i+1,(1 if 2<=i<140 else 0)|((i%2)<<7)) for i in range(150)]
        write_trace(self.path,trace)

    def tearDown(self):
        if hasattr(self,'root'):
            for timer in self.root.tk.call('after','info'):self.root.tk.call('after','cancel',timer)
            self.root.destroy()
            self.assertFalse(self.errors)

    def wait(self,panel):
        deadline=time.monotonic()+4
        while panel.job is not None and time.monotonic()<deadline:
            self.root.update();time.sleep(.01)
        self.assertIsNone(panel.job)

    def test_search_export_navigate(self):
        for lang in ('TR','EN'):
            wbwin=tk.Toplevel(self.root);wb=ProtocolWorkbench(wbwin,language=lang);wb.load(self.path)
            win=tk.Toplevel(wbwin);panel=PulsePanel(win,wb);self.root.update()
            panel.channel.set('1');panel.level.set('high');panel.minimum.set('13800');panel.maximum.set('13800')
            panel.run.invoke();self.wait(panel)
            self.assertEqual(panel.result['hits'],[(1,1,0,1,3,141,13800)])
            self.assertIn('Eşleşme' if lang=='TR' else 'Matches',panel.info.cget('text'))
            self.assertEqual(len(panel.table.get_children()),1)
            dest=Path(self.d.name)/(lang+'.csv')
            with patch('pulse_panel.filedialog.asksaveasfilename',return_value=str(dest)):panel.save.invoke()
            with dest.open(encoding='utf-8-sig',newline='') as f:row=next(csv.DictReader(f))
            self.assertEqual(row['nominal_duration_us'],'13800');self.assertEqual(row['end_page'],'2')
            old=dest.read_bytes()
            with patch('pulse_panel.filedialog.asksaveasfilename',return_value=str(dest)),patch('pulse_panel.messagebox.showerror') as error:
                panel.save.invoke();error.assert_called_once()
            self.assertEqual(dest.read_bytes(),old)
            panel.table.selection_set('0');panel.go.invoke();self.root.update()
            self.assertEqual(wb.page_no,0);self.assertEqual(wb.channel.get(),1);self.assertEqual(wb.cursors,[3,129])
            self.assertFalse(win.winfo_exists());wbwin.destroy()

    def test_modal_button_restores_grab(self):
        win=tk.Toplevel(self.root);wb=ProtocolWorkbench(win,language='EN');wb.load(self.path);win.grab_set()
        opened=[]
        def build(child,workbench):
            p=PulsePanel(child,workbench);opened.append(p);child.after(30,p.close);return p
        with patch('gui_la05.PulsePanel',side_effect=build):
            wb.controls[-1].invoke()
        self.assertEqual(len(opened),1);self.assertEqual(win.grab_current(),win)

    def test_invalid_bounds_cancel(self):
        win=tk.Toplevel(self.root);wb=ProtocolWorkbench(win,language='EN');wb.load(self.path)
        child=tk.Toplevel(win);p=PulsePanel(child,wb)
        p.minimum.set('500');p.maximum.set('100');p.start();self.wait(p)
        self.assertIsNone(p.result);self.assertIn('Invalid pulse search bounds',p.info.cget('text'))
        p.minimum.set('100');p.maximum.set('1000')
        from pulse_search import ScanCancelled
        def cancel(*args,**kwargs):
            while not kwargs['cancelled']():time.sleep(.005)
            raise ScanCancelled()
        with patch('pulse_panel.search',side_effect=cancel):
            p.start();p.stop.set();self.wait(p)
        self.assertIsNone(p.result);self.assertEqual(p.info.cget('text'),'Cancelled');p.close()

if __name__=='__main__':unittest.main()
