"""LA05 launcher preserves LA04 workflow and adds a page decoder."""
import tkinter as tk
from tkinter import ttk,messagebox
from gui_la04 import IntegratedApp,Workbench
from decoder_gui import DecoderPanel
from pulse_panel import PulsePanel
from decoder_scan_gui import DecoderScanPanel
from uart_scan_gui import UARTScanPanel
from response_gui import ResponsePanel
from signal_order_gui import open_signal_order
from level_rule_gui import open_level_rule
from multi_rule_gui import open_multi_rule
from rule_profile_gui import open_profile_tool
from state_matrix_gui import open_state_matrix
from transition_reference_gui import open_reference
from dwell_workbench import open_dwell
from cycle_diagnosis_gui import CycleApp
from cycle_reference_gui import open_cycle_reference
from multi_cycle_reference_gui import open_multi_cycle

class ProtocolWorkbench(Workbench):
    def __init__(self,window,port='',language='TR'):
        super().__init__(window,port,language)
        diagnostics=ttk.Frame(window);diagnostics.pack(fill='x')
        response=ttk.Button(diagnostics,text=self.t('Kanal tepki süresi','Channel response timing'),command=self.response_scan)
        response.pack(side='left',padx=4);self.controls.append(response)
        sequence=ttk.Button(diagnostics,text=self.t('Çok adımlı sinyal sırası','Multi-step signal order'),command=lambda:open_signal_order(self))
        sequence.pack(side='left',padx=4);self.controls.append(sequence)
        level=ttk.Button(diagnostics,text=self.t('Seviye koşulu','Level rule'),command=lambda:open_level_rule(self))
        level.pack(side='left',padx=4);self.controls.append(level)
        multi=ttk.Button(diagnostics,text=self.t('Çoklu kural teşhisi','Multi-rule diagnosis'),command=lambda:open_multi_rule(self))
        multi.pack(side='left',padx=4);self.controls.append(multi)
        advanced=ttk.Frame(window);advanced.pack(fill='x')
        profile=ttk.Button(advanced,text=self.t('Makine teşhis profilleri','Machine diagnosis profiles'),command=lambda:open_profile_tool(self))
        profile.pack(side='left',padx=4);self.controls.append(profile)
        matrix=ttk.Button(advanced,text=self.t('Durum ve geçiş teşhisi','State and transition diagnosis'),command=lambda:open_state_matrix(self))
        matrix.pack(side='left',padx=4);self.controls.append(matrix)
        reference=ttk.Button(advanced,text=self.t('Referans geçiş teşhisi','Reference transition diagnosis'),command=lambda:open_reference(self))
        reference.pack(side='left',padx=4);self.controls.append(reference)
        cycles=ttk.Frame(window);cycles.pack(fill='x')
        for tr,en,command in (
            ('Süre referansı ve sapma teşhisi','Dwell reference diagnosis',lambda:open_dwell(self)),
            ('Makine çevrim teşhisi','Machine cycle diagnosis',self.cycle_scan),
            ('Referans çevrim öğrenme','Cycle reference learning',lambda:open_cycle_reference(self)),
            ('Çoklu kayıt çevrim referansı','Multi-record cycle reference',lambda:open_multi_cycle(self)),
        ):
            button=ttk.Button(cycles,text=self.t(tr,en),command=command)
            button.pack(side='left',padx=4);self.controls.append(button)
        selection=ttk.Frame(window);selection.pack(fill='x')
        self.decode_pages=tk.StringVar(window,value='1')
        ttk.Label(selection,text=self.t('Çözümleme sayfası (1–32)','Decode pages (1–32)')).pack(side='left')
        self.page_count=ttk.Combobox(selection,textvariable=self.decode_pages,values=tuple(range(1,33)),width=4,state='readonly')
        self.page_count.pack(side='left')
        button=ttk.Button(selection,text=self.t('Protokol çözümleme','Protocol decode'),command=self.decode_page)
        button.pack(side='left',fill='x',expand=True);self.controls.append(button)
        uart=ttk.Button(selection,text=self.t('Kayıt geneli UART','Recording-wide UART'),command=self.uart_scan)
        uart.pack(side='left',padx=4);self.controls.append(uart)
        scan=ttk.Button(selection,text=self.t('Kayıt geneli SPI/I2C','Recording-wide SPI/I2C'),command=self.decoder_scan)
        scan.pack(side='left',padx=4);self.controls.append(scan)
        pulse=ttk.Button(selection,text=self.t("Darbe ara / CSV","Pulse search / CSV"),command=self.pulse_search)
        pulse.pack(side="left",padx=4);self.controls.append(pulse)
    def cycle_scan(self):
        if self.worker or self.index is None:return
        parent=self.window;previous=parent.grab_current()
        child=tk.Toplevel(parent);child.transient(parent)
        try:
            CycleApp(child,'TR' if self.tr else 'EN',str(self.index.path))
            child.grab_set();parent.wait_window(child)
        finally:
            if child.winfo_exists():child.destroy()
            if previous is not None and previous.winfo_exists():previous.grab_set()
    def response_scan(self):
        if self.worker or not self.index:return
        win=tk.Toplevel(self.window);win.transient(self.window)
        ResponsePanel(win,self)
        win.grab_set();self.window.wait_window(win);self.window.grab_set()
    def uart_scan(self):
        if self.worker or not self.index:return
        win=tk.Toplevel(self.window);win.transient(self.window)
        UARTScanPanel(win,self)
        win.grab_set();self.window.wait_window(win);self.window.grab_set()
    def decoder_scan(self):
        if self.worker or not self.index:return
        win=tk.Toplevel(self.window);win.transient(self.window)
        DecoderScanPanel(win,self)
        win.grab_set();self.window.wait_window(win);self.window.grab_set()
    def pulse_search(self):
        if self.worker or not self.index:return
        win=tk.Toplevel(self.window);win.transient(self.window)
        PulsePanel(win,self)
        win.grab_set();self.window.wait_window(win);self.window.grab_set()
    def decode_page(self):
        if self.worker or not self.segments or not self.index:return
        try:
            pages=int(self.decode_pages.get())
            segments=self.index.window(self.page_no,pages)
        except (ValueError,OSError,KeyError,TypeError) as exc:
            messagebox.showerror('LA05',str(exc),parent=self.window);return
        win=tk.Toplevel(self.window);win.transient(self.window)
        DecoderPanel(win,segments,'TR' if self.tr else 'EN',self.status.cget('text')+f' | pages {self.page_no+1}–{self.page_no+pages}')
        # Restore the existing modal grab after the child closes.
        win.grab_set();self.window.wait_window(win);self.window.grab_set()

class LA05App(IntegratedApp):
    def events_window(self):
        if self.worker:
            messagebox.showwarning('LA05','Stop LA02 capture first / Önce LA02 kaydını durdurun');return
        win=tk.Toplevel(self.root);win.transient(self.root);win.grab_set()
        ProtocolWorkbench(win,self.port.get(),self.lang.get());self.root.wait_window(win)

if __name__=='__main__':
    root=tk.Tk();LA05App(root);root.mainloop()
