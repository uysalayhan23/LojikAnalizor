"""203: separate review-only damping delta on exact 202 graph; native TI switch tests."""
import copy, hashlib, json, math, os, re, subprocess, sys
from collections import defaultdict
from pathlib import Path
from la08_h1_energy_filter import acquire, MODEL
BASE="2fd95f7b3fbdb6c9a4a8bc2b4e41ec3136e999686a3662849a9b711ec1627152"
def sha(raw):return hashlib.sha256(raw).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,indent=2)+"\n")
def patch(raw):
    if sha(raw)!=BASE:raise ValueError("202 identity")
    a=json.loads(raw);prior=copy.deepcopy(a["parts"]);by={p["ref"]:p for p in a["parts"]}
    if len(by)!=559 or a["physical"] or a["production"]!="BLOCKED":raise ValueError("baseline status")
    added=[]
    def add(scope,ref,mpn,value,pins):
        if ref in by:raise ValueError("ref collision")
        p=dict(ref=ref,source_ref=ref.split("/")[-1],scope=scope,value=value,mpn_candidate=mpn,pins=pins,footprint_status="OPEN")
        a["parts"].append(p);by[ref]=p;added.append(ref)
    for scope,prefix,np,g,rawnet in [("L_MODULE","L_MODULE/","","GND_L","USB_5V_RAW"),("A_MODULE","A_MODULE/A_MODULE_","A_MODULE_","GND_A","A_MODULE_USB_5V_RAW")]:
        vin=np+"OV5_BETWEEN";mid=np+"OV_DAMP203"
        if by[prefix+"US950"]["pins"]["1"]!=vin or by[prefix+"US950"]["pins"]["6"]!=rawnet or by[prefix+"CE202"]["pins"]!={"1":rawnet,"2":g}:raise ValueError("203 boundary")
        add(scope,prefix+"RD203","PR02000201508JA100","1.5ohm +/-5% 2W candidate; pulse qualification OPEN",{"1":vin,"2":mid})
        add(scope,prefix+"CD203","25SVPF47M","47uF 25V polymer +/-20% ESR30mohm",{"1":mid,"2":g})
        add(scope,prefix+"CE203","16SVP330M","330uF 16V polymer +/-20% ESR16mohm",{"1":rawnet,"2":g})
    if a["parts"][:559]!=prior or len(added)!=6:raise ValueError("prior changed")
    for r in ("J9","J10","J11"):
        if by[r]["pins"]["1"] is not None:raise ValueError("external source restored")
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
    if seen!=set(nets) or any(len(x)<2 for x in nets.values()):raise ValueError("unclassified or dangling net")
    a["status"]="SOURCE_DAMPING_REVIEW_ONLY_G1_BLOCKED_G2_OPEN"
    a["delta203"]=dict(added=added,modified=[],removed=[])
    a["checks203"]=dict(refs=len(by),pins=sum(len(p["pins"]) for p in a["parts"]),nets=len(nets),nc=sum(n is None for p in a["parts"] for n in p["pins"].values()),domains=domains,prior_refs_exact=559,physical=False)
    a["limits"].append("203 RC damping and extra output buffer: passive component lumped model only, CT100nF remains outside tabulated range, independent sustained fault cutoff, actual eFuse/RCB/selector and physical acceptance open.")
    return a
def run_case(work,name,vin,load,L,dcr,rd,cap,ct,delay,kind,rcap,rr):
    tf=.040; off=tf+delay*1e-6
    # Source starts with a declared 1ms ramp; actual eFuse startup is not represented.
    target=12.5 if kind=="fault" else 0 if kind=="powerdown" else vin
    source=f"PWL(0 0 1m {vin} 40m {vin} 40.00005m {target} 44m {target})"
    en=f"PWL(0 0 3m 0 3.0001m 5 {off:.9f} 5 {off+50e-9:.9f} 0 44m 0)" if kind!="steady" else "PWL(0 0 3m 0 3.0001m 5 44m 5)"
    deck=f"""* 203 exact TPS22810 model; 202 energy filter plus separate RC damping and second buffer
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
XU ct en 0 qod vin vout TPS22810_TRANS
CCT ct 0 {ct}n
RQOD qod 0 1e12
VEN en 0 {en}
CLOCAL vout 0 1u
RESR1 vout bulk1 0.016
CBULK1 bulk1 0 {cap}u
RESR2 vout bulk2 0.016
CBULK2 bulk2 0 {cap}u
RLOAD vout 0 {load}
EDIFF diff 0 vout vin 1
BPR pwr 0 V=V(vin,snub)*V(vin,snub)/{rr}
.tran 0.2u 44m 0 0.2u
.meas tran v_pre FIND v(vout) AT=39.9m
.meas tran v_peak MAX v(vout) FROM=40m TO=44m
.meas tran vin_peak MAX v(vin) FROM=40m TO=44m
.meas tran vin_min MIN v(vin) FROM=40m TO=44m
.meas tran startup_min MIN v(vout) FROM=35m TO=39.9m
.meas tran startup_peak MAX v(vout) FROM=0 TO=39.9m
.meas tran i_start MIN i(VFAULT) FROM=0 TO=39.9m
.meas tran i_l_peak MAX i(LD) FROM=0 TO=44m
.meas tran i_l_min MIN i(LD) FROM=0 TO=44m
.meas tran v_end FIND v(vout) AT=43.9m
.meas tran reverse_delta MAX v(diff) FROM=40m TO=44m
.meas tran reverse_src MAX i(VFAULT) FROM=40m TO=44m
.meas tran snub_energy INTEG v(pwr) FROM=40m TO=44m
.meas tran snub_peak MAX v(pwr) FROM=40m TO=44m
.end
"""
    p=work/(name+".cir");p.write_text(deck);log=work/(name+".log")
    proc=subprocess.run(["ngspice","-b","-o",str(log),str(p)],cwd=work,capture_output=True,text=True,timeout=120)
    s=log.read_text(errors="replace")
    if proc.returncode or re.search(r"(?im)^\s*(?:fatal error|error:|error on line)",s):raise RuntimeError("ngspice failure "+name)
    m={}
    for k in ("v_pre","v_peak","vin_peak","vin_min","startup_min","startup_peak","i_start","i_l_peak","i_l_min","v_end","reverse_delta","reverse_src","snub_energy","snub_peak"):
        x=re.search(r"(?im)^\s*"+k+r"\s*=\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?)",s)
        if not x or not math.isfinite(float(x.group(1))):raise ValueError("missing "+name+" "+k)
        m[k]=float(x.group(1))
    if not 0<m["v_pre"]<=6:raise ValueError("invalid pre-event operating point")
    checks=dict(rail=4.75<=m["v_pre"]<=5.25 and m["startup_min"]>=4.75,peak=m["v_peak"]<=5.25,startup_peak=m["startup_peak"]<=5.25,switch_input=m["vin_peak"]<=18 and m["vin_min"]>=-.3,reverse_absmax=m["reverse_delta"]<=.3,startup_current=-m["i_start"]<=.5,linear_L_screen=max(abs(m["i_l_peak"]),abs(m["i_l_min"]))<=2.6)
    return dict(case=name,parameters=dict(vin=vin,load_R=load,L_uH=L,DCR=dcr,damping_R=rd,each_output_C_uF=cap,CT_nF=ct,delay_us=delay,kind=kind,snub_C_uF=rcap,snub_R=rr),measurements=m,checks=checks,all_screens=all(checks.values()))
def main():
    out=Path(os.environ["RUNNER_TEMP"])/"la08-h1-damping";out.mkdir(exist_ok=True)
    a=patch(Path(sys.argv[1]).read_bytes());candidate=out/"INTEGRATED_REVIEW_203.json";dump(candidate,a)
    if "--graph-only" in sys.argv:print(json.dumps(a["checks203"],indent=2));return
    work=out/"native";work.mkdir();(work/"vendor.lib").write_bytes(acquire());(work/".spiceinit").write_text("set ngbehavior=ps\n")
    cases=[("delay10_loaded",5.145,25,90,.10,9.5,264,95,10,"fault",37.6,1.575),
           ("delay20_light",5.145,1000,90,.10,9.5,264,95,20,"fault",37.6,1.575),
           ("low_input_startup",4.85,25,110,.10,10.5,396,105,0,"steady",56.4,1.425),
           ("source_collapse",5.145,1000,100,.079,10,330,100,0,"powerdown",47,1.5)]
    report=dict(status="INCOMPLETE",prior_sha256=BASE,candidate_sha256=sha(candidate.read_bytes()),graph=a["checks203"],vendor_model_sha256=MODEL,cases=[],errors=[],physical=False,production="BLOCKED",limitations=["Explicit source and EN stimulus, not eFuse/real latch.","Passive lumped equivalents and 1ms source ramp not guaranteed hardware bounds.","No-cut/DC isolation, actual RCB/SW9, nonlinear saturation, pulse SOA and physical acceptance remain open."])
    try:
        for row in cases:
            try:
                r=run_case(work,*row);report["cases"].append(r);print(json.dumps(r),flush=True)
            except Exception as e:report["errors"].append(dict(case=row[0],error=str(e)));print(str(e),flush=True)
        if not report["errors"]:report["status"]="NATIVE_DAMPING_EXECUTED_REVIEW_ONLY"
        dump(out/"DAMPING_ACCEPTANCE.json",report);print(json.dumps(report,indent=2))
    finally:(work/"vendor.lib").unlink(missing_ok=True)
    if report["errors"]:raise SystemExit(2)
if __name__=="__main__":main()
