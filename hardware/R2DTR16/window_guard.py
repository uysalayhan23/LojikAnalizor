"""R16 separate conditional window + raw inhibit candidate. No physical approval.
Run from any directory: python3 hardware/R2DTR16/window_guard.py
Node and Python required; consumes the exact R14 and R15 sources, not a fixture.
"""
import hashlib, itertools, json, subprocess, sys
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'hardware/R3TR/local_design.py': '0532f759916dd3e3727e08b9bcb8e6142222b5ae',
    'hardware/R2DTR/dual_limit.py': 'f6234147e742882be0b57e2094f25223f1b57b52',
    'hardware/R2DTR10/design_r10.py': 'a76df5b89847db1565f013bae50ac81afbef2dc3',
    'hardware/R2DTR14/service_isolation.py': '8394e4a455eeb45f60360dd76bbb90de69fa1322',
    'hardware/R2DTR15/guard.mjs': '6b230e0403cbf80f1e14db53b4b8e3d2c0dc0341',
}


def git_blob(data):
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()


def baseline():
    for path, expected in PINS.items():
        if git_blob((ROOT/path).read_bytes()) != expected:
            raise ValueError('Source mismatch: '+path)
    sys.path.insert(0, str(ROOT/'hardware/R2DTR14'))
    from service_isolation import design as r14
    blocks = r14()
    uri = (ROOT/'hardware/R2DTR15/guard.mjs').as_uri()
    script = f"import {{patchR14}} from {json.dumps(uri)}; import fs from 'node:fs'; console.log(JSON.stringify(patchR14(JSON.parse(fs.readFileSync(0,'utf8')))));"
    r15 = json.loads(subprocess.check_output(['node','--input-type=module','-e',script],input=json.dumps(blocks),text=True))
    return blocks, r15


def design(r15):
    from copy import deepcopy
    from local_design import part, pair, Q, C, H, dip
    blocks = deepcopy(r15)
    logic = blocks[-1]
    by = {p['ref']:p for p in logic}
    def add(p):
        if p['ref'] in by:
            raise ValueError('Duplicate ref '+p['ref'])
        logic.append(p); by[p['ref']] = p
    for tag,num,other,rail,gnd in [('A',101,102,'ADAPTER_5V','GND_A'),('B',102,101,'+5V_L','GND_L')]:
        n=lambda x: x+'_'+tag
        ref=lambda x: x+str(num)
        def res(r,v,a,b): add(pair(ref(r),v,a,b))
        def cap(r,v,a,b): add(pair(ref(r),v,a,b,C))
        def bjt(r,c,b,e): add(part(ref(r),'onsemi BC547B',{'1':c,'2':b,'3':e},Q,names={'1':'C','2':'B','3':'E'}))
        ui=by[ref('UI')]; ux=by['UX'+str(other)]
        if ux['pins']['7'] != n('UV_PG') or ui['pins']['6'] != n('UV_PG'):
            raise ValueError('Unexpected R15 baseline')
        # Precision reference divider; TO-92 bottom-view pin 1 left NC, 2 K, 3 A.
        add(part(ref('URF'),'LM4040AIZ-2.5/NOPB',{'1':None,'2':n('REF25'),'3':gnd},Q,names={'1':'NC','2':'K','3':'A'}))
        res('RRF','3.9k 1%',rail,n('REF25'))
        res('RRT','10k 0.1%',n('REF25'),n('REF125')); res('RRB','10k 0.1%',n('REF125'),gnd)
        res('RLT','27k 0.1%',rail,n('LOW_SENSE')); res('RLB','10k 0.1%',n('LOW_SENSE'),gnd)
        res('RHT','33k 0.1%',rail,n('HIGH_SENSE')); res('RHB','10k 0.1%',n('HIGH_SENSE'),gnd)
        # OC low when + < -: UV +sense/-ref; OV +ref/-sense.
        add(part(ref('UW'),'LM393AP',dict(zip('12345678',(n('RAW_PG'),n('REF125'),n('LOW_SENSE'),gnd,n('REF125'),n('HIGH_SENSE'),n('RAW_PG'),rail))),dip(8),dict(zip('12345678',('open_collector','input','input','power_in','input','input','open_collector','power_in')))))
        res('RWP','10k 1%',rail,n('W_BASE')); cap('CW','100nF',rail,gnd)
        # No Schmitt gate here: comparator VOL may exceed the HCT14 falling threshold.
        res('RWB','2.2k 1%',n('W_BASE'),n('RAW_PG'))
        add(part(ref('QW'),'onsemi 2N3906BU',{'1':rail,'2':n('W_BASE'),'3':n('RAW_BAD')},Q,names={'1':'E','2':'B','3':'C'}))
        res('RWD','100k 1%',n('RAW_BAD'),gnd)
        # Separate TX and RX base clamps bypass reset delay; third asserts reset.
        for prefix,target in [('RAW',n('BASE')),('RST',n('RST')),('RE',n('EN_BASE'))]:
            res('RB'+prefix,'4.7k 1%',n('RAW_BAD'),n(prefix+'_BASE'))
            res('RP'+prefix,'100k 1%',n(prefix+'_BASE'),gnd)
            bjt('Q'+prefix,target,n(prefix+'_BASE'),gnd)
        # Enable follower defaults low at intact optocoupler pin if drive opens.
        ux['pins']['7']=n('RX_ENABLE')
        res('REB','1.3k 1%',n('UV_PG'),n('EN_BASE')); res('REP','22k 1%',n('EN_BASE'),gnd)
        bjt('QEN',rail,n('EN_BASE'),n('RX_ENABLE')); res('RED','390R 1%',n('RX_ENABLE'),gnd)
    # R14 JR does not disconnect local RIDLE/RID pullups from an external driver.
    # Two upstream default-open service links explicitly isolate J9 signal pins only.
    for pin,net,ref in [('3','ADAPTER_TX','JTX101'),('4','ADAPTER_RX','JRX101')]:
        if by['J9']['pins'][pin]!=net:
            raise ValueError('Unexpected J9 signal pin')
        ext='EXT_'+net
        by['J9']['pins'][pin]=ext
        add(pair(ref,'External signal link default open',ext,net,H.format(2)))
    return blocks


def topology(blocks):
    parts=[p for b in blocks for p in b]; refs={p['ref'] for p in parts}
    if len(refs)!=len(parts): raise ValueError('Duplicate reference')
    graph=defaultdict(set)
    for p in parts:
        pins=p['pins']; r=p['ref']
        groups=[list(pins)]
        if r.startswith('UX'): groups=[['2','3'],['5','6','7','8']]
        elif r.startswith('UO'): groups=[['1','2'],['3','4']]
        for group in groups:
            nets={pins[i] for i in group}-{None}
            for a in nets: graph[a].update(nets-{a})
    def reach(root):
        seen={root}; todo=[root]
        while todo:
            new=graph[todo.pop()]-seen; seen.update(new); todo.extend(new)
        return seen
    domains=[reach('GND_A'),reach('GND_L')]+[reach(f'F{i}_RET') for i in range(1,9)]
    if set.union(*domains)!=set(graph) or sum(map(len,domains))!=len(graph):
        raise ValueError('Cross domain or unclassified network')
    pins=sum(len(p['pins']) for p in parts); nc=sum(n is None for p in parts for n in p['pins'].values())
    return dict(refs=len(parts),pins=pins,wired=pins-nc,nc=nc,nets=len(graph),domains=len(domains),bom_groups=len(Counter(p['value'] for p in parts)))


def screen():
    # Reference full-temperature +/-19mV plus 1mV operating-current budget.
    # LM393A offset +/-4mV; +/-0.4uA per pin, independent conservative signs.
    # 0.1% resistor endpoint tolerance; drift/aging beyond this budget not included.
    lo=[]; hi=[]; current=[]; cm=[]
    for z,rt,rb,lt,lb,ht,hb,il,ih,ir1,ir2,ol,oh in itertools.product((2.48,2.52),*((v*.999,v*1.001) for v in (10000,10000,27000,10000,33000,10000)),*((-0.4e-6,0.4e-6),)*4,(-.004,.004),(-.004,.004)):
        ref=(z/rt-ir1-ir2)/(1/rt+1/rb)
        low=(ref+ol)*(1+lt/lb)+il*lt
        high=(ref+oh)*(1+ht/hb)+ih*ht
        lo.append(low); hi.append(high)
        cm.append(min(low-2-(ref+abs(ol)),high-2-(ref+abs(oh))))
        for v,r in ((4.5,3939),(5.5,3861)):
            current.append((v-z)/r-(z-ref)/rt)
    low=(min(lo),max(lo)); high=(min(hi),max(hi))
    # Fixed ICL7665A upper threshold feasibility even with perfect resistors, no bias.
    icl_ratio_min=5.25/1.25; icl_ratio_max=5.5/1.35
    # NPN emitter follower: sufficient base current at VE=2V for assumed forced beta 10.
    follower=[]
    for r,rb,rpd,vbe,leak,ien in itertools.product((386.1,393.9),(1287,1313),(21780,22220),(.55,.9),(0,10e-6),(0,1.6e-3)):
        vb=2+vbe; ib=(3.84-vb)/rb-vb/rpd
        ie=2/r # no credit for negative enable input current when driving high
        follower.append((r*(ien+leak),ie/ib,(5.5-.55)/rb,10e-6*rpd))
    raw=[]
    for v,rwb,rwp,rbd,rpd,ve,vce,vol in itertools.product((4.5,5.5),(2178,2222),(9900,10100),(4653,4747),(99000,101000),(.55,.9),(.05,.3),(0,.7)):
        sink=(v-ve-vol)/rwb; ip=sink-ve/rwp
        drive=v-vce; ib=(drive-ve)/rbd-ve/rpd
        load=3*(drive-ve)/rbd+drive/rpd
        raw.append((sink,load/ip,ib,max((v-.05)/2178,(v-.05)*(1/3750+1/4653),(v-.05)/1287)/ib))
    return dict(raw_cases=len(raw),raw_sink_upper_mA=1000*max(x[0] for x in raw),raw_pnp_forced_beta_upper=max(x[1] for x in raw),raw_npn_base_min_mA=1000*min(x[2] for x in raw),raw_npn_forced_beta_upper=max(x[3] for x in raw),corners=len(lo),low_V=low,high_V=high,conditional_static_pass=4.5<=low[0]<=low[1]<=4.75 and 5.25<=high[0]<=high[1]<=5.5,ref_current_mA=[1000*min(current),1000*max(current)],common_mode_margin_at_trip_V=min(cm),icl_ideal_ratio_interval=[icl_ratio_min,icl_ratio_max],icl_fixed_upper_possible=icl_ratio_min<=icl_ratio_max,enable_cases=len(follower),enable_open_drive_max_V=max(x[0] for x in follower),enable_forced_beta_upper=max(x[1] for x in follower),enable_gate_current_upper_mA=1000*max(x[2] for x in follower),enable_base_open_leak_max_V=max(x[3] for x in follower),physical_acceptance=False)


def service_paths():
    # Worst-case constant current for the off-rail bleeder and actual passive pullup paths.
    # R14 RID remains tied to TX; RIDLE remains tied to RX even with JR open.
    rows=[]
    for v,b,rt,rr,tx,rx,leak in itertools.product((4.75,5.25),(2178,2222),(46530,47470),(9900,10100),(False,True),(False,True),(0,10e-6)):
        g=(1/rt if tx else 0)+(1/rr if rx else 0)
        eq=(v*g+leak)/(1/b+g)
        rows.append(dict(tx_closed=tx,rx_closed=rx,eq=eq))
    def maximum(tx,rx): return max(x['eq'] for x in rows if x['tx_closed']==tx and x['rx_closed']==rx)
    return dict(cases=len(rows),both_open_max_V=maximum(False,False),tx_only_max_V=maximum(True,False),rx_only_max_V=maximum(False,True),both_closed_max_V=maximum(True,True),allowed_total_leak_uA=0.3/2222*1e6,scope='only passive pullup paths and assumed aggregate leakage; direct semiconductor clamps and external supply/ground ties excluded; links not automatic')


def event_trace(events, hold_us=250000):
    """Conditional event model, detector capture and switching stipulated, not measured.
    Events: time_us, rail_V, raw_seen, reset_seen. Explicit unknown on unrated rail.
    A short raw pulse may cut traffic yet fail to start a fresh DS1233 delay.
    """
    if not isinstance(hold_us,int) or hold_us<=0: raise ValueError('invalid delay')
    until=None; last=-1; reset_was_low=True; rows=[]
    for e in events:
        t,v,raw,reset=e
        if not isinstance(t,int) or t<=last or not isinstance(raw,bool) or not isinstance(reset,bool):
            raise ValueError('invalid event')
        rated=4.5<=v<=5.5
        if reset: until=None
        elif reset_was_low: until=t+hold_us
        delayed=until is not None and t>=until
        blocked=None if not rated else raw or not delayed
        rows.append(dict(t=t,rail_V=v,raw=raw,reset=reset,delay_good=delayed,tx_blocked=blocked,rx_blocked=blocked,
                         out_of_target_window=not 4.625<=v<=5.375,
                         target_violation=blocked is False and not 4.625<=v<=5.375))
        reset_was_low=reset; last=t
    return rows


def dynamic_cases():
    start=[(0,5,False,False),(250000,5,False,False)]
    cases={
        'ov_captured':start+[(300000,5.45,True,True),(300100,5,False,False),(550099,5,False,False),(550100,5,False,False)],
        'raw_only_reset_missed':start+[(300000,5.45,True,False),(300100,5,False,False)],
        'both_missed':start+[(300000,5.45,False,False),(300100,5,False,False)],
        'collapse':start+[(300000,0,True,True),(300100,5,False,False)],
        'uv_captured':start+[(300000,4.55,True,True),(300100,5,False,False),(550100,5,False,False)],
    }
    return {k:event_trace(v) for k,v in cases.items()}


def report():
    b,r15=baseline(); r16=design(r15)
    return dict(source_pins=PINS,r14=topology(b),r15=topology(r15),r16=topology(r16),field_blocks_equal=b[:8]==r15[:8]==r16[:8],screen=screen(),service=service_paths(),dynamic=dynamic_cases())

if __name__=='__main__':
    print(json.dumps(report(),indent=2,sort_keys=True))
