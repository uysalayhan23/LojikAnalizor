"""LA05 offline decoder panel; operates on one contiguous observed window."""
import json
import tkinter as tk
from tkinter import ttk
from protocol_core import uart,spi,i2c

class DecoderPanel:
    def __init__(self,window,segments,language='TR',provenance=''):
        self.window=window;self.segments=list(segments);self.tr=language=='TR'
        window.title(self.t('LA05 Protokol çözümleme','LA05 Protocol decode'))
        self.kind=tk.StringVar(window,value='UART');self.baud=tk.StringVar(window,value='300')
        self.mode=tk.StringVar(window,value='0');self.order=tk.StringVar(window,value='MSB')
        self.ch=[tk.StringVar(window,value=str(i+1)) for i in range(4)]
        self.duplex=tk.BooleanVar(window,value=False)
        bar=ttk.Frame(window,padding=8);bar.pack(fill='x')
        ttk.Label(bar,text=self.t('Protokol','Protocol')).grid(row=0,column=0)
        ttk.Combobox(bar,textvariable=self.kind,values=('UART','SPI','I2C'),state='readonly',width=8).grid(row=0,column=1)
        for i,label in enumerate(('RX/CLK/SCL','MOSI/SDA','CS','MISO')):
            ttk.Label(bar,text=label).grid(row=1,column=i*2)
            ttk.Combobox(bar,textvariable=self.ch[i],values=tuple(range(1,9)),width=3,state='readonly').grid(row=1,column=i*2+1)
        ttk.Label(bar,text='Baud').grid(row=2,column=0);ttk.Entry(bar,textvariable=self.baud,width=8).grid(row=2,column=1)
        ttk.Label(bar,text='SPI mode').grid(row=2,column=2);ttk.Combobox(bar,textvariable=self.mode,values=('0','1','2','3'),width=3,state='readonly').grid(row=2,column=3)
        ttk.Combobox(bar,textvariable=self.order,values=('MSB','LSB'),width=5,state='readonly').grid(row=2,column=4)
        ttk.Checkbutton(bar,text='MISO',variable=self.duplex).grid(row=2,column=5)
        ttk.Button(bar,text=self.t('Çözümle','Decode'),command=self.decode).grid(row=2,column=6,columnspan=2)
        ttk.Label(window,text=self.t('Deneysel: UART ≤600 baud; SPI/I²C ≤200 Hz. Yalnız seçilen kesintisiz gözlem aralığı. Fiziksel doğrulama yok.','Experimental: UART ≤600 baud; SPI/I²C ≤200 Hz. Selected contiguous observed window only. Hardware unverified.'),wraplength=760).pack(fill='x')
        ttk.Label(window,text=provenance,wraplength=760).pack(fill='x')
        self.output=tk.Text(window,width=100,height=22,wrap='word',state='disabled');self.output.pack(fill='both',expand=True)
    def t(self,tr,en):return tr if self.tr else en
    def decode(self):
        try:
            c=[int(v.get())-1 for v in self.ch];k=self.kind.get()
            if k=='UART':rows,issues=uart(self.segments,c[0],int(self.baud.get()))
            elif k=='SPI':rows,issues=spi(self.segments,*c[:3],int(self.mode.get()),self.order.get()=='LSB',c[3] if self.duplex.get() else None)
            else:rows,issues=i2c(self.segments,*c[:2])
            text=self.t('Tam çerçeveler: ','Complete frames: ')+str(len(rows))+'\n'
            text+='\n'.join(json.dumps(r,ensure_ascii=False) for r in rows)+'\n'
            text+=self.t('Uyarılar: ','Issues: ')+str(len(issues))+'\n'+'\n'.join(f'{t*100} us: {msg}' for t,msg in issues)
        except (ValueError,TypeError) as exc:text='ERROR: '+str(exc)
        self.output.configure(state='normal');self.output.delete('1.0','end');self.output.insert('end',text);self.output.configure(state='disabled')
