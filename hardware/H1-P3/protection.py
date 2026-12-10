"""H1-P3 separate review overlays; no physical acceptance or release.
Input: full R19A blocks or pinned 31-reference source extract.
Generate: python protection.py inherited_interface.json P2_CALCULATIONS.json NEW_DIR
"""
import copy,csv,json,math,sys
from itertools import product
from pathlib import Path

def part(ref,value,pins):
    return dict(ref=ref,value=value,pins={str(k):v for k,v in pins.items()})

def pair(ref,value,a,b):return part(ref,value,{1:a,2:b})

def overlay(blocks):
    # Three independent deltas, not an accepted integrated product.
    by={p['ref']:p for b in blocks for p in b}
    if len(by)!=sum(map(len,blocks)):raise ValueError('duplicate reference')
    def check(ref,value,pins):
        p=by[ref]
        if p['value']!=value or any(p['pins'].get(str(k))!=v for k,v in pins.items()):raise ValueError('wrong baseline '+ref)
    deltas={k:{'edits':[],'add':[]} for k in ('tx_inhibit','reverse_supply','field_12_24_only')}
    def edit(group,ref,pin,new,value=None):
        p=by[ref]; row=dict(ref=ref,pin=str(pin),old_net=p['pins'][str(pin)],new_net=new)
        if value:row.update(old_value=p['value'],new_value=value,footprint_candidate='Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal')
        deltas[group]['edits'].append(row)
    def add(group,*parts):deltas[group]['add'].extend(parts)
    for n,t,r,g in [(101,'A','ADAPTER_5V','GND_A'),(102,'B','+5V_L','GND_L')]:
        x='TX_LOCAL_'+t;y='TX_INHIBIT_'+t;ok='UV_OK2_'+t
        check('UI'+str(n),'74HCT14N',{1:x,7:g,14:r});check('UB'+str(n),'SN74LV125AN',{3:x,7:g,14:r})
        k='tx_inhibit';edit(k,'UI'+str(n),1,y)
        # LVC1G97 B=1: C=0 -> 1; C=1 -> A. Output local only.
        add(k,part('U93'+str(n),'TPS3808G50DBVR',{1:ok,2:g,3:r,4:'CT2_'+t,5:r,6:r}),part('U94'+str(n),'SN74LVC1G97DBVR',{1:r,2:g,3:x,4:y,5:r,6:ok}),pair('R93'+str(n),'10k 1%',r,ok),pair('R94'+str(n),'100k 1%',ok,g),pair('R95'+str(n),'100k 1%',r,'CT2_'+t),pair('C93'+str(n),'100nF',r,g),pair('C94'+str(n),'100nF',r,g))
    check('SW9','External centre-off BBM harness',{1:'USB_5V',2:'+5V_L',3:'EXT_5V'})
    for n,j,out,v in [(1,'J11','USB_5V','USB regulated isolated 5V'),(2,'J10','EXT_5V','External regulated 5V')]:
        g='GND_L';raw=out+'_RAW';en='RCB_EN'+str(n);ov='RCB_OV'+str(n);dv='RCB_DV'+str(n)
        check(j,v,{1:out,2:g});k='reverse_supply';edit(k,j,1,raw)
        add(k,part('U95'+str(n),'LM73100RPWR',{1:en,2:ov,3:None,4:None,5:raw,6:out,7:dv,8:g,9:g,10:None}),pair('R961'+str(n),'360k 1%',raw,en),pair('R962'+str(n),'130k 1%',en,g),pair('R963'+str(n),'390k 1%',raw,ov),pair('R964'+str(n),'110k 1%',ov,g),pair('C951'+str(n),'3.3nF 16V',dv,g),pair('C952'+str(n),'1uF 16V ceramic',raw,g),pair('C953'+str(n),'1uF 16V ceramic',out,g))
    for ch in range(1,9):
        f='F'+str(ch)+'_';ref='DR'+str(ch);k='field_12_24_only';mid=f+'DR_MID'
        check(ref,'1N5819',{1:f+'RECT',2:f+'IN'});check('RSH'+str(ch),'100R 1% 0.25W',{1:f+'RECT',2:f+'HE'});check('RSL'+str(ch),'100R 1% 0.25W',{1:f+'LE',2:f+'RET'})
        edit(k,ref,2,mid,'BAV21-TAP');add(k,pair('DRX'+str(ch),'BAV21-TAP',mid,f+'IN'),pair('RREV'+str(ch),'10k 1% 0.5W candidate',f+'RECT',f+'RET'))
    refs=[p['ref'] for d in deltas.values() for p in d['add']]
    if len(refs)!=len(set(refs)) or set(refs)&set(by):raise ValueError('candidate reference collision')
    nets={n for p in by.values() for n in p['pins'].values() if n is not None}
    newnets={e['new_net'] for d in deltas.values() for e in d['edits']}
    if nets&newnets:raise ValueError('candidate net collision')
    return deltas

def apply(blocks, group, delta):
    """Apply one review delta without mutating the inherited blocks."""
    out=copy.deepcopy(blocks);by={p['ref']:p for b in out for p in b}
    for e in delta['edits']:
        p=by[e['ref']];pin=e['pin']
        if p['pins'][pin]!=e['old_net']:raise ValueError('stale delta')
        p['pins'][pin]=e['new_net']
        if 'new_value' in e:
            if p['value']!=e['old_value']:raise ValueError('stale value')
            p.update(value=e['new_value'],foot=e['footprint_candidate'])
    for p in delta['add']:
        if p['ref'] in by:raise ValueError('duplicate candidate ref')
        target=out[int(p['ref'][-1])-1] if group=='field_12_24_only' else out[-1]
        target.append(copy.deepcopy(p));by[p['ref']]=p
    return out

def tx_logic(c,a):return bool(a) if c else True

def inhibit():
    # TPS3808G50 full-temperature threshold +/-2%; rising hysteresis <=2.5%.
    lo=4.65*.98;hi=4.65*1.02
    return dict(ready_high_min_V=4.75*99000/(10100+99000)-5.3e-6/(1/10100+1/99000),reset_sink_upper_mA=5.25/9900*1000,fall_V=[lo,hi],max_rearm_V=hi*1.025,reset_delay_ms=[180,420],at_4_75_rearm_guaranteed=False,truth=[dict(ready=c,tx=a,out=tx_logic(c,a)) for c,a in product((False,True),repeat=2)],faults={'supervisor_open':'BLOCKED: may enable','gate_stuck_low':'BLOCKED','short_dip':'UNKNOWN: typical sense response 20us','OV':'existing guard only','partial_rail':'UNKNOWN','RX':'existing guard only'},physical=False)

def rcb(p2):
    # Fully enhanced RON max 44.85mohm, regulation drop max 28.4mV only at 10mA.
    # Add a 30mV engineering allowance, NOT a guaranteed envelope at target currents.
    rows=[dict(temp_C=x['temp_C'],load_A=x['load_A'],path_ohm=x['path_ohm'],old_min_V=x['lower_V'],new_min_V=x['lower_V']-.030-x['load_A']*.04485) for x in p2['rail']['rows']]
    def threshold(rt,rb,vs):
        a=[v*(1+t/b)+i*t for t,b,v,i in product((rt*.99,rt*1.01),(rb*.99,rb*1.01),vs,(-.1e-6,.1e-6))];return [min(a),max(a)]
    return dict(rows=rows,min_V=min(x['new_min_V'] for x in rows),below_4_75=sum(x['new_min_V']<4.75 for x in rows),uv_rise_V=threshold(360e3,130e3,(1.183,1.223)),ov_rise_V=threshold(390e3,110e3,(1.183,1.223)),reverse_threshold_mV=[22.7,36.5],reverse_fast_off_typ_us=1,fast_trip_typ_A=21.9,physical=False)

def field():
    # Conditional headroom only. No minimum LED current inferred from voltage margin.
    head=[]
    for v in (2.97,3.3,4.5,5.5,10.8,13.2,19.2,28.8):
        for fault,count in [('normal',2),('one_short',1)]:
            rows=[v-sum(ds)-vf-s1-s2-2*vc for ds in product((.55,1.1),repeat=count) for vf,s1,s2,vc in product((1.,1.4),(.5,.8),(.5,.8),(.1,.25))]
            head.append(dict(V=v,fault=fault,min_V=min(rows),negative=sum(x<0 for x in rows),corners=len(rows)))
    # Assume surviving diode <=15uA at <=100C; actual leakage not guaranteed at our bias.
    rmin=10000*(1-.0175);rmax=10000*(1+.0175)
    return dict(headroom=head,reverse_RECT_abs_V_at_15uA=15e-6*rmax,bleed_max_W=28.8**2/rmin,bleed_max_mA=1000*28.8/rmin,reverse_faults={'DR_short':'conditional leakage path','DRX_short':'conditional leakage path','both_short':'BLOCKED','RREV_open':'UNKNOWN','RREV_short':'BLOCKED: source short path'},physical=False)

def ctr_soa():
    ctr=[]
    for r,v,led,leak,cap in product((4700,6800),(4.75,5.25),(2,3,4.926,5,8),(1e-6,100e-6),(50e-12,500e-12)):
        low=(v-.8)/(r*.984)+leak;high=v-leak*r*1.016;target=.7*v
        rise=None if high<=target else -r*1.016*cap*math.log((high-target)/(high-.8))*1e6
        ctr.append(dict(R=r,V=v,IF_mA=led,leak_uA=leak*1e6,C_pF=cap*1e12,required_effective_CTR_pct=100*low/(led/1000),high_V=high,rc_rise_us=rise))
    soa=[]
    for t,v,short in product((25,70,85,100),(10.8,19.2,28.8),(False,True)):
        tol=.01+abs(t-25)*.0001;bias=v/(2400*(1-tol)*(1 if short else 2));i=.8/(100*(1-tol))+2*bias/40;p=v*i;limit=.625-.005*(t-25)
        soa.append(dict(T_C=t,VCE_upper_V=v,IC_conditional_mA=i*1000,P_upper_W=p,P80_W=.8*limit,thermal_screen=p<=.8*limit,DC_SOA='UNKNOWN'))
    return dict(ctr=ctr,soa=soa,physical=False)

def generate(base,p2,out):
    dest=Path(out);dest.mkdir();blocks=json.loads(Path(base).read_text());d=overlay(blocks);report=dict(inhibit=inhibit(),rcb=rcb(json.loads(Path(p2).read_text())),field=field(),ctr_soa=ctr_soa(),physical=False)
    for name,obj in [('DELTA.json',d),('CALCULATIONS.json',report),('CANDIDATES.json',{'scope':'separate review only, input may be partial','variants':{k:apply(blocks,k,v) for k,v in d.items()}})]: (dest/name).write_text(json.dumps(obj,indent=2)+'\n')
    with (dest/'NEW_PIN_MAP.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['candidate','ref','value','pin','net']);w.writerows((k,p['ref'],p['value'],pin,net) for k,v in d.items() for p in v['add'] for pin,net in p['pins'].items())
    return d,report

if __name__=='__main__':generate(*sys.argv[1:])
