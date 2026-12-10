"""OV5 refinement of OV4 only. No manufacture, hardware or safety acceptance.
Pinned base directory contains OV4 and its six earlier sources, RX2 and P2 extract.
"""
import copy, csv, hashlib, importlib.util, json, math, sys
from itertools import product
from pathlib import Path
PINS={'precision_review.py':'8c020500dfdb68f8d3fe8064a01cd13e0f059669','rx_sink.py':'666ea931462293f1b8a4a671b524e49ee722dbc3','p2_interface.json':'9223b6ade2fb1dbcbc6c8618ed57639f73371974'}

def load(root):
    root=Path(root).resolve()
    def module(name):
        s=importlib.util.spec_from_file_location(name,root/(name+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
    for k,h in PINS.items():
        b=(root/k).read_bytes()
        if hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()!=h:raise ValueError('source mismatch '+k)
    p=module('precision_review');v,a,m=p.load(root)
    rx=module('rx_sink');return p,v,a,m,rx

def power(p,v,a,m):
    d=copy.deepcopy(p.power(v,a,m));by={x['ref']:x for x in d['parts']};g='GND_L';mid='OV5_BETWEEN';raw='USB_5V_RAW'
    if by['UE906']['pins']['6']!=raw or by['UL940']['pins']['5']!='ARM_Q':raise ValueError('OV4 boundary')
    by['UE906']['pins']['6']=mid
    d['parts'] += [m.part('US950','TPS22810DBVR',{1:mid,2:g,3:'ARM_Q',4:'CT_OV5',5:None,6:raw}),m.pair('CI950','1uF 25V effective >=1uF',mid,g),m.pair('CT950','2200pF 50V candidate','CT_OV5',g)]
    d.update(scope='Same OV4 TDK branch with distinct second series switch, common ARM_Q. QOD NC; no safety credit for common control or reverse faults.',physical=False)
    return d

def fault_screen():
    rows=[]
    for arm,coarse_ok,short1,short2 in product((False,True),repeat=4):
        first=short1 or (arm and coarse_ok);second=short2 or arm
        rows.append(dict(arm=arm,coarse_ok=coarse_ok,efuse_short=short1,switch_short=short2,conducting=first and second))
    return rows

def rail(p):
    # 105mohm max at 5V/200mA/85C. At other load points use as sensitivity.
    rows=[]
    for x in p.rail():
        y=dict(x);y['rail_after_second_V']=x['rail_min_V']-.105*x['I_A'];y['conditional']=y['rail_after_second_V']>=4.75 and x['conditional'];y['switch_loss_W']=.105*x['I_A']**2;rows.append(y)
    return rows

def transient(p):
    # Conditional step response of lumped RC, zero load, ideal source held until cut.
    # R/C/delay are explicit assumptions; not a guaranteed upper bound for real circuitry.
    trip=max(x['trip_V'] for x in p.threshold());rows=[]
    for r,c,us in product((.05,.2,1.),(80e-6,120e-6),(1.2,3.3,10.,20.)):
        src=12.5;initial=5.145;peak=src-(src-initial)*math.exp(-us*1e-6/(r*c));deadline=-r*c*math.log((src-5.25)/(src-initial))*1e6
        rows.append(dict(path_ohm=r,C_uF=c*1e6,delay_us=us,peak_V=peak,deadline_us=deadline,conditional=peak<=5.25))
    # Static trip headroom is not sufficient under a ramp or step.
    ramps=[dict(slew_V_us=s,delay_us=t,upstream_V=trip+s*t,conditional=trip+s*t<=5.25) for s,t in product((.001,.01,.1,1.),(1.2,3.3,10.,20.))]
    return dict(step=rows,ramp=ramps,physical=False,limitations='Ideal zero-load RC only; source impedance, actual switch delay, C tolerance/bias, inductance, RCB, peak, pulse energy and fault control unqualified.')

def field(p,m):
    out=copy.deepcopy(p.field(m))
    for ch,b in enumerate(out,1):
        by={x['ref']:x for x in b};f=f'F{ch}_';end=f+'LED_A'
        if by[f'RF948{ch}']['pins']['2']!=end:raise ValueError('OV4 field boundary')
        for k in range(1,8):by[f'RF94{k}{ch}']['value']='560R 1% 0.25W candidate'
        by[f'RF947{ch}']['pins']['2']=end;b.remove(by[f'RF948{ch}'])
        for k in ('RL94','RM94'):by[k+str(ch)]['value']='2k 1% 1W candidate'
    return out

def field_screen(p):
    th=p.field_screen()['trip_min_V'];rows=[]
    for v,scale,short in product((10.8,13.2),(.984,1.016),(False,True)):
        r=560*scale*(6 if short else 7);lo=(v-1.85-.9)/r-1.85/98400;hi=v/r
        rows.append(dict(V12=v,one_R_short=short,IF_min_mA=lo*1000,IF_max_mA=hi*1000,conditional=lo>=.002 and hi<=.004))
    # Max divider/bleed resistance and +/-5uA input leakage influence terminal.
    req=1/(1/(4000*1.016)+1/(24020*1.016));off=[]
    for u in (50,100,200,500):
        voltage=(u+5)*1e-6*req;off.append(dict(leak_uA=u,terminal_upper_V=voltage,threshold_lower_V=th,conditional=voltage<th))
    return dict(led=rows,off=off,burden_total_W=28.8**2/(4000*.984),single_burden_short_W=28.8**2/(2000*.984),physical=False,limitations='Conditional input-current model; real OFF leakage and clamps, signal-source drive, reverse, open burden, 85C resistor derating, eight floating supplies and timing remain OPEN.')

def harness(root,power,m,rx):
    # One reusable isolated protected module, two alternative destination ports, never parallel raw outputs.
    base=json.loads((Path(root)/'inherited_interface.json').read_text());p2=json.loads((Path(root)/'p2_interface.json').read_text())[0];b={x['ref']:x for x in p2}
    # Import P3 through original PWR2 API (identity checked by OV3 load).
    spec=importlib.util.spec_from_file_location('pr3',Path(root)/'protection.py');pr=importlib.util.module_from_spec(spec);spec.loader.exec_module(pr);d=pr.overlay(base)['reverse_supply'];rd=rx.design(m)
    by={x['ref']:x for x in d['add']};rb={x['ref']:x for x in rd['add']};pw={x['ref']:x for x in power['parts']}
    routes=[]
    for j,ref,out in [('J11','U951','USB_5V'),('J10','U952','EXT_5V')]:
        raw=out+'_RAW'
        if b[j]['pins']!={'1':out,'2':'GND_L'}:raise ValueError('source port mismatch')
        if dict(ref=j,pin='1',old_net=out,new_net=raw) not in d['edits'] or by[ref]['pins']['5']!=raw or by[ref]['pins']['6']!=out:raise ValueError('P3 supply boundary')
        routes.append(dict(port=j,source_output=pw['US950']['pins']['6'],source_return='GND_L',destination_raw=raw,destination_return='GND_L',rcb=ref,selector_pin='1' if j=='J11' else '3',scope='exclusive module assignment; separate qualified units required for simultaneous connection'))
    if b['J9']['pins']!={'1':'ADAPTER_5V','2':'GND_A','3':'ADAPTER_TX','4':'ADAPTER_RX'} or rb['J906']['pins']!={'1':'RX_VIO_A','2':'GND_A'}:raise ValueError('adapter contract')
    adapter=[dict(port='J9.1',source='qualified separate regulated 5V A domain (OPEN)',net='ADAPTER_5V'),dict(port='J9.2',source='adapter GND / A return',net='GND_A'),dict(port='J9.3',source='adapter TXD',net='ADAPTER_TX'),dict(port='J9.4',source='adapter RXD',net='ADAPTER_RX'),dict(port='J906.1',source='adapter actual VCCIO (DEV-09716 v24 POWER candidate)',net='RX_VIO_A'),dict(port='J906.2',source='adapter GND',net='GND_A')]
    return dict(power_routes=routes,adapter=adapter,blocked=['USB VBUS to ADAPTER_5V without qualification','RX_VIO_A tied to ADAPTER_5V without actual VCCIO evidence','GND_A tied to GND_L','both raw destinations wired to one module simultaneously','ordinary direct Pro Mini programmer'],physical=False)

def generate(root,out):
    root=Path(root).resolve();p,v,a,m,rx=load(root);pw=power(p,v,a,m);f=field(p,m);checks=p.verify_domains(v,root,f);out=Path(out);out.mkdir()
    d=dict(power=pw,rail=rail(p),faults=fault_screen(),transient=transient(p),field=f,field_screen=field_screen(p),field_boundary=checks,harness=harness(root,pw,m,rx),full_R19A='NOT_RUN',physical=False)
    (out/'REVIEW.json').write_text(json.dumps(d,indent=2)+'\n')
    with (out/'PIN_MAP.csv').open('w',newline='') as h:
        w=csv.writer(h);w.writerow(['scope','ref','value','pin','net']);w.writerows((s,x['ref'],x['value'],k,n) for s,ps in [('power',pw['parts']),('field',[x for b in f for x in b])] for x in ps for k,n in x['pins'].items())
    return d
if __name__=='__main__':generate(*sys.argv[1:])
