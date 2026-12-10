"""H1-P4 separate non-production candidates. No physical acceptance.
Generate from source-derived field template and H1-P3 directory:
python refinement.py ../H1-P3 NEW_DIRECTORY
Full R19A input remains unqualified; no active design change.
"""
import copy,csv,hashlib,json,sys
from itertools import product
from pathlib import Path

HERE=Path(__file__).resolve().parent
PIN='8825594a3005c12f2104e0c45f7f4940af86c667'
EXTRACT='cf7f32e12ce2757e92639f95c5c1dc72388ff451'
TEMPLATE='b8cf2e0e06d98dcb618a625769524f36f41a3e6b'

def blob(path):
    b=Path(path).read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()

def part(ref,value,pins):return dict(ref=ref,value=value,pins={str(k):v for k,v in pins.items()})
def pair(ref,value,a,b):return part(ref,value,{1:a,2:b})

def inherited_fields():
    path=HERE/'field_template.json'
    if blob(path)!=TEMPLATE:raise ValueError('field template identity')
    rows=json.loads(path.read_text())['rows'];out=[]
    for ch in range(1,9):
        def n(x):return x if x in ('+5V_L','GND_L') else 'SIG'+str(ch) if x=='SIG' else f'F{ch}_{x}'
        out.append([part(ref+str(ch),val,{i:n(x) for i,x in enumerate(pins,1)}) for ref,val,pins in rows])
    return out

def field_variant(nominal):
    # Fixed range variant, no user-selectable switching; never one universal input.
    if nominal not in (12,24):raise ValueError('unqualified input range')
    out=[];r={12:820,24:1800}[nominal]
    for ch in range(1,9):
        f=f'F{ch}_';ref=lambda s:s+str(ch);n=lambda s:f+s
        a=[pair(ref('JIN'),'5.08mm terminal',n('IN'),n('RET')),
           pair(ref('DR'),'BAV21-TAP',n('DR_MID'),n('IN')),
           pair(ref('DRX'),'BAV21-TAP',n('RECT'),n('DR_MID')),
           pair(ref('RREV'),'10k 1% 0.5W candidate',n('RECT'),n('RET'))]
        path=['RECT','RL1','RL2','RL3','LED_A']
        a += [pair(ref('RL'+str(i+1)),f'{r}R 1% 0.5W candidate',n(path[i]),n(path[i+1])) for i in range(4)]
        a += [pair(ref('DL'),'1N4148',n('LED_A'),n('RET')),
              part(ref('UO'),'TLP2361(TPL,E)',{1:n('LED_A'),3:n('RET'),4:'GND_L',5:'SIG'+str(ch),6:'+5V_L'}),
              pair(ref('CUO'),'100nF ceramic', '+5V_L','GND_L')]
        out.append(a)
    return out

def field_screen():
    # Upper diode drop and LED drop are engineering assumptions over temperature;
    # use zero drop for conservative current upper bound. Not datasheet envelope.
    rows=[]
    for nominal,vends,r in [(12,(10.8,13.2),820),(24,(19.2,28.8),1800)]:
        for v,scale,fault in product(vends,(.984,1.016),('normal','DR_short','DRX_short','R1_short','R2_short','R3_short','R4_short')):
            count=3 if fault.startswith('R') and fault.endswith('_short') else 4
            nd=1 if fault in ('DR_short','DRX_short') else 2
            resistance=count*r*scale
            lower=max(0,v-nd*1.1-1.85)/resistance;upper=v/resistance
            rows.append(dict(nominal=nominal,V=v,scale=scale,fault=fault,IF_min_mA=1000*lower,IF_max_mA=1000*upper,resistor_each_W=upper*upper*r*1.016,conditional_2_6_mA=lower>=.002 and upper<=.006))
    return dict(rows=rows,reverse_RECT_V_15uA=.152625,reverse_assumption='15uA only P3 sensitivity; actual leakage/avalanche and VF_OFF open',faults={'both_DR_short':'BLOCKED','RREV_short':'BLOCKED source fault','RREV_open':'UNKNOWN reverse','series_R_open':'signal lost, not safe state','DL_short':'signal lost','opto_output_stuck':'UNKNOWN','wrong_12V_variant_on_24V':'BLOCKED'},source_current_upper_mA=max(x['IF_max_mA']+1000*x['V']/9825 for x in rows),physical=False)

def supervisor_screen():
    # Divider total +/-0.35% allowance; ISENSE +/-100nA sensitivity at non-test bias.
    rows=[]
    for v,t,b,i,h in product((1.15*.99,1.15*1.01),(30100*.9965,30100*1.0035),(10000*.9965,10000*1.0035),(-100e-9,100e-9),(.00325,.00825)):
        rows.append(dict(fall=v*(1+t/b)+i*t,rise=v*(1+h)*(1+t/b)+i*t))
    return dict(rows=rows,fall_V=[min(x['fall'] for x in rows),max(x['fall'] for x in rows)],rise_V=[min(x['rise'] for x in rows),max(x['rise'] for x in rows)],ct_charge_only_ms=[.33*.9*1.17/1.35*1000,.33*1.1*1.29/.90*1000],timing='CT effective +/-10% assumed; propagation, ramp, short dip, RX and single fault open',physical=False)

def refine_tx(delta):
    d=copy.deepcopy(delta);by={p['ref']:p for p in d['add']}
    for k,t,r,g in [(101,'A','ADAPTER_5V','GND_A'),(102,'B','+5V_L','GND_L')]:
        ref=lambda s:s+str(k);sense='UV_SENSE4_'+t;ct='CT2_'+t;ok='UV_OK2_'+t
        u=by[ref('U93')]
        if u['value']!='TPS3808G50DBVR' or u['pins']!={'1':ok,'2':g,'3':r,'4':ct,'5':r,'6':r}:raise ValueError('wrong P3 supervisor')
        u.update(value='TPS389001DSER',pins=part('', '',{1:sense,2:g,3:r,4:r,5:ct,6:ok})['pins'])
        by[ref('R93')]['value']='12k 1%'
        d['add'].remove(by[ref('R95')])
        d['add'] += [pair(ref('R971'),'30.1k 0.1% candidate',r,sense),pair(ref('R972'),'10k 0.1% candidate',sense,g),pair(ref('C971'),'330nF effective +/-10% candidate',ct,g)]
    if len({p['ref'] for p in d['add']})!=len(d['add']):raise ValueError('duplicate ref')
    return d

def supply_contract():
    # A new required source envelope, NOT an achieved PS901 specification.
    rows=[dict(source_V=v,I_A=i,path_ohm=r,rail_lower_V=v-.030-i*(r+.04485),rail_upper_V=v) for v,i,r in product((4.85,5.20),(.05,.1,.2),(.05,.1,.2))]
    return dict(rows=rows,min_V=min(x['rail_lower_V'] for x in rows),max_V=max(x['rail_upper_V'] for x in rows),required_source='4.85..5.20V under all loads, temperatures and ripple before allocated path; 200mA maximum budget must be measured',actual_PS901='OPEN; prior minimum 4.80V before path',physical=False)

def generate(p3,dest):
    p3=Path(p3).resolve();dest=Path(dest)
    if blob(p3/'protection.py')!=PIN or blob(p3/'inherited_interface.json')!=EXTRACT:raise ValueError('P3 identity')
    sys.path.insert(0,str(p3));import protection
    base=json.loads((p3/'inherited_interface.json').read_text());delta=protection.overlay(base)
    old=inherited_fields();by={p['ref']:p for b in old for p in b}
    for b in base[:8]:
        for p in b:
            if by[p['ref']]!=p:raise ValueError('field extraction mismatch')
    tx=refine_tx(delta['tx_inhibit']);variants={str(n):field_variant(n) for n in (12,24)}
    dest.mkdir();report=dict(supervisor=supervisor_screen(),field=field_screen(),supply=supply_contract(),physical=False)
    for name,obj in [('CALCULATIONS.json',report),('TX_DELTA.json',tx),('FIELD_VARIANTS.json',variants),('OLD_FIELD_EXTRACT.json',old)]:
        (dest/name).write_text(json.dumps(obj,indent=2)+'\n')
    with (dest/'FIELD_PIN_MAP.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['variant_V','ref','value','pin','net']);w.writerows((k,p['ref'],p['value'],pin,net) for k,blocks in variants.items() for b in blocks for p in b for pin,net in p['pins'].items())
    return report

if __name__=='__main__':generate(*sys.argv[1:])
