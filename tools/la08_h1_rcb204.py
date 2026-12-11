"""204: LM73100 reverse-blocking switch replacement, exact 203 graph and unencrypted vendor bench."""
import copy,hashlib,io,json,math,os,re,subprocess,sys,urllib.request,zipfile
from pathlib import Path
from collections import defaultdict
BASE="50f4e639c2c3e5ff0e79f897ac818d213ec492c9e8bc6faf1a139b4f074d08cc"
def sha(x):return hashlib.sha256(x).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,indent=2)+"\n")
def patch(raw):
    if sha(raw)!=BASE:raise ValueError("203 identity")
    a=json.loads(raw);prior=copy.deepcopy(a["parts"]);by={p["ref"]:p for p in a["parts"]}
    if len(by)!=565 or a["physical"] or a["production"]!="BLOCKED":raise ValueError("baseline")
    edits=[];added=[]
    def add(scope,ref,value,pins):
        if ref in by:raise ValueError("ref collision")
        p=dict(ref=ref,source_ref=ref.split("/")[-1],scope=scope,value=value,pins=pins,footprint_status="OPEN")
        by[ref]=p;a["parts"].append(p);added.append(ref)
    for scope,prefix,np,g,rawnet in [("L_MODULE","L_MODULE/","","GND_L","USB_5V_RAW"),("A_MODULE","A_MODULE/A_MODULE_","A_MODULE_","GND_A","A_MODULE_USB_5V_RAW")]:
        vin=np+"OV5_BETWEEN";en=np+"B_ARM_Q";ov=np+"OV204_SENSE";dv=np+"OV204_DVDT";ct=np+"CT_OV5"
        p=by[prefix+"US950"];c=by[prefix+"CT950"]
        if p["pins"]!={"1":vin,"2":g,"3":en,"4":ct,"5":None,"6":rawnet} or c["pins"]!={"1":ct,"2":g}:raise ValueError("203 exact switch interface")
        p.update(value="LM73100RPWR",mpn_candidate="LM73100RPWR",pins={"1":en,"2":ov,"3":None,"4":g,"5":vin,"6":rawnet,"7":dv,"8":g,"9":g,"10":None},footprint_status="OPEN")
        c.update(value="47nF 50V 5% candidate",mpn_candidate="OPEN_EXACT_MPN")
        edits.extend([p["ref"],c["ref"]])
        add(scope,prefix+"RT204","34k 0.1% candidate",{"1":vin,"2":ov})
        add(scope,prefix+"RB204","10k 0.1% candidate",{"1":ov,"2":g})
        add(scope,prefix+"RS204","100ohm 1% dVdt series resistor",{"1":dv,"2":ct})
        add(scope,prefix+"RD204","1k 1% 0.25W rail discharge resistor",{"1":rawnet,"2":g})
    prev={p["ref"]:p for p in prior}
    if set(r for r,p in prev.items() if by[r]!=p)!=set(edits) or len(added)!=8:raise ValueError("delta")
    for r in ("J9","J10","J11"):
        if by[r]["pins"]["1"] is not None:raise ValueError("external supply")
    if by["U952"]["pins"]["1"]!="GND_L" or by["J906"]["pins"]["1"]!="RX_VIO_A":raise ValueError("service")
    nets=defaultdict(list);graph=defaultdict(set)
    for p in a["parts"]:
        v=p["value"];pins=p["pins"]
        for k,n in pins.items():
            if n is not None:nets[n].append(p["ref"]+"."+k);graph[n]
        if v=="6N137":groups=[("2","3"),("5","6","7","8")]
        elif v.startswith("TLP2361"):groups=[("1","3"),("4","5","6")]
        elif v.startswith("TDK CC10-") or v.startswith("CC1R5-"):groups=[("1","2","3"),("5","6","7")]
        else:groups=[tuple(pins)]
        for group in groups:
            ns={pins[k] for k in group if k in pins}-{None}
            for n in ns:graph[n].update(ns-{n})
    roots=["GND_L","GND_A"]+[f"F{k}_RET" for k in range(1,9)]+["VIN_RET","A_MODULE_VIN_RET","FIELD_BUS_RET"]
    seen=set();domains=[]
    for root in roots:
        reach={root};todo=[root]
        while todo:
            extra=graph[todo.pop()]-reach;reach.update(extra);todo.extend(extra)
        if reach&seen:raise ValueError("domain bridge "+root)
        seen.update(reach);domains.append(dict(root=root,nets=len(reach)))
    if seen!=set(nets) or any(len(x)<2 for x in nets.values()):raise ValueError("dangling nets")
    a["status"]="LM73100_RCB_REVIEW_ONLY_G1_BLOCKED_G2_OPEN"
    a["delta204"]=dict(modified=edits,added=added,removed=[],before_records={r:prev[r] for r in edits})
    a["checks204"]=dict(refs=len(by),pins=sum(len(p["pins"]) for p in a["parts"]),nets=len(nets),nc=sum(n is None for p in a["parts"] for n in p["pins"].values()),domains=domains,prior_refs_preserved=565,prior_refs_unchanged=561,physical=False)
    a["limits"].append("204 changes US950 to LM73100 with real RCB and local OVLO; prior 203 TPS22810 candidate remains preserved separately. Exact OV threshold tolerance, recovery, PG/PGTH, startup and reverse energy/physical gates remain open.")
    return a
def acquire():
    req=urllib.request.Request("https://www.ti.com/lit/zip/SNOM703",headers={"User-Agent":"Mozilla/5.0"})
    with urllib.request.urlopen(req,timeout=40) as r:b=r.read(3000000)
    if sha(b)!="641ffd60254583f6ad3f2e2935be5e1420cff066d73f23494819ecb2022f5f17":raise ValueError("vendor archive identity")
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        if z.testzip():raise ValueError("archive CRC")
        names=z.namelist();libs=[n for n in names if n.lower().endswith(".lib")]
        found=[]
        for n in libs:
            raw=z.read(n);s=re.sub(r"\r?\n\s*\+\s*"," ",raw.decode("latin1"))
            for m in re.finditer(r"(?im)^\s*\.subckt\s+(\S+)\s+([^\r\n]+)",s):
                if re.fullmatch(r"LM7310(?:0)?(?:_?TRANS|_?TRAN|_?RPW|_?RPW_?TRANS)?",m.group(1),re.I):
                    pins=re.split(r"(?i)\s+params\s*:",m.group(2))[0].split()
                    found.append((n,raw,m.group(1),pins))
        meta=dict(archive_sha256=sha(b),archive_bytes=len(b),files=names,crc="PASS",exact_candidates=[dict(library=n,name=s,pins=p,sha256=sha(raw)) for n,raw,s,p in found])
        if len(found)!=1:return None,meta
        n,raw,name,pins=found[0]
        if sha(raw)!="705d434b452ea025a4eb1cb1f8a162d6c71574f9efb935b9e9ee0e7732ef0051" or name!="LM73100_TRANS" or pins!=["dVdt","EN_UVLO","GND","IMON","IN","NC","OUT","OVLO","PG","PGTH"]:raise ValueError("pinned model pin interface mismatch")
        aliases={"IN":"vin","VIN":"vin","V_IN":"vin","OUT":"vout","VOUT":"vout","V_OUT":"vout","EN":"en","EN_UVLO":"en","ENUVLO":"en","UVLO":"en","EN/UVLO":"en","OVLO":"ov","OV":"ov","DVDT":"dv","DV_DT":"dv","DV/DT":"dv","GND":"0","VSS":"0","IMON":"0","PG":"pg","PGTH":"0","DNC":"dnc","NC":"dnc"}
        if any(p.upper() not in aliases for p in pins):return None,meta
        nodes=[aliases[p.upper()] for p in pins]
        if not {"vin","vout","en","ov","dv","0","pg"}<=set(nodes):return None,meta
        return (raw,name,nodes),meta
def case(work,model,name,vin,load,L,dcr,rd,cap,rcap,rr,delay,kind):
    raw,subckt,nodes=model
    t=.080; off=t+delay*1e-6
    target=12.5 if kind in ("fault","stuck") else 0 if kind=="collapse" else vin
    source=f"PWL(0 0 1m {vin} 80m {vin} 80.00005m {target} 85m {target})"
    en="PWL(0 0 3m 0 3.0001m 5 85m 5)" if kind in ("steady","stuck") else f"PWL(0 0 3m 0 3.0001m 5 {off:.9f} 5 {off+50e-9:.9f} 0 85m 0)"
    deck=f"""* 204 replacement LM73100 exact vendor model; same 203 damping and buffer, real OVLO and RCB
.include vendor.lib
VFAULT src 0 {source}
RS src energy 0.2
LD energy ld_mid {L}u
RDCR ld_mid vin {dcr}
RDAMP energy vin {rd}
CIN vin 0 1u
RSNUB vin snub {rr}
RESNUB snub snubcap 0.03
CSNUB snubcap 0 {rcap}u
XU {' '.join(nodes)} {subckt}
VEN en 0 {en}
RT vin ov 34k
RB ov 0 10k
RDV dv ct 100
CDV ct 0 47n
RPG pg 0 1meg
CLOCAL vout 0 1u
RESR1 vout bulk1 .016
CBULK1 bulk1 0 {cap}u
RESR2 vout bulk2 .016
CBULK2 bulk2 0 {cap}u
RDIS vout 0 1k
RLOAD vout 0 {load}
.tran 0.5u 85m 0 0.5u
.meas tran v_pre FIND v(vout) AT=79.9m
.meas tran v_peak MAX v(vout) FROM=80m TO=85m
.meas tran v_min MIN v(vout) FROM=80m TO=85m
.meas tran vin_peak MAX v(vin) FROM=80m TO=85m
.meas tran vin_min MIN v(vin) FROM=80m TO=85m
.meas tran snub_min MIN v(snubcap) FROM=80m TO=85m
.meas tran i_start MIN i(VFAULT) FROM=0 TO=79.9m
.meas tran i_reverse MAX i(VFAULT) FROM=80m TO=85m
.meas tran l_max MAX i(LD) FROM=0 TO=85m
.meas tran l_min MIN i(LD) FROM=0 TO=85m
.meas tran startup_peak MAX v(vout) FROM=0 TO=79.9m
.meas tran v_end FIND v(vout) AT=84.9m
.end
"""
    p=work/(name+".cir");p.write_text(deck);log=work/(name+".log")
    proc=subprocess.run(["ngspice","-b","-o",str(log),str(p)],cwd=work,capture_output=True,text=True,timeout=150)
    s=log.read_text(errors="replace")
    if proc.returncode or re.search(r"(?im)^\s*(?:fatal error|error:|error on line)",s):raise RuntimeError("ngspice failure "+name)
    m={}
    for k in ("v_pre","v_peak","v_min","vin_peak","vin_min","snub_min","i_start","i_reverse","l_max","l_min","startup_peak","v_end"):
        x=re.search(r"(?im)^\s*"+k+r"\s*=\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?)",s)
        if not x or not math.isfinite(float(x.group(1))):raise ValueError("missing "+k)
        m[k]=float(x.group(1))
    checks=dict(pre_rail=4.75<=m["v_pre"]<=5.25,raw_peak=m["v_peak"]<=5.25,raw_nonnegative=m["v_min"]>=0,startup_peak=m["startup_peak"]<=5.25,input_absmax=m["vin_peak"]<=23 and m["vin_min"]>=-15,polymer_nonnegative=m["snub_min"]>=0,startup_current=-m["i_start"]<=.5,linear_L_screen=max(abs(m["l_max"]),abs(m["l_min"]))<=2.6)
    return dict(case=name,parameters=dict(vin=vin,load=load,L=L,dcr=dcr,rd=rd,each_cap=cap,rcap=rcap,rr=rr,delay_us=delay,kind=kind),measurements=m,checks=checks,all_screens=all(checks.values()))
def main():
    out=Path(os.environ["RUNNER_TEMP"])/"la08-h1-rcb";out.mkdir(exist_ok=True)
    a=patch(Path(sys.argv[1]).read_bytes());p=out/"INTEGRATED_REVIEW_204.json";dump(p,a)
    if "--graph-only" in sys.argv:print(json.dumps(a["checks204"]));return
    report=dict(status="NOT_RUN",prior_sha256=BASE,candidate_sha256=sha(p.read_bytes()),graph=a["checks204"],physical=False,production="BLOCKED",cases=[],errors=[],limitations=["Single replacement model at explicit fault source; no full eFuse/RCB/latch/board model.","Lumped passives, startup source ramp and EN command not hardware guarantees.","OVLO auto-recovery and no-cut source return not qualified; actual rail after existing selector remains open."])
    work=out/"native";work.mkdir()
    try:
        model,meta=acquire();report["vendor"]=meta
        if model is None:raise ValueError("exact vendor interface unresolved; no fallback")
        (work/"vendor.lib").write_bytes(model[0]);(work/".spiceinit").write_text("set ngbehavior=ps\n")
        report["model"]=dict(subckt=model[1],nodes=model[2],sha256=sha(model[0]))
        rows=[("collapse",5.145,1000,100,.079,10,330,47,1.5,0,"collapse"),("low_start",4.85,25,110,.10,10.5,396,56.4,1.425,0,"steady"),("delay20",5.145,1000,90,.10,9.5,264,37.6,1.575,20,"fault"),("stuck_enable",5.145,25,90,.10,9.5,264,37.6,1.575,0,"stuck")]
        for row in rows:
            try:
                x=case(work,model,*row);report["cases"].append(x);print(json.dumps(x),flush=True)
            except Exception as e:report["errors"].append(dict(case=row[0],error=str(e)));print(str(e),flush=True)
        if not report["errors"]:report["status"]="NATIVE_LM73100_EXECUTED_REVIEW_ONLY"
    except Exception as e:report["errors"].append(dict(error=str(e)))
    finally:
        (work/"vendor.lib").unlink(missing_ok=True);dump(out/"RCB_ACCEPTANCE.json",report);print(json.dumps(report,indent=2))
    if report["errors"]:raise SystemExit(2)
if __name__=="__main__":main()
