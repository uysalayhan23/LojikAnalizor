"""H1-P5-OV3 separate review candidates, never a production netlist."""
import copy, hashlib, importlib.util, json, sys, csv
from itertools import product
from pathlib import Path
PINS={'power_buck.py':'0b38e16bc072616415bb37d727f0704837e61249','candidate.py':'0cc4303d58ff14c7a649310da27a2efbc911911d','protection.py':'8825594a3005c12f2104e0c45f7f4940af86c667','inherited_interface.json':'cf7f32e12ce2757e92639f95c5c1dc72388ff451','refinement.py':'1cb13c514af966906afd059d6e65cd61f1e1d626','field_template.json':'b8cf2e0e06d98dcb618a625769524f36f41a3e6b'}
def load(root):
    root=Path(root).resolve()
    for k,h in PINS.items():
        b=(root/k).read_bytes()
        if hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()!=h:raise ValueError('source identity '+k)
    spec=importlib.util.spec_from_file_location('pwr2',root/'power_buck.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
    m=p.load(root/'candidate.py');p.check_p3(p.p3_delta(root));return p,m

def design(p,m):
    base=p.design(m);parts=copy.deepcopy(base['parts']);by={x['ref']:x for x in parts};g='GND_L';raw='USB_5V_RAW';pre='BUCK5_UNPROTECTED'
    if by['UB905']['pins']['6']!=raw or by['UB905']['pins']['7']!=raw:raise ValueError('buck output mismatch')
    # Split source output from original P3 boundary; retain regulator feedback/caps upstream.
    for x in parts:
        for k,v in x['pins'].items():
            if v==raw:x['pins'][k]=pre
    parts += [m.part('UE906','TPS259470LRPWR',{1:'OV3_EN',2:'OV3_SENSE',3:None,4:None,5:pre,6:raw,7:'OV3_DVDT',8:g,9:'OV3_ILM',10:None}),m.pair('RE906','360k 1%',pre,'OV3_EN'),m.pair('RE907','150k 1%','OV3_EN',g),m.pair('RV906','34k 0.1%',pre,'OV3_SENSE'),m.pair('RV907','10k 0.1%','OV3_SENSE',g),m.pair('RI906','6.49k 0.1% candidate','OV3_ILM',g),m.pair('CD906','3300pF 50V candidate','OV3_DVDT',g)]
    # Alternative source, NOT a drop-in or a second supply wired in parallel.
    hot=copy.deepcopy(parts);hb={x['ref']:x for x in hot}
    hb['PS905']=m.part('PS905','TDK CC10-0512SF-E',{1:'VIN_FUSED5',2:'VIN_RET',3:'VIN_RET',4:None,5:g,6:None,7:'ISO12'})
    hot=[hb[x['ref']] for x in hot if x['ref']!='RP905']
    for x in hot:
        for k,v in x['pins'].items():
            if v=='ISO9':x['pins'][k]='ISO12'
    # Third mutually exclusive branch: direct 5V converter with the same OV stage.
    direct=[copy.deepcopy(x) for x in parts if x['ref'] in ('J905','F905')]
    direct += [m.part('PS915','REC3A-0505SW/H2',{2:'VIN_RET',3:'VIN_RET',9:None,11:None,14:pre,16:g,22:'VIN_FUSED5',23:'VIN_FUSED5'}),m.pair('CI925','22uF 50V candidate','VIN_FUSED5','VIN_RET'),m.pair('CO925','0.47uF ceramic',pre,g),m.pair('RP925','390R 1% 0.25W candidate',pre,g)]
    direct += copy.deepcopy(parts[-7:])
    return {'series_ov':parts,'hot_source_alternative':hot,'direct_source_alternative':direct,'boundary':raw,'p3_unchanged':True,'exclusive':True,'physical':False}

def screen():
    ov=[]
    for vt,vf,a,b,leak in product((1.183,1.223),(1.076,1.116),(34000*.9965,34000*1.0035),(10000*.9965,10000*1.0035),(-.1e-6,.1e-6)):
        ov.append({'trip_V':vt*(1+a/b)+a*leak,'release_V':vf*(1+a/b)+a*leak})
    rows=[]
    for i,r,eta,vin in product((.05,.1,.2),(.05,.1,.2),(.75,.9),(11.5,12.5)):
        # Separate P3 and added eFuse; extra 20mV + 45mohm conditional allocation.
        old=5*.985-.04-.03-.03-i*(r+.04485);lo=old-.02-i*.045
        hi=5*1.015+.04+.03;power=hi*(i+.002)/eta
        rows.append({'load_A':i,'path_ohm':r,'eta_assumed':eta,'iso12_V':vin,'series_min_V':lo,'upper_V':hi,'input_W':power,'input_A':power/vin,'required_fraction_of_9_6W':power/9.6,'series_in_target':lo>=4.75,'under_conditional_40pct_budget':power<=9.6*.4})
    # No pulse credit: an assumed slew times delay is sensitivity, not max delay.
    dyn=[{'slew_V_per_us':s,'delay_us':t,'upstream_at_cut_V':max(x['trip_V'] for x in ov)+s*t} for s,t in product((.01,.1,1),(1.2,5,20))]
    return {'ov':ov,'power':rows,'dynamic':dyn,'faults':{'OV divider top open':'BLOCKED','OV divider bottom short':'BLOCKED','eFuse FET short':'BLOCKED','OV auto recovery':'NOT_LATCHED; qualified rearm OPEN','fault indication':'FLT not asserted for OV; no safety credit','step fault':'UNKNOWN; upstream step may propagate before cutoff'},'physical':False}

def field(m,ranges):
    # Separate high-range review only. Both floating sources and both rectifiers.
    if len(ranges)!=8 or any(v not in (12,24) for v in ranges):raise ValueError('3.3/5V insufficient headroom; review only 12/24V')
    out=copy.deepcopy(m.field(ranges))
    for ch,b in enumerate(out,1):
        f=f'F{ch}_';n=lambda x:f+x
        by={x['ref']:x for x in b}
        if by[f'RF1{ch}']['pins']['1']!=n('IN') or by[f'RF8{ch}']['pins']['2']!=n('LED_A'):raise ValueError('field baseline mismatch')
        b[:]=[x for x in b if x['ref'] not in {f'RF{i}{ch}' for i in range(1,9)}]
        b += [m.pair(f'DR6{ch}','BAV21-TAP K1 A2',n('REV_MID'),n('IN')),m.pair(f'DRX6{ch}','BAV21-TAP K1 A2',n('REG_IN'),n('REV_MID'))]
        for k,a,z in [(1,'REG_IN','REG_MID'),(2,'REG_MID','LED_A')]:
            # Named leads from NDV bottom view; numeric CAD pin mapping explicitly OPEN.
            sense=n('SET'+str(k));b += [m.part(f'UC6{k}{ch}','LM134H/NOPB named leads; CAD pad numbers OPEN',{'V+':n(a),'V-':n(z),'R':sense}),m.pair(f'RS6{k}{ch}','22R 1% candidate',sense,n(z))]
    return out

def field_screen():
    cases=[]
    for v,n,tc,r,err in product((2.97,4.5,10.8,19.2,28.8),(1,2),(-40,25,125),(22*.984,22*1.016),(.95,1.05)):
        i=.0677/r*(tc+273.15)/298.15*err
        head=v-1.85-2*1.1-n*1.0
        cases.append({'vin_V':v,'intact_sources':n,'Tj_assumed_C':tc,'I_mA':i*1000,'headroom_V':head,'conditional_current':head>=0 and .002<=i-1.85/98400 and i<=.006,'single_source_power_bound_W':v*i,'Tj_at_85C_440K_W':85+440*v*i})
    return {'rows':cases,'limitations':'Voltage and temperature model only. Series current-source interaction, self-heating, reverse diode leakage, shorts and transient unknown. Named leads are not approved CAD pins. LTC4365 36ms recovery rejected in logic path. 3.3/5 remain BLOCKED.', 'physical':False}

def verify_field_boundary(root,blocks):
    # Compare genuine P4 source-derived R19A field template, not a reconstructed full model.
    spec=importlib.util.spec_from_file_location('p4',Path(root).resolve()/'refinement.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    original=m.inherited_fields();checks=[]
    for ch,(old,new) in enumerate(zip(original,blocks),1):
        a={x['ref']:x for x in old};b={x['ref']:x for x in new};f=f'F{ch}_'
        if a[f'JIN{ch}']['pins']!=b[f'JIN{ch}']['pins']:raise ValueError('terminal mismatch')
        u=a[f'UO{ch}']['pins'];v=b[f'UO{ch}']['pins']
        if u['3']!=v['4'] or u['4']!=v['5'] or v['6']!='+5V_L':raise ValueError('logic boundary mismatch')
        allowed={f+'IN',f+'RET','GND_L','+5V_L',f'SIG{ch}'}
        if any(n not in allowed and not n.startswith(f) for x in new for n in x['pins'].values() if n is not None):raise ValueError('domain mismatch')
        checks.append(ch)
    if checks!=list(range(1,9)):raise ValueError('eight channels required')
    return checks

def extra_screen():
    direct=[]
    for t,i,r in product((25,70,85),(.05,.1,.2),(.05,.1,.2)):
        # REC3A accuracy typical; additive full ripple and temperature allocation.
        delta=5*(.02+.003+.006+abs(t-25)*.0005)+.05
        lo=5-delta-.030-i*(r+.04485)-.020-i*.045;hi=5+delta
        total=i+hi/(390*.99)+.002
        direct.append(dict(ambient_C=t,load_A=i,path_ohm=r,rail_lower_V=lo,rail_upper_V=hi,source_load_A=total,capacity_conditional=total<=.6,voltage_conditional=lo>=4.75 and hi<=5.25,regulation_load_min_A=i+(5-delta)/(390*1.01)))
    wrong=[]
    for selected,r in ((3.3,66.5),(5,150),(12,360),(24,750)):
        for applied,endpoint,short in product((3.3,5,12,24),(0,1),(False,True)):
            v={3.3:(2.97,3.63),5:(4.5,5.5),12:(10.8,13.2),24:(19.2,28.8)}[applied][endpoint]
            i=v/(r*.984*(7 if short else 8))
            wrong.append(dict(selected_V=selected,applied_V=applied,input_V=v,one_R_short=short,zero_VF_mA=i*1000,resistor_upper_W=i*i*r*1.016,exceeds_LED_absolute_10mA_screen=i>.010))
    thermal=[]
    for v,t,err,r in product((2.97,4.5,10.8,19.2,28.8),(-40,25,85),(.95,1.05),(22*.984,22*1.016)):
        # Worst single remaining current source takes entire input; PTAT fixed point, conditional.
        k=.0677*err/(r*298.15);i=k*(t+273.15)/(1-k*v*440);tj=t+440*v*i
        thermal.append(dict(input_V=v,ambient_C=t,current_model_mA=i*1000,junction_model_C=tj,headroom_V=v-2*1.1-1.85-1.0,within_125C_model=tj<=125))
    return dict(direct=direct,wrong_range=wrong,single_source_electrothermal=thermal,physical=False)

def generate(root,out):
    p,m=load(root);d=design(p,m);f=field(m,[12,24]*4);s=screen();fs=field_screen();out=Path(out);out.mkdir()
    data={'power':d,'power_screen':s,'field':f,'field_screen':fs,'extra_screen':extra_screen(),'original_field_boundary':verify_field_boundary(root,f),'full_R19A':'NOT_RUN','physical':False}
    (out/'REVIEW.json').write_text(json.dumps(data,indent=2)+'\n')
    with (out/'PIN_MAP.csv').open('w',newline='') as h:
        w=csv.writer(h);w.writerow(['variant','ref','value','pin_or_named_lead','net'])
        for name,ps in [('series',d['series_ov']),('hot',d['hot_source_alternative']),('direct',d['direct_source_alternative']),('field',[x for b in f for x in b])]:
            w.writerows((name,x['ref'],x['value'],k,v) for x in ps for k,v in x['pins'].items())
    return data
if __name__=='__main__':generate(*sys.argv[1:])
