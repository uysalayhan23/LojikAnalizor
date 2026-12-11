"""Native vendor-model transient bench; no physical qualification, no encrypted-model bypass."""
import os,re,json,hashlib,zipfile,subprocess,urllib.request,math
from pathlib import Path
out=Path(os.environ["RUNNER_TEMP"])/"la08-h1-vendor-spice"
out.mkdir(exist_ok=False)
pinned={
 "SLVMBV7":"4629d334d1c8db74fee488b7861d7529ef31964a5ee4eb9ae8d9b986400a302e",
 "SLVMCP0":"a617f8df332c8addea13d1b43cc4557cc39d1268fe633848aea2071687685971",
 "SLVMDJ6":"9bfd3f61435af48179c56bf8c4d9911471154511db272241a9b4c2a9c9c28a2b",
}
def sha(b):return hashlib.sha256(b).hexdigest()
def acquire(code):
    import io
    req=urllib.request.Request("https://www.ti.com/lit/zip/"+code,headers={"User-Agent":"Mozilla/5.0"})
    with urllib.request.urlopen(req,timeout=40) as h:b=h.read(3000000)
    if sha(b)!=pinned[code]:raise ValueError("vendor archive SHA mismatch "+code)
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        if z.testzip() is not None:raise ValueError("CRC "+code)
        names=[n for n in z.namelist() if n.lower().endswith(".lib")]
        if len(names)!=1:raise ValueError("model library ambiguous "+code)
        raw=z.read(names[0])
        return raw,dict(package=code,archive_sha256=sha(b),library_sha256=sha(raw),library_bytes=len(raw),library_name=names[0],crc="PASS")
def tops(raw):
    s=raw.decode("latin1")
    s=re.sub(r"\r?\n\s*\+\s*"," ",s)
    found=[]
    for m in re.finditer(r"(?im)^\s*\.subckt\s+(\S+)\s+([^\r\n]+)",s):
        args=re.split(r"(?i)\s+params\s*:",m.group(2))[0].split()
        if any("=" in x for x in args):continue
        found.append((m.group(1),args))
    return found
def nodes_for(raw):
    aliases={"VIN":"vin","IN":"vin","V_IN":"vin","VOUT":"vout","OUT":"vout","V_OUT":"vout","EN":"en","ON":"en","EN_UVLO":"en","EN/UVLO":"en","UVLO":"en","GND":"0","VSS":"0","CT":"ct","QOD":"qod"}
    hits=[]
    for name,pins in tops(raw):
        if not re.fullmatch(r"TPS22810(?:_?TRANS|_?TRAN|_?DBV|_?DBV_?TRANS)?",name,re.I):continue
        if len(pins)!=6 or any(p.upper() not in aliases for p in pins):continue
        mapped=[aliases[p.upper()] for p in pins]
        if set(mapped)=={"vin","vout","en","ct","qod","0"}:hits.append((name,pins,mapped))
    if len(hits)!=1:raise ValueError("exact six-terminal vendor interface not resolved")
    return hits[0]
def measures(log,names):
    vals={}
    for name in names:
        m=re.search(r"(?im)^\s*"+name+r"\s*=\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?)",log)
        if not m:raise ValueError("missing measurement "+name)
        v=float(m.group(1))
        if not math.isfinite(v):raise ValueError("nonfinite")
        vals[name]=v
    return vals
def run_bench(code,raw,meta):
    name,pins,nodes=nodes_for(raw)
    work=out/code;work.mkdir()
    (work/"vendor.lib").write_bytes(raw)
    (work/".spiceinit").write_text("set ngbehavior=ps\n")
    x="XU "+' '.join(nodes)+" "+name
    common=".include vendor.lib\n"+x+"\nCCT ct 0 2200p\nRQOD qod 0 1e12\n"
    decks={
       "nominal":("* TPS22810 vendor model datasheet reference-load screen; QOD high impedance convergence only\n"+common+
        "VIN vin 0 12\nVEN en 0 PWL(0 0 1m 0 1.0001m 5 5m 5 5.0001m 0 8m 0)\nRLOAD vout 0 10\nCLOAD vout 0 0.1u\n.tran 0.1u 8m 0 0.1u\n.meas tran v_pre FIND v(vout) AT=4.8m\n.meas tran v_off FIND v(vout) AT=7.8m\n.meas tran t_off TRIG v(en) VAL=2.5 FALL=1 TARG v(vout) VAL=1.2 FALL=1\n.end\n",["v_pre","v_off","t_off"]),
       "fault":("* LA08 existing second series switch: optimistic immediate external EN cut, not actual comparator/eFuse chain\n"+common+
        "VFAULT src 0 PWL(0 5.145 10m 5.145 10.00005m 12.5 12m 12.5)\nRS src vin 0.2\nVEN en 0 PWL(0 0 1m 0 1.0001m 5 10m 5 10.00005m 0 12m 0)\nRLOAD vout 0 25\nCLOAD vout 0 80u\n.tran 0.1u 12m 0 0.1u\n.meas tran v_pre FIND v(vout) AT=9.9m\n.meas tran v_peak MAX v(vout) FROM=10m TO=10.1m\n.meas tran v_end FIND v(vout) AT=11.9m\n.end\n",["v_pre","v_peak","v_end"]),
    }
    vals={}
    try:
        for key,(deck,expected) in decks.items():
            p=work/(key+".cir");p.write_text(deck)
            log=work/(key+".log")
            proc=subprocess.run(["ngspice","-b","-o",str(log),str(p)],cwd=work,capture_output=True,text=True,timeout=100)
            if proc.returncode!=0:raise RuntimeError("ngspice returncode "+str(proc.returncode)+" "+key)
            s=log.read_text(errors="replace")
            if re.search(r"(?im)^\s*(?:fatal error|error:|error on line)",s):raise RuntimeError("ngspice model/deck error "+key)
            vals[key]=measures(s,expected)
        if not (10.5<vals["nominal"]["v_pre"]<=12.1 and abs(vals["nominal"]["v_off"])<0.2 and vals["nominal"]["t_off"]>=0):raise ValueError("nominal reference-load sanity failed")
        if not 4.75<=vals["fault"]["v_pre"]<=5.25:raise ValueError("LA08 pre-fault rail invalid")
        return dict(**meta,subckt=name,model_pins=pins,applied_nodes=nodes,measurements=vals,model_executed=True,optimistic_fault_peak_le_5_25=vals["fault"]["v_peak"]<=5.25,physical=False,scope="single TPS22810 switch model; ideal simultaneous EN edge; no comparator/eFuse or full circuit qualification")
    finally:
        # Do not redistribute vendor model library in user or repo artifact.
        (work/"vendor.lib").unlink(missing_ok=True)
report=dict(status="NOT_RUN",physical=False,production="BLOCKED",ngspice_version=subprocess.check_output(["ngspice","--version"],text=True),attempts=[])
for code in ("SLVMBV7","SLVMCP0"):
    try:
        raw,meta=acquire(code)
        result=run_bench(code,raw,meta);report["switch"]=result;report["status"]="NATIVE_VENDOR_SWITCH_MODEL_EXECUTED";break
    except Exception as e:
        report["attempts"].append(dict(package=code,error=str(e)[:500],status="NO_ACCEPTED_SIMULATION"))
try:
    raw,meta=acquire("SLVMDJ6")
    exact=[n for n,p in tops(raw) if re.fullmatch(r"TPS259470L(?:_TRANS)?",n,re.I)]
    report["efuse"]=dict(**meta,exact_variant_subckt=exact,status="NOT_RUN_EXACT_DEVICE_BENCH_UNQUALIFIED",reason="No inferred pin/parameter mapping or encrypted model bypass. Full eFuse and independent comparator/latch transient remains open.")
except Exception as e:report["efuse"]=dict(status="NOT_RUN",error=str(e)[:500])
(out/"MODEL_ACCEPTANCE.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))
if report["status"]!="NATIVE_VENDOR_SWITCH_MODEL_EXECUTED":raise SystemExit(2)
