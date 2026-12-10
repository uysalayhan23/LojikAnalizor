"""Separate H1-P5-PWR2 candidate; not an approved design or PCB."""
import copy, csv, hashlib, importlib.util, json, sys
from itertools import product
from pathlib import Path
PIN='0cc4303d58ff14c7a649310da27a2efbc911911d'

def load(path):
    path=Path(path).resolve(); b=path.read_bytes()
    if hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()!=PIN:
        raise ValueError('P5 source mismatch')
    spec=importlib.util.spec_from_file_location('p5',path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def design(m):
    base=m.supply()['parts']; by={p['ref']:p for p in base}
    g='GND_L'; raw='ISO9'; out='USB_5V_RAW'
    if by['PS905']['pins']!={'1':'VIN_RET','2':'VIN_FUSED5','3':None,'5':None,'6':raw,'7':g,'8':None} or by['UL905']['pins']['1']!=out:
        raise ValueError('unexpected source interface')
    # Separate alternative, never connect both regulators to the same output.
    parts=[copy.deepcopy(p) for p in base if p['ref'] not in ('UL905','CI905','CO905','CN905')]
    parts += [m.part('UB905','LMZM23601V5SILR',{1:g,2:g,3:raw,4:raw,5:'BUCK_PGOOD',6:out,7:out,8:None,9:None,10:None,'EP':g}),
              m.pair('CI915','TDK C3225X7R1H106M250AC 10uF 50V',raw,g),
              m.pair('CO915','22uF 16V X7R candidate; effective total >=15uF',out,g),
              m.pair('CO916','22uF 16V X7R candidate; effective total <=220uF',out,g),
              m.pair('RPG915','10k 1%',out,'BUCK_PGOOD'),m.part('TP915','PGOOD test point only',{1:'BUCK_PGOOD'})]
    return {'parts':parts,'replaces_in_separate_candidate':['UL905','CI905','CO905','CN905'],'boundary':{'output':out,'return':g,'required_next':'P3 U951 reverse supply candidate; J11.1 USB_5V_RAW, not active J11 USB_5V'},'physical':False}

def p3_delta(path):
    root=Path(path).resolve()
    pins={'protection.py':'8825594a3005c12f2104e0c45f7f4940af86c667','inherited_interface.json':'cf7f32e12ce2757e92639f95c5c1dc72388ff451'}
    for name,h in pins.items():
        b=(root/name).read_bytes()
        if hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()!=h:raise ValueError('P3 source mismatch '+name)
    spec=importlib.util.spec_from_file_location('p3',root/'protection.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m.overlay(json.loads((root/'inherited_interface.json').read_text()))

def check_p3(delta):
    d=delta['reverse_supply']; by={p['ref']:p for p in d['add']}
    if {'ref':'J11','pin':'1','old_net':'USB_5V','new_net':'USB_5V_RAW'} not in d['edits'] or by['U951']['pins']['5']!='USB_5V_RAW' or by['U951']['pins']['6']!='USB_5V':
        raise ValueError('RCB boundary mismatch')
    return True

def screen(m):
    rows=[]
    # +/-1.5% initial open-loop accuracy; additional static and dynamic allowances assumed.
    # PFM no-load and transients outside this screen. Efficiency bounds are sensitivities.
    for vin,i,r,eta,t in product((8.5,9.5),(.05,.1,.2),(.05,.1,.2),(.75,.90),(70,85)):
        lo=5*.985-.040-.030-.030-i*(r+.04485); hi=5*1.015+.040+.030
        p=hi*(i+.001); loss=p*(1/eta-1)
        converter_A=p/(eta*vin)+vin/(240*.99)
        old_loss=(vin-5*.975)*i+vin*.010
        # 85 C graph: 30% load limit, conservatively 30% of 333mA.
        max_a=.333*(1 if t==70 else .30)
        rows.append(dict(V9=vin,I_A=i,path_ohm=r,efficiency_assumed=eta,ambient_C=t,rail_min_V=lo,rail_max_V=hi,buck_loss_W=loss,old_LDO_loss_W=old_loss,converter_load_A=converter_A,converter_limit_A=max_a,theta_required_K_W=(125-t)/loss,conditional_rail=lo>=4.75 and hi<=5.25,conditional_converter=converter_A<=max_a))
    return {'rows':rows,'minimum_preload_A':8.5/(240*1.01),'max_preload_W':9.5**2/(240*.99),'capacitors':{'buck_output_effective_min_uF':15,'buck_output_max_uF':220,'local_nominal_uF':44,'downstream_100uF_inrush':'OPEN; RCB slew/current interaction not represented'},'faults':{'buck_high_side_short':'BLOCKED; ISO9 may reach output; independent OV acceptance required','PGOOD':'monitor only; threshold and delay unsuitable for guaranteed rail protection','reverse_output_above_input':'BLOCKED until P3 RCB and rail collapse proven','source_off':'UNKNOWN','source_short':'fuse coordination OPEN','no_load':'PFM regulation OPEN'},'physical':False}

def generate(base,p3,out):
    m=load(base); check_p3(p3_delta(p3)); d=design(m); s=screen(m); out=Path(out);out.mkdir()
    for name,obj in [('POWER_CANDIDATE.json',d),('POWER_SCREEN.json',s)]: (out/name).write_text(json.dumps(obj,indent=2)+'\n')
    with (out/'POWER_PIN_MAP.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['ref','value','pin','net']);w.writerows((p['ref'],p['value'],k,v) for p in d['parts'] for k,v in p['pins'].items())
    return d,s
if __name__=='__main__':generate(*sys.argv[1:])
