"""LA04 launcher: retains LA02 App, adds modal event workbench and disk browser."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import threading,queue,time
from gui import App,COLORS
from sequence_core import record4
from session_index import SessionIndex
from timing_core import metrics,first_delay

class Workbench:
    def __init__(self,window,port="",language="TR"):
        self.window=window;self.tr=language=="TR";self.index=None;self.page_no=0
        self.segments=[];self.cursors=[0,1];self.worker=None;self.stop=threading.Event()
        self.results=queue.Queue();self.closing=False
        window.title("LA04 — "+self.t("Olay analizi","Event analysis"))
        window.geometry("1100x650")
        self.port=tk.StringVar(value=port);self.mode=tk.StringVar(value="free")
        self.channel=tk.IntVar(value=1);self.target=tk.IntVar(value=2)
        bar=ttk.Frame(window,padding=5);bar.pack(fill="x")
        ttk.Label(bar,text="COM").pack(side="left")
        ttk.Entry(bar,textvariable=self.port,width=10).pack(side="left")
        ttk.Combobox(bar,textvariable=self.mode,values=("free","rise","fall"),state="readonly",width=7).pack(side="left")
        for var in (self.channel,self.target):
            c=ttk.Combobox(bar,textvariable=var,values=tuple(range(1,9)),state="readonly",width=4)
            c.pack(side="left");c.bind("<<ComboboxSelected>>",lambda e:self.draw())
        self.controls=[]
        for label,fn in [(self.t("Olay kaydet","Record events"),self.record),(self.t("Aç","Open"),self.open),
                         (self.t("Önceki","Previous"),lambda:self.move(-1)),(self.t("Sonraki","Next"),lambda:self.move(1))]:
            b=ttk.Button(bar,text=label,command=fn);b.pack(side="left");self.controls.append(b)
        ttk.Button(bar,text=self.t("Durdur","Stop"),command=self.stop.set).pack(side="left")
        self.page_label=ttk.Label(bar);self.page_label.pack(side="right")
        self.canvas=tk.Canvas(window,bg="#101827");self.canvas.pack(fill="both",expand=True)
        self.canvas.bind("<Configure>",lambda e:self.draw())
        self.canvas.bind("<Button-1>",lambda e:self.cursor(e,0))
        self.canvas.bind("<Button-3>",lambda e:self.cursor(e,1))
        self.info=ttk.Label(window,wraplength=1050,padding=6);self.info.pack(fill="x")
        self.status=ttk.Label(window,wraplength=1050,padding=6);self.status.pack(fill="x")
        self.status.configure(text=self.t("CH kaynak/tetik, CH hedef; sol A, sağ B. Nominal cihaz zamanı.","CH source/trigger, CH target; left A, right B. Nominal device time."))
        window.protocol("WM_DELETE_WINDOW",self.close)
        window.after(100,self.poll)
    def t(self,tr,en):return tr if self.tr else en
    def open(self):
        path=filedialog.askopenfilename(parent=self.window,filetypes=[("JSONL","*.jsonl")])
        if path:self.load(path)
    def load(self,path):
        try:
            self.index=SessionIndex(path);self.page_no=0
            self.load_page()
        except (ValueError,OSError,KeyError,TypeError) as exc:
            self.index=None;self.segments=[];self.draw()
            self.status.configure(text=str(exc))
    def load_page(self):
        self.segments=self.index.page(self.page_no) if self.index.offsets else []
        if self.segments:self.cursors=[self.segments[0][0],self.segments[-1][1]]
        note="LA02: BLOCK GAP" if self.index.version=="LA02" else ("INCOMPLETE" if self.index.terminal is None else "terminal="+str(self.index.terminal))
        if self.index.observed_terminal==5:note+=" | LOST"
        if self.index.error:note+=" | "+self.index.error
        self.status.configure(text=self.index.version+" | "+note)
        self.draw()
    def move(self,step):
        if self.index and self.index.offsets:
            self.page_no=max(0,min(len(self.index.offsets)-1,self.page_no+step))
            try:self.load_page()
            except (ValueError,OSError,KeyError,TypeError) as exc:
                self.index=None;self.segments=[];self.draw();self.status.configure(text=str(exc))
    def cursor(self,event,which):
        if not self.segments:return
        lo,hi=self.segments[0][0],self.segments[-1][1]
        w=max(1,self.canvas.winfo_width()-80)
        self.cursors[which]=max(lo,min(hi,round(lo+(event.x-65)*(hi-lo)/w)))
        self.draw()
    def draw(self):
        c=self.canvas;c.delete("all")
        self.page_label.configure(text=f"{self.page_no+1 if self.segments else 0}/{len(self.index.offsets) if self.index else 0}")
        if not self.segments:
            self.info.configure(text=self.t("Gözlenen aralık yok","No observed interval"));return
        lo,hi=self.segments[0][0],self.segments[-1][1]
        w=max(1,c.winfo_width()-80);h=max(1,c.winfo_height()-45);row=h/8
        x=lambda t:65+w*(t-lo)/(hi-lo)
        for j in range(6):
            tick=lo+(hi-lo)*j/5
            c.create_line(x(tick),22,x(tick),22+h,fill="#344155")
            c.create_text(x(tick),12,text=f"{tick*.1:.2f} ms",fill="white")
        for bit in range(8):
            y=22+bit*row
            c.create_text(8,y+row/2,text=f"CH{bit+1}",anchor="w",fill=COLORS[bit])
            last=None
            for start,end,state in self.segments:
                yy=y+row*(.2 if state&(1<<bit) else .8)
                if last is not None:c.create_line(x(start),last,x(start),yy,fill=COLORS[bit],width=2)
                c.create_line(x(start),yy,x(end),yy,fill=COLORS[bit],width=2);last=yy
        for tick,col in zip(self.cursors,("#f87171","#facc15")):
            c.create_line(x(tick),22,x(tick),22+h,fill=col,dash=(4,3))
        a,b=sorted(self.cursors)
        if a==b:self.info.configure(text="A = B");return
        m=metrics(self.segments,self.channel.get()-1,a,b)
        d=first_delay(self.segments,self.channel.get()-1,self.target.get()-1,a,b)
        fmt=lambda n:"—" if n is None else f"{n:.3f}"
        self.info.configure(text=f"A={a*.1:.3f} ms  B={b*.1:.3f} ms  Δt={m['delta_us']} µs | CH{self.channel.get()} {fmt(m['frequency_hz'])} Hz  {fmt(m['duty_pct'])}% | HIGH/LOW µs {m['high_us'][:5]}/{m['low_us'][:5]} | CH{self.target.get()} Δrise={fmt(d)} µs")
    def record(self):
        if self.worker:return
        if not self.port.get():self.status.configure(text="COM?");return
        path=filedialog.asksaveasfilename(parent=self.window,defaultextension=".jsonl")
        if not path:return
        port=self.port.get();mode=("free","rise","fall").index(self.mode.get());ch=self.channel.get()-1
        self.stop.clear()
        for b in self.controls:b.configure(state="disabled")
        self.status.configure(text=self.t("Kayıt sürüyor","Recording"))
        self.worker=threading.Thread(target=self.run,args=(path,port,mode,ch));self.worker.start()
    def run(self,path,port,mode,ch):
        try:
            import serial
            with serial.Serial(port,115200,timeout=12,write_timeout=2) as s:
                if self.stop.wait(2):return
                s.reset_input_buffer()
                with open(path,"x",encoding="utf-8") as f:kind=record4(s,f,mode,ch,self.stop.is_set)
            self.results.put(("load",path))
        except Exception as exc:self.results.put(("error",str(exc)))
        finally:self.results.put(("done",None))
    def poll(self):
        while True:
            try:key,val=self.results.get_nowait()
            except queue.Empty:break
            if key=="load" and not self.closing:self.load(val)
            elif key=="error":self.status.configure(text=val)
            elif key=="done":
                self.worker.join();self.worker=None
                for b in self.controls:b.configure(state="normal")
        if self.closing and not self.worker:self.window.destroy();return
        self.window.after(100,self.poll)
    def close(self):
        self.closing=True;self.stop.set()
        for b in self.controls:b.configure(state="disabled")

class IntegratedApp(App):
    def build(self):
        super().build()
        menu=tk.Menu(self.root)
        menu.add_command(label="LA04 Olay / Events",command=self.events_window)
        self.root.configure(menu=menu)
    def events_window(self):
        if self.worker:
            messagebox.showwarning("LA04","Stop LA02 capture first / Önce LA02 kaydını durdurun")
            return
        win=tk.Toplevel(self.root);win.transient(self.root);win.grab_set()
        Workbench(win,self.port.get(),self.lang.get())
        self.root.wait_window(win)

if __name__=="__main__":
    root=tk.Tk();IntegratedApp(root);root.mainloop()
