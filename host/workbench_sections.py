"""One collapsible, scrollable control section; keep the waveform separate."""
import tkinter as tk
from tkinter import ttk


class WorkbenchSections:
    def init_sections(self):
        self.section_active=None
        self.section_frames={};self.section_buttons={};self.section_names={}
        self.section_header=ttk.Frame(self.window,padding=2)
        self.section_header.pack(fill='x',before=self.canvas)
        self.section_panel=ttk.Frame(self.window)
        self.section_view=tk.Canvas(self.section_panel,height=1,highlightthickness=0)
        self.section_view.grid(row=0,column=0,sticky='nsew')
        self.section_v=ttk.Scrollbar(self.section_panel,orient='vertical',command=self.section_view.yview)
        self.section_v.grid(row=0,column=1,sticky='ns')
        self.section_h=ttk.Scrollbar(self.section_panel,orient='horizontal',command=self.section_view.xview)
        self.section_h.grid(row=1,column=0,sticky='ew')
        self.section_view.configure(xscrollcommand=self.section_h.set,yscrollcommand=self.section_v.set)
        self.section_panel.columnconfigure(0,weight=1)
        self.section_panel.rowconfigure(0,weight=1)
        for i,(key,tr,en) in enumerate((('diagnostics','Teşhis','Diagnostics'),('edges','Kenar / A-B','Edges / A-B'),('memory','Hafıza','Memory'),('review','Tolerans','Tolerance'),('evidence','Kanıt / kayıt','Evidence / record'))):
            self.section_names[key]=self.t(tr,en)
            b=ttk.Button(self.section_header,text='+ '+self.section_names[key],command=lambda k=key:self.toggle_section(k))
            b.grid(row=0,column=i,sticky='ew',padx=1);self.section_header.columnconfigure(i,weight=1)
            self.section_buttons[key]=b
            frame=ttk.Frame(self.section_view);self.section_frames[key]=frame
            frame.bind('<Configure>',self.section_resize,add='+')
        self.section_item=self.section_view.create_window(0,0,anchor='nw')
        self.section_view.bind('<Configure>',self.section_resize,add='+')
        self.window.bind('<Configure>',self.section_window_resize,add='+')

    def finish_sections(self):
        # Reserve footer space before allocating the expanding waveform.
        self.canvas.configure(height=1)
        for widget in (self.status,self.pair_info,self.info,self.wave_scroll):
            widget.pack_forget();widget.pack(side='bottom',fill='x',before=self.canvas)
        self.info.configure(padding=3);self.status.configure(padding=3);self.pair_info.configure(padding=2)

    def section_row(self,key,**kwargs):
        frame=ttk.Frame(self.section_frames[key],**kwargs);frame.pack(fill='x');return frame

    def toggle_section(self,key):
        if self.closing:return
        if key not in self.section_frames:raise ValueError('Unknown control section')
        active=None if key==self.section_active else key
        self.section_active=active
        for name,b in self.section_buttons.items():
            b.configure(text=('− ' if name==active else '+ ')+self.section_names[name])
        if active is None:
            self.section_view.itemconfigure(self.section_item,window='')
            self.section_panel.pack_forget();return
        self.section_view.itemconfigure(self.section_item,window=self.section_frames[active])
        if not self.section_panel.winfo_manager():self.section_panel.pack(fill='x',after=self.section_header)
        self.section_view.xview_moveto(0);self.section_view.yview_moveto(0)
        self.section_resize()

    def section_window_resize(self,event):
        if event.widget is not self.window:return
        width=max(100,event.width-24)
        for name in ('info','status','pair_info','review_info'):
            widget=getattr(self,name,None)
            if widget is not None:widget.configure(wraplength=width)
        self.section_resize()

    def section_resize(self,event=None):
        if self.section_active is None or self.closing:return
        frame=self.section_frames[self.section_active]
        w=max(frame.winfo_reqwidth(),self.section_view.winfo_width())
        h=max(1,frame.winfo_reqheight())
        fixed=sum(x.winfo_reqheight() for x in self.window.pack_slaves() if x not in (self.canvas,self.section_panel))
        limit=max(32,min(200,self.window.winfo_height()//3,self.window.winfo_height()-fixed-self.section_h.winfo_reqheight()-160))
        self.section_view.itemconfigure(self.section_item,width=w,height=h)
        self.section_view.configure(scrollregion=(0,0,w,h),height=min(h,limit))
