"""LA08 portable host entry. No hardware connection in acceptance mode."""
import json
import sys
import traceback
from pathlib import Path
import tkinter as tk
from gui_la05 import LA05App, ProtocolWorkbench, _TOOLS, _resolve

def acceptance(out):
    from event_core import BASE, CHANGE, STOP, Event, event_row
    from pulse_search import search
    from pulse_export import export_all
    import serial
    from serial.tools import list_ports
    from PIL import ImageGrab
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    result = {"mode": "frozen offline Windows host", "checks": {}, "physical_com": "NOT_RUN"}
    root = None
    try:
        result["frozen"] = bool(getattr(sys, "frozen", False))
        assert result["frozen"] and sys.platform == "win32"
        result["checks"]["frozen_windows"] = True
        assert all(callable(_resolve(name)) for name in _TOOLS)
        result["checks"]["15_lazy_tools"] = len(_TOOLS) == 15
        p = out / "synthetic.jsonl"
        rows = [dict(type="session", version="LA04", period_us=100)]
        rows += [dict(event_row(Event(k,t,s)), sequence=i) for i,(k,t,s) in enumerate(((BASE,1,0),(CHANGE,2,1),(CHANGE,4,0),(STOP,7,0)))]
        p.write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf-8")
        root=tk.Tk()
        errors=[]
        root.report_callback_exception=lambda *args:errors.append(str(args[1]))
        app=LA05App(root)
        root.update()
        assert root.winfo_exists() and "LA05" in root.title()
        result["checks"]["native_root"] = True
        for lang in ("TR","EN"):
            app.lang.set(lang);app.rebuild();root.update()
            win=tk.Toplevel(root)
            wb=ProtocolWorkbench(win,"",lang)
            wb.load(str(p))
            root.update_idletasks();root.update()
            assert wb.index is not None and wb.index.version=="LA04" and wb.segments and wb.canvas.find_all()
            assert wb.tr==(lang=="TR")
            r=search(wb.index,(1,),"high",100,1000)
            assert r["matches"]==1 and r["hits"][0][-1]==200
            export_all(wb.index,r,out/("pulse-"+lang+".csv"))
            result["checks"]["workbench_"+lang]=True
            x,y=win.winfo_rootx(),win.winfo_rooty()
            try:
                ImageGrab.grab(bbox=(x,y,x+win.winfo_width(),y+win.winfo_height())).save(out/("workbench-"+lang+".png"))
            except Exception as e:
                result["screenshot_"+lang+"_error"]=str(e)
            wb.close();root.update()
        with serial.serial_for_url("loop://",baudrate=115200,timeout=1) as port:
            port.write(b"LA08")
            assert port.read(4)==b"LA08"
        result["checks"]["pyserial_software_loopback"]=True
        result["enumerated_ports"]=len(list(list_ports.comports()))
        assert not errors, errors
        result["checks"]["callbacks"]=True
        assert all(result["checks"].values())
        result["status"]="PASS"
    except BaseException:
        result["status"]="FAIL";result["error"]=traceback.format_exc()
        raise
    finally:
        if root is not None:
            try:
                for token in root.tk.splitlist(root.tk.call("after","info")):root.after_cancel(token)
                root.destroy()
            except tk.TclError:pass
        (out/"acceptance.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
def main():
    if len(sys.argv)==3 and sys.argv[1]=="--self-test":
        acceptance(sys.argv[2])
    else:
        root=tk.Tk();LA05App(root);root.mainloop()
if __name__=="__main__":main()
