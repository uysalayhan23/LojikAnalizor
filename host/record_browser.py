"""TR/EN recording browser: LA02 blocks and LA03 observed event intervals."""
import json
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from event_core import parse_record,observed_segments,LOST

class Browser:
    def __init__(self,root):
        self.root=root;root.title("LA03 Record Browser / Kayıt Tarayıcı")
        root.geometry("1100x620")
        self.lang=tk.StringVar(value="TR");self.items=[];self.index=0;self.mode=""
        self.complete=False;self.warning=""
        bar=ttk.Frame(root);bar.pack(fill="x")
        self.buttons=[]
        for fn in (self.open,self.prev,self.next):
            b=ttk.Button(bar,command=fn);b.pack(side="left",padx=4,pady=5);self.buttons.append(b)
        lang=ttk.Combobox(bar,textvariable=self.lang,values=("TR","EN"),state="readonly",width=4)
        lang.pack(side="right");lang.bind("<<ComboboxSelected>>",lambda e:self.draw())
        self.canvas=tk.Canvas(root,bg="#101827");self.canvas.pack(fill="both",expand=True)
        self.canvas.bind("<Configure>",lambda e:self.draw())
        self.info=ttk.Label(root,wraplength=1000);self.info.pack(fill="x",padx=8,pady=6)
        self.draw()
    def open(self):
        path=filedialog.askopenfilename(filetypes=[("JSONL","*.jsonl")])
        if not path:return
        try:
            with open(path,encoding="utf-8") as f:
                header=json.loads(f.readline())
                f.seek(0)
                if header.get("version")=="LA03":
                    events,complete=parse_record(f)
                    segments=observed_segments(events)
                    self.items=[segments[i:i+128] for i in range(0,len(segments),128)]
                    self.mode="event";self.complete=complete
                    self.warning=(" | LOST" if events and events[-1].kind==LOST else "")+(" | INCOMPLETE" if not complete else "")
                elif header.get("version")=="LA02":
                    rows=[json.loads(line) for line in f]
                    blocks=[]
                    for row in rows:
                        if row.get("type")!="frame":continue
                        data=bytes.fromhex(row["samples_hex"])
                        if len(data)!=1024 or row["nominal_period_us"]!=100:raise ValueError("Invalid LA02 block")
                        blocks.append(data)
                    self.items=blocks;self.mode="block";self.complete=False;self.warning=""
                else:raise ValueError("Unsupported recording")
            self.index=0;self.draw()
        except (ValueError,KeyError,OSError,StopIteration,TypeError) as exc:
            self.items=[];self.index=0;self.mode="";self.warning="";self.draw()
            messagebox.showerror("LA03",str(exc))
    def prev(self):
        self.index=max(0,self.index-1);self.draw()
    def next(self):
        self.index=min(max(0,len(self.items)-1),self.index+1);self.draw()
    def draw(self):
        tr=self.lang.get()=="TR"
        for b,label in zip(self.buttons,("Aç","Önceki","Sonraki") if tr else ("Open","Previous","Next")):b.configure(text=label)
        self.buttons[1].configure(state="normal" if self.index>0 else "disabled")
        self.buttons[2].configure(state="normal" if self.index+1<len(self.items) else "disabled")
        c=self.canvas;c.delete("all")
        if not self.items:
            self.info.configure(text=("Görüntülenecek doğrulanmış aralık yok." if tr else "No validated interval to display.")+self.warning);return
        data=self.items[self.index]
        seg=[(i,i+1,v) for i,v in enumerate(data)] if self.mode=="block" else data
        lo,hi=seg[0][0],seg[-1][1]
        w=max(1,c.winfo_width()-80);h=max(1,c.winfo_height()-45);row=h/8
        for j in range(6):
            x=65+w*j/5
            c.create_line(x,24,x,24+h,fill="#344155")
            c.create_text(x,12,text=f"{(lo+(hi-lo)*j/5)*.1:.2f} ms",fill="white")
        for bit in range(8):
            y=24+bit*row;c.create_text(8,y+row/2,text=f"CH{bit+1}",anchor="w",fill="white")
            last=None
            for start,end,state in seg:
                x1=65+w*(start-lo)/(hi-lo);x2=65+w*(end-lo)/(hi-lo)
                yy=y+row*(.2 if state&(1<<bit) else .8)
                if last and last[0]==start:c.create_line(x1,last[1],x1,yy,fill="#50e3a4",width=2)
                c.create_line(x1,yy,x2,yy,fill="#50e3a4",width=2)
                last=(end,yy)
        label=("Kesintili LA02 blokları" if tr else "Discontinuous LA02 blocks") if self.mode=="block" else ("LA03 örneklenen aralıklar; cihaz nominal zamanı" if tr else "LA03 sampled intervals; nominal device time")
        self.info.configure(text=f"{label} | {self.index+1}/{len(self.items)}{self.warning}")

if __name__=="__main__":
    root=tk.Tk();Browser(root);root.mainloop()
