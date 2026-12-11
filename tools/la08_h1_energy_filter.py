"""H1 energy-limiting review delta + real TI transient, no physical release."""
import copy, hashlib, io, json, math, os, re, subprocess, sys, urllib.request, zipfile
from pathlib import Path
from collections import defaultdict
BASE="2b998badd17188721467a5a20b99f4ea822d9a51dda6533daa62a7197a1621b7"
MODEL="a4d40a9ae0c13f6e3d1fb88e9bcdd0cf08975afbfb2abb4c631edf8744d04ab2"
ARCHIVE="4629d334d1c8db74fee488b7861d7529ef31964a5ee4eb9ae8d9b986400a302e"
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(path,a):path.write_text(json.dumps(a,indent=2)+"\n")
def patch(raw):
    if sha(raw)!=BASE:raise ValueError("exact 199 graph identity")
    a=json.loads(raw); old=copy.deepcopy(a["parts"]); by={p["ref"]:p for p in a["parts"]}
    if len(by)!=553 or a["production"]!="BLOCKED" or a["physical"]:raise ValueError("baseline status")
    edits=[]; added=[]
    def check(r,p,n):
        if by[r]["pins"][p]!=n:raise ValueError("baseline pin "+r)
    def add(scope,ref,mpn,val,pins):
        if ref in by:raise ValueError("collision")
        p=dict(ref=ref,source_ref=ref.split("/")[-1],scope=scope,value=val,mpn_candidate=mpn,pins=pins,footprint_status="OPEN")
        a["parts"].append(p);by[ref]=p;added.append(ref)
    for scope,prefix,npre,g,rawnet in [
        ("L_MODULE","L_MODULE/","","GND_L","USB_5V_RAW"),
        ("A_MODULE","A_MODULE/A_MODULE_","A_MODULE_","GND_A","A_MODULE_USB_5V_RAW")]:
        before=npre+"OV5_BETWEEN"; split=npre+"OV_ENERGY_IN"
        check(prefix+"UE906","6",before);check(prefix+"US950","1",before);check(prefix+"US950","6",rawnet)
        check(prefix+"CI950","1",before);check(prefix+"CI950","2",g);check(prefix+"CT950","2",g)
        by[prefix+"UE906"]["pins"]["6"]=split
        edits.append(dict(ref=prefix+"UE906",pin="6",old_net=before,new_net=split))
        p=by[prefix+"CT950"];oldval=p["value"]
        if oldval!="2200pF 50V candidate":raise ValueError("CT baseline")
        p["value"]="100nF 50V C0G 5% candidate";p["mpn_candidate"]="C1206C104J5GACTU"
        edits.append(dict(ref=p["ref"],old_value=oldval,new_value=p["value"]))
        add(scope,prefix+"LE202","RFS1317-104KL","100uH +/-10%, 79mohm max at 25C",{"1":split,"2":before})
        add(scope,prefix+"RE202","PR02000201009JA100","10ohm +/-5% 2W pulse resistor candidate",{"1":split,"2":before})
        add(scope,prefix+"CE202","16SVP330M","330uF 16V polymer +/-20%, ESR 16mohm at 100kHz",{"1":rawnet,"2":g})
    for r in ("J9","J10","J11"):check(r,"1",None)
    check("U952","1","GND_L");check("J906","1","RX_VIO_A")
    check("L_MODULE/US950","3","B_ARM_Q");check("A_MODULE/A_MODULE_US950","3","A_MODULE_B_ARM_Q")
    # Exact non-target preservation, no unrelated component/net changes.
    before_by={p["ref"]:p for p in old}
    changed=[r for r,p in before_by.items() if by[r]!=p]
    if set(changed)!={e["ref"] for e in edits} or len(added)!=6:raise ValueError("delta scope")
    nets=defaultdict(list);graph=defaultdict(set)
    for p in a["parts"]:
        for k,n in p["pins"].items():
            if n is not None:nets[n].append(p["ref"]+"."+k);graph[n]
        v=p["value"];pins=p["pins"]
        if v=="6N137":groups=[("2","3"),("5","6","7","8")]
        elif v.startswith("TLP2361"):groups=[("1","3"),("4","5","6")]
        elif v.startswith("TDK CC10-") or v.startswith("CC1R5-"):groups=[("1","2","3"),("5","6","7")]
        else:groups=[tuple(pins)]
        for group in groups:
            ns={pins[k] for k in group if k in pins}-{None}
            for n in ns:graph[n].update(ns-{n})
    roots=["GND_L","GND_A"]+[f"F{k}_RET" for k in range(1,9)]+["VIN_RET","A_MODULE_VIN_RET","FIELD_BUS_RET"]
    seen=set();domains=[]
    for r in roots:
        reach={r};todo=[r]
        while todo:
            extra=graph[todo.pop()]-reach;reach.update(extra);todo.extend(extra)
        if reach&seen:raise ValueError("domain bridge "+r)
        seen.update(reach);domains.append(dict(root=r,nets=len(reach)))
    if seen!=set(nets) or any(len(x)<2 for x in nets.values()):raise ValueError("unclassified or dangling nets")
    a["status"]="SOURCE_ENERGY_FILTER_REVIEW_ONLY_G1_BLOCKED_G2_OPEN"
    a["delta202"]={"edits":edits,"added":added}
    a["checks202"]=dict(refs=len(by),pins=sum(len(p["pins"]) for p in a["parts"]),nets=len(nets),nc=sum(n is None for p in a["parts"] for n in p["pins"].values()),domains=domains,original_refs_preserved=len(before_by),original_unchanged_refs=len(before_by)-len(changed),external_supply_pins_nc=True,physical=False)
    a["limits"].append("Energy filter and CT change are an unqualified review candidate; inductor saturation, layout ESL, actual eFuse/RCB/selector, DC rail, startup, latch/fault and physical acceptance remain open. Earlier checks199 describe prior graph only.")
    return a
def acquire():
    req=urllib.request.Request("https://www.ti.com/lit/zip/SLVMBV7",headers={"User-Agent":"Mozilla/5.0"})
    with urllib.request.urlopen(req,timeout=40) as r:b=r.read(3000000)
    if sha(b)!=ARCHIVE:raise ValueError("archive identity")
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        if z.testzip():raise ValueError("CRC")
        ns=[n for n in z.namelist() if n.lower().endswith(".lib")]
        if len(ns)!=1:raise ValueError("ambiguous library")
        raw=z.read(ns[0])
    if sha(raw)!=MODEL:raise ValueError("model identity")
    if not re.search(r"(?im)^\s*\.subckt\s+TPS22810_TRANS\s+CT\s+EN_UVLO\s+GND\s+QOD\s+VIN\s+VOUT(?:\s|$)",raw.decode("latin1")):raise ValueError("model interface")
    return raw
def run_case(work,name,vin,rs,load,L,dcr,rd,cap,esr,ct,delay_us, fault=True):
    # Measured switch input and raw rail. Existing C9521 is represented as ideal 1uF;
    # Coilcraft L/DCR and Panasonic C/ESR are lumped engineering equivalents, not vendor full models.
    tf=0.030
    source=f"PWL(0 {vin} 30m {vin} 30.00005m 12.5 34m 12.5)" if fault else str(vin)
    off=tf+(delay_us or 0)*1e-6
    en=f"PWL(0 0 1m 0 1.0001m 5 {off:.9f} 5 {off+50e-9:.9f} 0 34m 0)" if fault and delay_us is not None else "PWL(0 0 1m 0 1.0001m 5 34m 5)"
    deck=f"""* LA08 H1 energy filter review: exact vendor switch, upstream eFuse replaced by explicit fault stimulus
.include vendor.lib
VFAULT src 0 {source}
RS src energy {rs}
LD energy ld_mid {L}u
RDCR ld_mid vin {dcr}
RDAMP energy vin {rd}
CIN vin 0 1u
XU ct en 0 qod vin vout TPS22810_TRANS
CCT ct 0 {ct}n
RQOD qod 0 1e12
VEN en 0 {en}
CLOCAL vout 0 1u
RESR vout cbulk {esr}
CBULK cbulk 0 {cap}u
RLOAD vout 0 {load}
.tran 0.2u 34m 0 0.2u
.meas tran v_pre FIND v(vout) AT=29.9m
.meas tran v_peak MAX v(vout) FROM=30m TO=34m
.meas tran vin_peak MAX v(vin) FROM=30m TO=34m
.meas tran vin_min MIN v(vin) FROM=30m TO=34m
.meas tran startup_min MIN v(vout) FROM=25m TO=29.9m
.meas tran startup_peak MAX v(vout) FROM=0 TO=29.9m
.meas tran i_start MIN i(VFAULT) FROM=0 TO=29.9m
.meas tran i_l_peak MAX i(LD) FROM=0 TO=34m
.meas tran i_l_min MIN i(LD) FROM=0 TO=34m
.meas tran v_end FIND v(vout) AT=33.9m
.end
"""
    p=work/(name+".cir");p.write_text(deck);log=work/(name+".log")
    proc=subprocess.run(["ngspice","-b","-o",str(log),str(p)],cwd=work,capture_output=True,text=True,timeout=100)
    s=log.read_text(errors="replace")
    if proc.returncode or re.search(r"(?im)^\s*(?:fatal error|error:|error on line)",s):raise RuntimeError("ngspice failure "+name)
    m={}
    for k in ("v_pre","v_peak","vin_peak","vin_min","startup_min","startup_peak","i_start","i_l_peak","i_l_min","v_end"):
        x=re.search(r"(?im)^\s*"+k+r"\s*=\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?)",s)
        if not x or not math.isfinite(float(x.group(1))):raise ValueError("missing "+name+" "+k)
        m[k]=float(x.group(1))
    if not 0<m["v_pre"]<=6:raise ValueError("invalid pre-fault operating point "+name)
    return dict(case=name,parameters=dict(vin=vin,source_R=rs,load_R=load,L_uH=L,DCR=dcr,damping_R=rd,C_uF=cap,ESR=esr,CT_nF=ct,delay_us=delay_us,fault=fault),measurements=m,rail_ok=4.75<=m["v_pre"]<=5.25 and m["startup_min"]>=4.75,startup_ov_ok=m["startup_peak"]<=5.25,peak_ok=m["v_peak"]<=5.25,switch_input_ok=m["vin_peak"]<=18 and m["vin_min"]>=-0.3,startup_current_le_0_5A=-m["i_start"]<=0.5,inductor_current_le_2_6A=max(abs(m["i_l_peak"]),abs(m["i_l_min"]))<=2.6)
def main():
    source=Path(sys.argv[1]);out=Path(os.environ["RUNNER_TEMP"])/"la08-h1-energy";out.mkdir(exist_ok=True)
    candidate=patch(source.read_bytes());dump(out/"INTEGRATED_REVIEW_202.json",candidate)
    if "--graph-only" in sys.argv:
        print(json.dumps(candidate["checks202"],indent=2));return
    work=out/"native";work.mkdir();(work/"vendor.lib").write_bytes(acquire());(work/".spiceinit").write_text("set ngbehavior=ps\n")
    # One topology; baseline fault only applied to changed circuit, no old deck rerun.
    # 90uH/0.10ohm, 264uF, ESR 16mohm are declared lumped stress settings;
    # SRF, ESL, nonlinear saturation and component temperature models not included.
    cases=[
      ("original_fault_repaired",5.145,.2,25,100,.079,10,330,.016,100,0,True),
      ("delayed_cut_10us",5.145,.2,25,90,.10,9.5,264,.016,95,10,True),
      ("delayed_cut_20us_light",5.145,.2,1000,90,.10,9.5,264,.016,95,20,True),
      ("low_rail",4.85,.2,25,110,.10,10.5,396,.016,105,0,False),
      ("no_cut_negative",5.145,.2,25,90,.10,9.5,264,.016,95,None,True)
    ]
    report=dict(status="INCOMPLETE",source_sha256=BASE,candidate_sha256=sha((out/"INTEGRATED_REVIEW_202.json").read_bytes()),graph=candidate["checks202"],vendor_model_sha256=MODEL,ngspice_version=subprocess.check_output(["ngspice","--version"],text=True),cases=[],errors=[],physical=False,production="BLOCKED",limitations=["Exact TI switch model only; passive equivalents are datasheet lumped parameters, not full vendor models.","Source is explicit fault stimulus; eFuse, LM73100, comparator/latch and actual board parasitics not simulated.","No-cut scenario is deliberately negative; finite delay values are not guaranteed upper limits."])
    try:
        for args in cases:
            try:
                row=run_case(work,*args);report["cases"].append(row);print(json.dumps(row),flush=True)
            except Exception as e:report["errors"].append(dict(case=args[0],error=str(e)));print(str(e),flush=True)
        if not report["errors"] and len(report["cases"])==len(cases):report["status"]="NATIVE_CHANGED_CIRCUIT_EXECUTED_REVIEW_ONLY"
        dump(out/"ENERGY_ACCEPTANCE.json",report);print(json.dumps(report,indent=2))
    finally:
        (work/"vendor.lib").unlink(missing_ok=True)
    if report["errors"]:raise SystemExit(2)
if __name__=="__main__":main()
