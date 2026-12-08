"""LA05 launcher preserves LA04 workflow and adds a page decoder."""
import tkinter as tk
from tkinter import ttk,messagebox
from gui_la04 import IntegratedApp,Workbench
from importlib import import_module

# Load a diagnostic tool only when requested. Preserve the original public
# names (including existing callers that import or patch them).
_TOOLS = {
    'DecoderPanel': 'decoder_gui',
    'PulsePanel': 'pulse_panel',
    'DecoderScanPanel': 'decoder_scan_gui',
    'UARTScanPanel': 'uart_scan_gui',
    'ResponsePanel': 'response_gui',
    'open_signal_order': 'signal_order_gui',
    'open_level_rule': 'level_rule_gui',
    'open_multi_rule': 'multi_rule_gui',
    'open_profile_tool': 'rule_profile_gui',
    'open_state_matrix': 'state_matrix_gui',
    'open_reference': 'transition_reference_gui',
    'open_dwell': 'dwell_workbench',
    'CycleApp': 'cycle_diagnosis_gui',
    'open_cycle_reference': 'cycle_reference_gui',
    'open_multi_cycle': 'multi_cycle_reference_gui',
}


def __getattr__(name):
    if name not in _TOOLS:
        raise AttributeError(name)
    tool=getattr(import_module(_TOOLS[name]),name)
    globals()[name]=tool
    return tool


def _resolve(name):
    return globals()[name] if name in globals() else __getattr__(name)


class ProtocolWorkbench(Workbench):
    def __init__(self,window,port='',language='TR'):
        super().__init__(window,port,language)
        window.title('LA05 — '+self.t('Olay ve çevrim teşhisi','Event and cycle diagnosis'))
        window.geometry(f'{min(1180,window.winfo_screenwidth()-40)}x{min(800,window.winfo_screenheight()-80)}')
        diagnostics=ttk.Frame(window);diagnostics.pack(fill='x',before=self.canvas)
        response=ttk.Button(diagnostics,text=self.t('Kanal tepki süresi','Channel response timing'),command=self.response_scan)
        response.pack(side='left',padx=4);self.controls.append(response)
        sequence=ttk.Button(diagnostics,text=self.t('Çok adımlı sinyal sırası','Multi-step signal order'),command=lambda:self.open_tool('open_signal_order'))
        sequence.pack(side='left',padx=4);self.controls.append(sequence)
        level=ttk.Button(diagnostics,text=self.t('Seviye koşulu','Level rule'),command=lambda:self.open_tool('open_level_rule'))
        level.pack(side='left',padx=4);self.controls.append(level)
        multi=ttk.Button(diagnostics,text=self.t('Çoklu kural teşhisi','Multi-rule diagnosis'),command=lambda:self.open_tool('open_multi_rule'))
        multi.pack(side='left',padx=4);self.controls.append(multi)
        advanced=ttk.Frame(window);advanced.pack(fill='x',before=self.canvas)
        profile=ttk.Button(advanced,text=self.t('Makine teşhis profilleri','Machine diagnosis profiles'),command=lambda:self.open_tool('open_profile_tool'))
        profile.pack(side='left',padx=4);self.controls.append(profile)
        matrix=ttk.Button(advanced,text=self.t('Durum ve geçiş teşhisi','State and transition diagnosis'),command=lambda:self.open_tool('open_state_matrix'))
        matrix.pack(side='left',padx=4);self.controls.append(matrix)
        reference=ttk.Button(advanced,text=self.t('Referans geçiş teşhisi','Reference transition diagnosis'),command=lambda:self.open_tool('open_reference'))
        reference.pack(side='left',padx=4);self.controls.append(reference)
        cycles=ttk.LabelFrame(window,text=self.t('Çevrim teşhisi','Cycle diagnosis'),padding=3);cycles.pack(fill='x',before=self.canvas)
        for i,(tr,en,command) in enumerate((
            ('Süre referansı ve sapma teşhisi','Dwell reference diagnosis',lambda:self.open_tool('open_dwell')),
            ('Makine çevrim teşhisi','Machine cycle diagnosis',self.cycle_scan),
            ('Referans çevrim öğrenme','Cycle reference learning',lambda:self.open_tool('open_cycle_reference')),
            ('Çoklu kayıt çevrim referansı','Multi-record cycle reference',lambda:self.open_tool('open_multi_cycle')),
        )):
            button=ttk.Button(cycles,text=self.t(tr,en),command=command)
            button.grid(row=i//2,column=i%2,sticky='ew',padx=3,pady=1);self.controls.append(button)
        cycles.columnconfigure(0,weight=1);cycles.columnconfigure(1,weight=1)
        ttk.Label(cycles,text=self.t('Kayıt aç → Çoklu kayıt çevrim referansı → Adım süreleri → Trend raporu → Gecikme yükü → Matris → Kritik olaylar.','Open recording → Multi-record cycle reference → Step timing → Trend report → Delay burden → Matrix → Critical events.'),wraplength=1000,justify='left').grid(row=2,column=0,columnspan=2,sticky='w',padx=3)
        selection=ttk.Frame(window);selection.pack(fill='x',before=self.canvas)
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
    def resolve_tool(self,name):
        try:return _resolve(name)
        except (ImportError,AttributeError) as exc:
            messagebox.showerror('LA05',self.t('Analiz aracı yüklenemedi: ','Analysis tool unavailable: ')+name+'\n'+str(exc),parent=self.window)
            return None
    def open_tool(self,name):
        if self.worker or self.index is None:return
        tool=self.resolve_tool(name)
        if tool is not None:tool(self)
    def cycle_scan(self):
        if self.worker or self.index is None:return
        tool=self.resolve_tool('CycleApp')
        if tool is None:return
        parent=self.window;previous=parent.grab_current()
        child=tk.Toplevel(parent);child.transient(parent)
        try:
            tool(child,'TR' if self.tr else 'EN',str(self.index.path))
            child.grab_set();parent.wait_window(child)
        finally:
            if child.winfo_exists():child.destroy()
            if previous is not None and previous.winfo_exists():previous.grab_set()
    def response_scan(self):
        if self.worker or not self.index:return
        tool=self.resolve_tool('ResponsePanel')
        if tool is None:return
        win=tk.Toplevel(self.window);win.transient(self.window)
        tool(win,self)
        win.grab_set();self.window.wait_window(win);self.window.grab_set()
    def uart_scan(self):
        if self.worker or not self.index:return
        tool=self.resolve_tool('UARTScanPanel')
        if tool is None:return
        win=tk.Toplevel(self.window);win.transient(self.window)
        tool(win,self)
        win.grab_set();self.window.wait_window(win);self.window.grab_set()
    def decoder_scan(self):
        if self.worker or not self.index:return
        tool=self.resolve_tool('DecoderScanPanel')
        if tool is None:return
        win=tk.Toplevel(self.window);win.transient(self.window)
        tool(win,self)
        win.grab_set();self.window.wait_window(win);self.window.grab_set()
    def pulse_search(self):
        if self.worker or not self.index:return
        tool=self.resolve_tool('PulsePanel')
        if tool is None:return
        win=tk.Toplevel(self.window);win.transient(self.window)
        tool(win,self)
        win.grab_set();self.window.wait_window(win);self.window.grab_set()
    def decode_page(self):
        if self.worker or not self.segments or not self.index:return
        try:
            pages=int(self.decode_pages.get())
            segments=self.index.window(self.page_no,pages)
        except (ValueError,OSError,KeyError,TypeError) as exc:
            messagebox.showerror('LA05',str(exc),parent=self.window);return
        tool=self.resolve_tool('DecoderPanel')
        if tool is None:return
        win=tk.Toplevel(self.window);win.transient(self.window)
        tool(win,segments,'TR' if self.tr else 'EN',self.status.cget('text')+f' | pages {self.page_no+1}–{self.page_no+pages}')
        # Restore the existing modal grab after the child closes.
        win.grab_set();self.window.wait_window(win);self.window.grab_set()

class LA05App(IntegratedApp):
    def build(self):
        super().build()
        self.root.title('Lojik Analizör LA05' if self.lang.get()=='TR' else 'Logic Analyzer LA05')
    def events_window(self):
        if self.worker:
            messagebox.showwarning('LA05','Stop LA02 capture first / Önce LA02 kaydını durdurun');return
        previous=self.root.grab_current();win=tk.Toplevel(self.root);win.transient(self.root)
        try:
            ProtocolWorkbench(win,self.port.get(),self.lang.get());win.grab_set();self.root.wait_window(win)
        finally:
            if win.winfo_exists():win.destroy()
            if previous is not None and previous.winfo_exists():previous.grab_set()

if __name__=='__main__':
    root=tk.Tk();LA05App(root);root.mainloop()
