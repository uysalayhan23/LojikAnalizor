"""H1-P5 separate REVIEW candidates. No release or physical acceptance."""
import copy, json, csv, sys, hashlib
from pathlib import Path
from itertools import product
HERE=Path(__file__).resolve().parent
RANGES={3.3:(2.97,3.63,66.5),5:(4.5,5.5,150),12:(10.8,13.2,360),24:(19.2,28.8,750)}
def part(ref,val,pins):return dict(ref=ref,value=val,pins={str(k):v for k,v in pins.items()})
def pair(ref,val,a,b):return part(ref,val,{1:a,2:b})
def blob(p):
    b=Path(p).read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def field(ranges):
    if len(ranges)!=8 or any(v not in RANGES for v in ranges):raise ValueError('eight fixed assembly ranges required')
    blocks=[]
    for ch,v in enumerate(ranges,1):
        f=f'F{ch}_';n=lambda x:f+x;r=RANGES[v][2]
        b=[pair(f'JIN{ch}','5.08mm terminal; range label mandatory',n('IN'),n('RET'))]
        path=['IN']+[f'R{i}' for i in range(1,8)]+['LED_A']
        b.extend(pair(f'RF{i+1}{ch}',f'{r:g}R 1% 0.5W candidate',n(path[i]),n(path[i+1])) for i in range(8))
        b.extend([pair(f'DL{ch}','1N4148-TAP K1 A2',n('LED_A'),n('RET')),pair(f'DLX{ch}','1N4148-TAP K1 A2',n('LED_A'),n('RET')),pair(f'ROFF{ch}','100k 1%',n('LED_A'),n('RET')),part(f'UO{ch}','TLP2361(TPL,E)',{1:n('LED_A'),3:n('RET'),4:'GND_L',5:f'SIG{ch}',6:'+5V_L'}),pair(f'CUO{ch}','100nF ceramic','+5V_L','GND_L')]);blocks.append(b)
    return blocks

def field_screen():
    rows=[]
    for v,(lo,hi,r) in RANGES.items():
        for vin,scale,short in product((lo,hi),(.984,1.016),(False,True)):
            rt=r*scale*(7 if short else 8)
            lower=max(0,(vin-1.85)/rt-1.85/98400)
            upper=max(0,(vin-1.0)/rt);zero=vin/rt
            rows.append(dict(range_V=v,vin=vin,scale=scale,one_R_short=short,IF_low_mA=lower*1000,IF_high_assumed_mA=upper*1000,zero_VF_upper_mA=zero*1000,conditional_2_6=lower>=.002 and upper<=.006,zero_VF_6mA=zero<=.006,reverse_zero_drop_mA=zero*1000,resistor_upper_W=zero**2*r*1.016))
    return dict(rows=rows,wrong_range_24_on_3_3_zero_VF_mA=28.8/(7*66.5*.984)*1000,off_current_uA=.8/101600*1e6,limitations='VF 1.0..1.85V assumed, not full-temperature limits; 25C 2mA datasheet 1.35..1.65V. Reverse clamp VF at 10mA/25C not full temp guarantee; one diode open leaves other, either short loses signal. Leakage, surge, wrong range and physical acceptance OPEN',physical=False)

def rx_extract():
    b=[]
    for n,t,v,g,rx in [(101,'A','ADAPTER_5V','GND_A','ADAPTER_RX'),(102,'B','+5V_L','GND_L','MCU_RX')]:
        b.extend([part(f'UB{n}','SN74LV125AN',{4:f'OE_N_{t}',5:f'RX_LINK_{t}',6:f'RX_BUF_{t}',7:g,14:v}),pair(f'RISO{n}','220R 1%',f'RX_BUF_{t}',rx)])
    return b

def rx_delta(parts):
    by={p['ref']:p for p in parts}
    if len(by)!=len(parts):raise ValueError('duplicate reference')
    for p in rx_extract():
        old=by[p['ref']]
        if old['value']!=p['value'] or any(old['pins'].get(k)!=v for k,v in p['pins'].items()):raise ValueError('RX interface mismatch '+p['ref'])
    edits=[];add=[]
    for n,t,v,g in [(101,'A','ADAPTER_5V','GND_A'),(102,'B','+5V_L','GND_L')]:
        buf=f'RX_BUF_{t}';out=f'RX_INHIBIT5_{t}';ok=f'RX_OK5_{t}';s=f'RX_SENSE5_{t}';ct=f'RX_CT5_{t}'
        edits.append(dict(ref=f'RISO{n}',pin='1',old_net=buf,new_net=out))
        add.extend([part(f'U98{n}','TPS389001DSER',{1:s,2:g,3:v,4:v,5:ct,6:ok}),part(f'U99{n}','SN74LVC1G97DBVR',{1:v,2:g,3:buf,4:out,5:v,6:ok}),pair(f'RR981{n}','30.1k 0.1%',v,s),pair(f'RR982{n}','10k 0.1%',s,g),pair(f'RR983{n}','12k 1%',v,ok),pair(f'RR984{n}','100k 1%',ok,g),pair(f'RR985{n}','10k 1%',v,buf),pair(f'CR981{n}','330nF effective +/-10%',ct,g),pair(f'CR982{n}','100nF',v,g),pair(f'CR983{n}','100nF',v,g)])
    if {p['ref'] for p in add}&set(by):raise ValueError('candidate collision')
    return dict(edits=edits,add=add,truth=[dict(ready=c,data=a,Y=a if c else 1) for c,a in product((0,1),repeat=2)],faults={'RX supervisor open':'BLOCKED','gate stuck low':'BLOCKED','remote rail off':'UNKNOWN','local rail zero':'Ioff condition only','partial rail':'UNKNOWN','OV':'existing guard only'},physical=False)

def supply():
    # Independent 4.5..9V DC input, not PC USB. Converter 9V output typical accuracy.
    g='GND_L';raw='ISO9';out='USB_5V_RAW';pins={i:None for i in range(1,22)}
    pins.update({1:out,3:out,6:g,7:g,10:g,13:raw,14:'LDO_NR',15:raw,16:raw,20:out,21:g})
    parts=[pair('J905','4.5..9V current-limited external source OPEN','VIN5','VIN_RET'),pair('F905','fuse coordination OPEN','VIN5','VIN_FUSED5'),part('PS905','RECOM RS3-0509S/H2',{1:'VIN_RET',2:'VIN_FUSED5',3:None,5:None,6:raw,7:g,8:None}),pair('RP905','240R 1% 1W preload candidate',raw,g),part('UL905','TPS7A4700RGWR',pins),pair('CI905','10uF effective minimum',raw,g),pair('CO905','47uF ceramic; effective >=20uF',out,g),pair('CN905','1uF ceramic','LDO_NR',g)]
    rows=[]
    for vin,i,r in product((8.5,9.5),(.05,.1,.2),(.05,.1,.2)):
        # 8.5..9.5V converter envelope and 20mV residual allowance are assumptions.
        lower=5*.975-.020-.030-i*(r+.04485);upper=5*1.025+.020
        power=(vin-5*.975)*i+vin*.010
        rows.append(dict(V9=vin,I_A=i,path_ohm=r,rail_min_V=lower,rail_max_V=upper,LDO_loss_W=power,converter_load_A=i+.010+vin/(240*.99),theta_required_K_W=(125-70)/power))
    return dict(parts=parts,rows=rows,assumptions='9V 8.5..9.5V assumed; 10mA ground budget assumed; 20mV dynamic allocation; RCB P3 conditional model; thermal and fuse OPEN',physical=False)

def verify_full(blocks):
    # Explicit full design entry, no fake reconstruction from counts.
    if len(blocks)!=9 or [len(b) for b in blocks[:8]]!=[15]*8:raise ValueError('full R19A required')
    flat=[p for b in blocks for p in b]
    if len(flat)!=224 or sum(len(p['pins']) for p in flat)!=605 or len({p['ref'] for p in flat})!=224:raise ValueError('R19A shape')
    # Require original source-derived field pin/value equality, not just counts.
    sys.path.insert(0,str(HERE.parent/'H1-P4'));import refinement
    old=refinement.inherited_fields()
    for b,e in zip(blocks[:8],old):
        if {p['ref']:(p['value'],p['pins']) for p in b}!={p['ref']:(p['value'],p['pins']) for p in e}:raise ValueError('field mismatch')
    return rx_delta(blocks[-1])

def generate(dest,full=None):
    dest=Path(dest);dest.mkdir();d=rx_delta(rx_extract()) if full is None else verify_full(json.loads(Path(full).read_text()))
    data={'field_variants':{str(v):field([v]*8) for v in RANGES},'field_screen':field_screen(),'rx_delta':d,'power':supply(),'full_R19A':'NOT_RUN' if full is None else 'interface checks only','physical':False}
    (dest/'CANDIDATES.json').write_text(json.dumps(data,indent=2)+'\n')
    with (dest/'PIN_MAP.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['scope','ref','value','pin','net'])
        for scope,parts in [(str(v),[p for b in field([v]*8) for p in b]) for v in RANGES]+[('RX',d['add']),('POWER',data['power']['parts'])]:
            for p in parts:
                for k,n in p['pins'].items():w.writerow([scope,p['ref'],p['value'],k,n])
    return data
if __name__=='__main__':generate(*sys.argv[1:])
