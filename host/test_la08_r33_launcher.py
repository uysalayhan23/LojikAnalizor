"""Real LA05 Tk entry point and its six diagnostic routes, no import shims."""
import gc
import tempfile
import time
import tkinter as tk
from tkinter import ttk
import unittest
from pathlib import Path
from gui import App
from gui_la05 import LA05App, ProtocolWorkbench
from signal_order_gui import SignalOrderPanel
import test_signal_order_record as fixtures


def descendants(win, cls):
    return [item for child in win.winfo_children()
            for item in ([child] if isinstance(child, cls) else []) + descendants(child, cls)]


def button(win, label):
    return next(w for w in descendants(win, ttk.Button) if w.cget('text') == label)


class LauncherTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'trace.jsonl'
        self.root=tk.Tk();self.errors=[]
        self.root.report_callback_exception=lambda *args:self.errors.append(args[1])
        self.addCleanup(self.cleanup)

    def cleanup(self):
        for timer in self.root.tk.splitlist(self.root.tk.call('after','info')):
            self.root.tk.call('after','cancel',timer)
        self.root.destroy();gc.collect()
        self.assertEqual(self.errors,[])

    def wait(self,predicate):
        end=time.monotonic()+5
        while not predicate() and time.monotonic()<end:
            self.root.update();time.sleep(.005)
        self.assertTrue(predicate(),'Timed out waiting for actual Tk result')

    def record(self,states):
        fixtures.RecordOrderTests.record(self,states)

    def workbench(self,lang='TR'):
        win=tk.Toplevel(self.root);wb=ProtocolWorkbench(win,language=lang)
        win.grab_set();wb.load(self.path);self.root.update()
        self.assertIsNotNone(wb.index)
        return wb

    def modal(self,wb,label,exercise):
        errors=[]
        def inside():
            child=None
            try:
                child=next(w for w in wb.window.winfo_children() if isinstance(w,tk.Toplevel))
                self.assertEqual(child.grab_current(),child)
                exercise(child)
            except BaseException as exc:errors.append(exc)
            finally:
                if child is not None and child.winfo_exists():
                    command=child.protocol('WM_DELETE_WINDOW')
                    if command:child.tk.call(command)
                    else:child.destroy()
        self.root.after(50,inside)
        button(wb.window,label).invoke()
        if errors:raise errors[0]
        self.assertEqual(wb.window.grab_current(),wb.window)

    def test_actual_app_menu(self):
        app=LA05App(self.root);self.assertIsInstance(app,App)
        app.demo();self.assertGreater(len(app.canvas.find_all()),0)
        menu=self.root.nametowidget(self.root.cget('menu'))
        errors=[]
        def inspect():
            child=None
            try:
                child=next(w for w in self.root.winfo_children() if isinstance(w,tk.Toplevel))
                labels=[b.cget('text') for b in descendants(child,ttk.Button)]
                for label in ('Çok adımlı sinyal sırası','Kanal tepki süresi','Protokol çözümleme','Kayıt geneli UART','Kayıt geneli SPI/I2C','Darbe ara / CSV'):
                    self.assertIn(label,labels)
                self.assertEqual(child.grab_current(),child)
            except BaseException as exc:errors.append(exc)
            finally:
                if child is not None:child.tk.call(child.protocol('WM_DELETE_WINDOW'))
        self.root.after(50,inspect);menu.invoke(0)
        if errors:raise errors[0]
        self.assertFalse(any(isinstance(w,tk.Toplevel) for w in self.root.winfo_children()))

    def test_sequence_response_pulse_routes(self):
        self.record([0]*127+[1,1,3,7,0,0]);wb=self.workbench()
        def sequence(child):
            run=button(child,'Doğrula');run.invoke()
            tables=descendants(child,ttk.Treeview);self.assertEqual(len(tables),2)
            self.wait(lambda:bool(tables[0].get_children()))
            self.assertEqual(tables[0].item('0','values')[0],'Uygun')
            tables[0].selection_set('0');tables[0].event_generate('<<TreeviewSelect>>');self.root.update()
            self.assertEqual(len(tables[1].get_children()),3)
            tables[1].selection_set('2');tables[1].event_generate('<<TreeviewSelect>>');self.root.update()
            button(child,'Dalga biçimine git').invoke()
        self.modal(wb,'Çok adımlı sinyal sırası',sequence)
        self.assertEqual((wb.page_no,wb.cursors,wb.channel.get()),(1,[131,131],3))
        def response(child):
            button(child,'Ölç').invoke();table=descendants(child,ttk.Treeview)[0]
            self.wait(lambda:bool(table.get_children()));self.assertEqual(table.item('0','values')[0],'Eşleşen')
            table.selection_set('0');table.event_generate('<<TreeviewSelect>>');self.root.update()
            button(child,'Yanıta git').invoke()
        self.modal(wb,'Kanal tepki süresi',response)
        self.assertEqual((wb.page_no,wb.cursors,wb.channel.get(),wb.target.get()),(1,[130,130],1,2))
        def pulse(child):
            button(child,'Ara').invoke();table=next(t for t in descendants(child,ttk.Treeview) if 'duration' in t['columns'])
            self.wait(lambda:bool(table.get_children()));self.assertGreaterEqual(len(table.get_children()),3)
            table.selection_set('0');button(child,'Başlangıca git').invoke()
        self.modal(wb,'Darbe ara / CSV',pulse)
        self.assertGreater(len(wb.canvas.find_all()),0)

    def test_real_uart_and_page_decoder(self):
        bits=[0]+[(0xA5>>i)&1 for i in range(8)]+[1]
        self.record([1]*20+[v for bit in bits for v in [bit]*20]+[1]*20)
        wb=self.workbench('EN')
        def uart(child):
            baud=next(e for e in descendants(child,ttk.Entry) if e.get()=='300')
            baud.delete(0,'end');baud.insert(0,'500');button(child,'Search').invoke()
            table=descendants(child,ttk.Treeview)[0]
            self.wait(lambda:bool(table.get_children()));self.assertEqual(table.item('0','values')[3],'0xA5')
            table.selection_set('0');table.event_generate('<<TreeviewSelect>>');self.root.update()
            button(child,'Go to stop sample').invoke()
        self.modal(wb,'Recording-wide UART',uart)
        self.assertEqual(wb.cursors,[211,211]);wb.page_no=0;wb.load_page();wb.decode_pages.set(str(len(wb.index.offsets)))
        def decoder(child):
            baud=next(e for e in descendants(child,ttk.Entry) if e.get()=='300')
            baud.delete(0,'end');baud.insert(0,'500');button(child,'Decode').invoke()
            output=descendants(child,tk.Text)[0].get('1.0','end')
            self.assertIn('Complete frames: 1',output);self.assertIn('"byte": 165',output)
        self.modal(wb,'Protocol decode',decoder)

    def test_real_spi_and_context(self):
        wave=[4]*40+[0]*40
        for bit in range(7,-1,-1):
            data=2*((0xA5>>bit)&1);wave += [data]*40+[data|1]*40+[data]*40
        wave += [4]*40;self.record(wave);wb=self.workbench('EN')
        def spi(child):
            button(child,'Search recording').invoke();table=descendants(child,ttk.Treeview)[0]
            self.wait(lambda:bool(table.get_children()));self.assertIn('MOSI: A5',table.item('0','values')[3])
            table.selection_set('0');table.event_generate('<<TreeviewSelect>>');self.root.update()
            button(child,'8-channel context').invoke();detail=descendants(child,tk.Text)[0]
            self.wait(lambda:'CH8:' in detail.get('1.0','end'))
            button(child,'Go to end').invoke()
        self.modal(wb,'Recording-wide SPI/I2C',spi)
        self.assertEqual(wb.cursors,[1041,1041])

    def test_close_active_sequence(self):
        self.record([0,1,3,7]*5000);wb=self.workbench('EN')
        win=tk.Toplevel(wb.window);panel=SignalOrderPanel(win,wb);panel.start();job=panel.job
        self.assertIsNotNone(job);panel.close()
        self.wait(lambda:not win.winfo_exists());self.assertFalse(job.is_alive())
