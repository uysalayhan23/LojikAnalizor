"""Refine OV5 in a separate review candidate. No physical safety credit."""
import copy,hashlib,importlib.util,json,csv,sys
from itertools import product
from pathlib import Path
PIN='20d9d6aed3ada6a37cc24571df34e93c28fcf248'

def load(root):
    root=Path(root).resolve();path=root/'disconnect_review.py';b=path.read_bytes()
    if hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()!=PIN:raise ValueError('OV5 identity')
    spec=importlib.util.spec_from_file_location('ov5',path);d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
    return d,*d.load(root)

def control(d,p,v,a,m):
    old=d.power(p,v,a,m);out=copy.deepcopy(old);by={x['ref']:x for x in out['parts']}
    if by['US950']['pins']['3']!='ARM_Q' or by['QN940']['pins']['G']!='ARM_Q':raise ValueError('OV5 control mismatch')
    # Duplicate only sensing, PG, clock and latch, not the first switch driver.
    refs=['UH940','CH941','CH942','CH943','UR940','CR941','CR942','UC940','CC941','RT941','RB941','RP941','RP942','US941','CS943','UL940','CL941','US940','CS941','RS941','RS942','CS942','SW940','RG941']
    common={'ISO12','GND_L','BUCK5_UNPROTECTED',None}
    def rename(net):return net if net in common else 'B_'+net
    for ref in refs:
        q=copy.deepcopy(by[ref]);q['ref']='B_'+ref;q['pins']={k:rename(n) for k,n in q['pins'].items()};out['parts'].append(q)
    by['US950']['pins']['3']='B_ARM_Q'
    if len({x['ref'] for x in out['parts']})!=len(out['parts']):raise ValueError('duplicate refs')
    out.update(scope='Two separate sensing/reference/PG/arm chains; common ISO12, GND_L, upstream fault and component family remain common causes; no safety credit',physical=False)
    return out

def faults():
    rows=[]
    # Stuck high controller or shorted switch considered individually and in combination.
    for a,b,s1,s2 in product((False,True),repeat=4):
        first=a or s1;second=b or s2
        rows.append(dict(A_stuck_high=a,B_stuck_high=b,switch1_short=s1,switch2_short=s2,conduction_on_OV=first and second,single_fault=sum((a,b,s1,s2))==1))
    return rows

def energy():
    # Constant net charging current sensitivity; excludes parasitics and stored inductor energy.
    # The eFuse steady current limit is NOT a guaranteed transient current bound.
    rows=[]
    for c,i,t in product((80e-6,120e-6),(.425,.575,1.,2.),(1.2,3.3,10.,20.)):
        v0=5.145;peak=v0+i*t*1e-6/c
        rows.append(dict(C_uF=c*1e6,assumed_net_A=i,delay_us=t,peak_V=peak,capacitor_energy_added_uJ=.5*c*(peak*peak-v0*v0)*1e6,headroom_energy_uJ=.5*c*(5.25**2-v0*v0)*1e6,delay_budget_us=c*(5.25-v0)/i*1e6,conditional=peak<=5.25))
    return rows

def budget(d,p):
    # Preserve all OV5 negative cases. Independent housekeeping allocation adds 10mA at ISO12.
    rows=[]
    for x in d.rail(p):
        y=dict(x);y['source_W_dual_control']=x['source_W']+x['V12']*.010
        y['rail_margin_mV']=(x['rail_after_second_V']-4.75)*1000
        rows.append(y)
    return rows

def field_supply(d,p,m):
    field=d.field(p,m);supplies=[]
    # Separate current-limited 9..18V DC distribution input; no A/L return connection.
    for ch,b in enumerate(field,1):
        f=f'F{ch}_';by={x['ref']:x for x in b}
        if by['JF94'+str(ch)]['pins']!={'1':f+'ISO12','2':f+'RET'}:raise ValueError('field boundary')
        # External converter harness preserves JF94. Fuse value/coordination is not selected.
        supplies.extend([m.part('PSF'+str(ch),'CC1R5-1212SF-E',{1:'FIELD_BUS_'+str(ch),2:'FIELD_BUS_RET',3:'FIELD_BUS_RET',4:None,5:f+'RET',6:None,7:f+'ISO12'}),m.pair('FSF'+str(ch),'branch fuse OPEN','FIELD_BUS_IN','FIELD_BUS_'+str(ch)),m.pair('CIF'+str(ch),'10uF 25V candidate','FIELD_BUS_'+str(ch),'FIELD_BUS_RET'),m.pair('COF'+str(ch),'1uF 25V candidate',f+'ISO12',f+'RET')])
    return field,supplies

def field_budget():
    rows=[]
    # Low-load efficiency and input idle are allocations, not catalog guarantees.
    for v,eta,idle in product((9.,12.,18.),(.4,.6,.8),(.005,.02)):
        output=13.2*.010;w=8*(output/eta+v*idle)
        rows.append(dict(bus_V=v,efficiency_assumed=eta,extra_idle_A_per_module=idle,output_W_per_module=output,output_derated_W_85C_approx=.6,bus_W=w,bus_A=w/v,conditional_module_capacity=output<=.6))
    return rows

def adapter_module(root,pw):
    # Same physical module reused in an exclusively A-domain assignment. No shared output return.
    root=Path(root);spec=importlib.util.spec_from_file_location('p3_adapter',root/'protection.py');pr=importlib.util.module_from_spec(spec);spec.loader.exec_module(pr)
    base=json.loads((root/'inherited_interface.json').read_text());rcb=pr.overlay(base)['reverse_supply']['add']
    first=[x for x in rcb if x['ref'] in ('U951','R9611','R9621','R9631','R9641','C9511','C9521','C9531')]
    if len(first)!=8:raise ValueError('RCB branch mismatch')
    def rename(n):return None if n is None else {'GND_L':'GND_A','USB_5V':'ADAPTER_5V'}.get(n,'A_MODULE_'+n)
    out=[]
    for x in pw['parts']+first:
        y=copy.deepcopy(x);y['ref']='A_MODULE_'+x['ref'];y['pins']={k:rename(n) for k,n in x['pins'].items()};out.append(y)
    by={x['ref']:x for x in out}
    if by['A_MODULE_U951']['pins']['6']!='ADAPTER_5V':raise ValueError('adapter output')
    return out

def generate(root,out):
    root=Path(root);d,p,v,a,m,rx=load(root);pw=control(d,p,v,a,m);f,s=field_supply(d,p,m);checks=p.verify_domains(v,root,f)
    h=d.harness(root,pw,m,rx);h['adapter_supply']=dict(scope='separate identical protected module, exclusively A-domain output/return; no direct PC USB power',output_port='J9.1',return_port='J9.2',voltage_target=[4.75,5.25],RCB='separate qualified RCB required',VIO='J906.1 actual adapter VCCIO only',physical=False)
    am=adapter_module(root,pw)
    result=dict(power=pw,adapter_module=am,field=f,field_supply=s,field_boundary=checks,field_budget=field_budget(),faults=faults(),energy=energy(),rail=budget(d,p),harness=h,full_R19A='NOT_RUN',physical=False)
    out=Path(out);out.mkdir();(out/'REVIEW.json').write_text(json.dumps(result,indent=2)+'\n')
    with (out/'PIN_MAP.csv').open('w',newline='') as fp:
        w=csv.writer(fp);w.writerow(['scope','ref','value','pin','net']);w.writerows((scope,x['ref'],x['value'],k,n) for scope,ps in [('power',pw['parts']),('adapter_module',am),('field_supply',s),('field',[x for b in f for x in b])] for x in ps for k,n in x['pins'].items())
    return result
if __name__=='__main__':generate(*sys.argv[1:])
