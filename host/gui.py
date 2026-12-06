"""LA02 Windows-compatible Tkinter GUI. Python 3.10+ and pyserial."""
import json
import queue
import threading
import time
from datetime import datetime, timezone
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from analysis_core import acquire, demo_frame, measure, write_record
from capture import export_csv

TR = {"port":"COM portu","refresh":"Yenile","capture":"Tek kayıt","record":"Uzun kayıt",
      "stop":"Durdur","demo":"Simülasyon","csv":"CSV kaydet","ready":"Hazır",
      "busy":"Kayıt sürüyor","done":"Tamamlandı","error":"Hata",
      "warning":"Kesintili bloklar; blok aralarında sinyal kaybı olabilir.",
      "channel":"Ölçüm kanalı","cursor":"İmleç","zoom":"Yakınlaştır",
      "source":"Kaynak","hardware":"Donanım","simulation":"Simülasyon",
      "frequency":"Frekans","period":"Periyot","duty":"Doluluk","edges":"Kenar",
      "gap":"Blok arası süreler ölçülmez","none":"Yetersiz tam çevrim",
      "open":"Kayıt aç","invalid":"Geçersiz kayıt","delta":"Zaman farkı"}
EN = {"port":"COM port","refresh":"Refresh","capture":"Capture","record":"Long recording",
      "stop":"Stop","demo":"Simulation","csv":"Save CSV","ready":"Ready",
      "busy":"Recording","done":"Finished","error":"Error",
      "warning":"Discontinuous blocks; signals may be missed between blocks.",
      "channel":"Measurement channel","cursor":"Cursor","zoom":"Zoom",
      "source":"Source","hardware":"Hardware","simulation":"Simulation",
      "frequency":"Frequency","period":"Period","duty":"Duty cycle","edges":"Edges",
      "gap":"Inter-block signals are not measured","none":"Insufficient complete cycles",
      "open":"Open recording","invalid":"Invalid recording","delta":"Time difference"}
COLORS = ["#4ade80","#38bdf8","#fbbf24","#f472b6","#c084fc","#fb923c","#2dd4bf","#bef264"]

class App:
    def __init__(self, root):
        self.root=root
        self.root.title("Lojik Analizör / Logic Analyzer LA02")
        self.root.geometry("1150x740")
        self.lang=tk.StringVar(value="TR")
        self.port=tk.StringVar()
        self.channel=tk.IntVar(value=1)
        self.zoom=tk.IntVar(value=1)
        self.frame=None
        self.source="simulation"
        self.status="ready"
        self.cursors=[0,1023]
        self.offset=0
        self.stop_event=threading.Event()
        self.worker=None
        self.events=queue.Queue()
        self.latest=queue.Queue(maxsize=1)
        self.closing=False
        self.names=[tk.StringVar(value=f"CH{i+1}") for i in range(8)]
        self.volts=[tk.StringVar(value="24 V") for _ in range(8)]
        self.visible=[tk.BooleanVar(value=True) for _ in range(8)]
        self.build()
        self.refresh()
        root.after(50,self.poll)
        root.protocol("WM_DELETE_WINDOW",self.close)

    def t(self,key):
        return (TR if self.lang.get()=="TR" else EN)[key]

    def build(self):
        for child in self.root.winfo_children():
            child.destroy()
        bar=ttk.Frame(self.root,padding=8); bar.pack(fill="x")
        ttk.Label(bar,text=self.t("port")).pack(side="left")
        self.ports=ttk.Combobox(bar,textvariable=self.port,width=12); self.ports.pack(side="left")
        self.controls=[]
        for key, fn in [("refresh",self.refresh),("capture",lambda:self.start(False)),
                        ("record",lambda:self.start(True)),("demo",self.demo),("open",self.open_record),
                        ("csv",self.save_csv)]:
            b=ttk.Button(bar,text=self.t(key),command=fn); b.pack(side="left",padx=2)
            self.controls.append(b)
        ttk.Button(bar,text=self.t("stop"),command=self.stop_event.set).pack(side="left")
        lang=ttk.Combobox(bar,textvariable=self.lang,values=("TR","EN"),state="readonly",width=4)
        lang.pack(side="right"); lang.bind("<<ComboboxSelected>>",lambda e:self.rebuild())
        ttk.Label(self.root,text=self.t("warning"),foreground="#a04000",padding=5).pack(fill="x")
        body=ttk.Frame(self.root); body.pack(fill="both",expand=True)
        sidebar=ttk.Frame(body,padding=8); sidebar.pack(side="left",fill="y")
        for i in range(8):
            line=ttk.Frame(sidebar); line.pack(fill="x",pady=5)
            ttk.Checkbutton(line,variable=self.visible[i],command=self.draw).pack(side="left")
            entry=ttk.Entry(line,textvariable=self.names[i],width=12); entry.pack(side="left")
            entry.bind("<KeyRelease>",lambda e:self.draw())
            ttk.Combobox(line,textvariable=self.volts[i],values=("3.3 V","5 V","12 V","24 V"),
                         width=6,state="readonly").pack(side="left")
        ttk.Label(sidebar,text=self.t("channel")).pack(pady=(15,0))
        chan=ttk.Combobox(sidebar,textvariable=self.channel,values=tuple(range(1,9)),state="readonly",width=5)
        chan.pack(); chan.bind("<<ComboboxSelected>>",lambda e:self.draw())
        ttk.Label(sidebar,text=self.t("zoom")).pack()
        z=ttk.Combobox(sidebar,textvariable=self.zoom,values=(1,2,4,8,16),state="readonly",width=5)
        z.pack(); z.bind("<<ComboboxSelected>>",lambda e:self.change_zoom())
        self.metrics=ttk.Label(sidebar,justify="left",wraplength=205); self.metrics.pack(pady=10)
        plot=ttk.Frame(body); plot.pack(side="left",fill="both",expand=True)
        self.canvas=tk.Canvas(plot,background="#101827",highlightthickness=0)
        self.canvas.pack(fill="both",expand=True)
        self.canvas.bind("<Configure>",lambda e:self.draw())
        self.canvas.bind("<Button-1>",lambda e:self.cursor(e,0))
        self.canvas.bind("<Button-3>",lambda e:self.cursor(e,1))
        self.scroll=ttk.Scale(plot,from_=0,to=1,command=self.pan); self.scroll.pack(fill="x")
        self.footer=ttk.Label(self.root,padding=8); self.footer.pack(fill="x")
        self.change_zoom()
        self.set_status(self.status)
        self.set_controls(bool(self.worker))

    def rebuild(self):
        self.build()
        self.refresh()
    def refresh(self):
        try:
            from serial.tools import list_ports
            ports=[p.device for p in list_ports.comports()]
            self.ports["values"]=ports
            if not self.port.get() and ports:self.port.set(ports[0])
        except ImportError:
            self.ports["values"]=()
    def set_controls(self,busy):
        for b in self.controls:b.configure(state="disabled" if busy else "normal")
        self.ports.configure(state="disabled" if busy else "normal")
    def set_status(self,key):
        self.status=key
        self.footer.configure(text=self.t(key)+" | "+self.t("source")+": "+self.t(self.source)+" | "+self.t("gap"))
    def demo(self):
        self.frame=demo_frame(); self.source="simulation"; self.offset=0
        self.change_zoom(); self.set_status("ready")
    def start(self,long):
        if self.worker:return
        if not self.port.get():
            messagebox.showerror(self.t("error"),self.t("port"));return
        path=None
        if long:
            path=filedialog.asksaveasfilename(defaultextension=".jsonl",filetypes=[("LA02 JSONL","*.jsonl")])
            if not path:return
        self.stop_event.clear()
        self.set_controls(True); self.set_status("busy")
        port=self.port.get()
        self.worker=threading.Thread(target=self.run_capture,args=(port,path),daemon=False)
        self.worker.start()
    def run_capture(self,port_name,path):
        try:
            import serial
            with serial.Serial(port_name,115200,timeout=2,write_timeout=2) as port:
                if self.stop_event.wait(2):return
                port.reset_input_buffer()
                if path:
                    with open(path,"w",encoding="utf-8") as file:
                        file.write(json.dumps({"type":"session","version":"LA02","continuous":False,
                                   "utc_anchor":datetime.now(timezone.utc).isoformat(),
                                   "monotonic_anchor_ns":time.monotonic_ns(),"port":port_name})+"\n")
                        file.flush()
                        seq=0; prev=None
                        while not self.stop_event.is_set():
                            frame=acquire(port)
                            write_record(file,frame,seq,prev)
                            prev=frame.end_ns; seq+=1
                            self.publish(frame)
                elif not self.stop_event.is_set():
                    self.publish(acquire(port))
        except Exception as exc:
            self.events.put(("error",str(exc)))
        finally:
            self.events.put(("done",None))
    def publish(self,frame):
        try:self.latest.get_nowait()
        except queue.Empty:pass
        self.latest.put_nowait(frame)
    def poll(self):
        try:
            frame=self.latest.get_nowait()
            self.frame=frame; self.source="hardware"
            self.draw(); self.set_status("busy")
        except queue.Empty:pass
        while True:
            try:key,value=self.events.get_nowait()
            except queue.Empty:break
            if key=="error":
                self.set_status("error")
                if not self.closing:messagebox.showerror(self.t("error"),value)
            else:
                if self.worker:self.worker.join()
                self.worker=None
                self.set_controls(False)
                if self.status!="error":self.set_status("done")
        if self.closing and not self.worker:self.root.destroy();return
        self.root.after(50,self.poll)
    def close(self):
        self.closing=True;self.stop_event.set()
        self.set_controls(True)
    def change_zoom(self):
        span=max(1,1024//self.zoom.get())
        self.offset=min(self.offset,1024-span)
        self.scroll.configure(to=max(1,1024-span))
        self.scroll.set(self.offset);self.draw()
    def pan(self,v):
        self.offset=min(int(float(v)),1024-1024//self.zoom.get());self.draw()
    def cursor(self,event,index):
        if not self.frame:return
        span=1024//self.zoom.get()
        w=max(1,self.canvas.winfo_width()-70)
        self.cursors[index]=min(1023,max(0,self.offset+round((event.x-60)*span/w)))
        self.draw()
    def draw(self):
        c=self.canvas;c.delete("all")
        if not self.frame:return
        w=max(1,c.winfo_width()-70); h=max(1,c.winfo_height()-45)
        span=1024//self.zoom.get(); start=self.offset; end=min(1024,start+span)
        row=h/8; period=self.frame.period_us
        for j in range(9):
            x=60+w*j/8
            c.create_line(x,28,x,28+h,fill="#344155")
            c.create_text(x,12,text=f"{(start+span*j/8)*period/1000:.2f}",fill="#aab8ca")
        for b in range(8):
            y=28+row*b
            c.create_text(4,y+row/2,text=self.names[b].get()[:8],anchor="w",fill=COLORS[b])
            if not self.visible[b].get():continue
            pts=[]
            for i in range(start,end):
                x=60+(i-start)*w/span
                level=(self.frame.samples[i]>>b)&1
                yy=y+row*(.2 if level else .8)
                if pts:pts.extend((x,pts[-1]))
                pts.extend((x,yy))
            if pts:
                pts.extend((60+w,pts[-1]));c.create_line(*pts,fill=COLORS[b],width=2)
        for i,v in enumerate(self.cursors):
            if start<=v<end:
                x=60+(v-start)*w/span
                c.create_line(x,22,x,28+h,fill=("#f87171","#facc15")[i],dash=(4,3))
        lo,hi=sorted(self.cursors)
        m=measure(self.frame.samples,period,self.channel.get()-1,lo,hi+1)
        def fmt(v,unit):return self.t("none") if v is None else f"{v:.3f} {unit}"
        self.metrics.configure(text=f"A: {lo*period/1000:.3f} ms\nB: {hi*period/1000:.3f} ms\n"
            f"{self.t('delta')}: {(hi-lo)*period/1000:.3f} ms\n"
            f"{self.t('frequency')}: {fmt(m['frequency_hz'],'Hz')}\n"
            f"{self.t('period')}: {fmt(m['period_us'],'us')}\n"
            f"{self.t('duty')}: {fmt(m['duty_pct'],'%')}\n{self.t('edges')}: {m['edges']}")
    def save_csv(self):
        if not self.frame:return
        path=filedialog.asksaveasfilename(defaultextension=".csv")
        if path:
            try:export_csv(path,self.frame.period_us,self.frame.samples)
            except OSError as exc:messagebox.showerror(self.t("error"),str(exc))
    def open_record(self):
        from analysis_core import Frame
        path=filedialog.askopenfilename(filetypes=[("LA02 JSONL","*.jsonl")])
        if not path:return
        try:
            last=None
            with open(path,encoding="utf-8") as file:
                for line in file:
                    obj=json.loads(line)
                    if obj.get("type")=="frame":last=obj
            if last is None:raise ValueError(self.t("invalid"))
            data=bytes.fromhex(last["samples_hex"])
            if len(data)!=1024 or last["nominal_period_us"]!=100:raise ValueError(self.t("invalid"))
            self.frame=Frame(last["host_command_ns"],last["host_received_ns"],100,data)
            self.source="hardware";self.change_zoom();self.set_status("ready")
        except (OSError,ValueError,KeyError,TypeError) as exc:messagebox.showerror(self.t("error"),str(exc))

if __name__=="__main__":
    root=tk.Tk();App(root);root.mainloop()
