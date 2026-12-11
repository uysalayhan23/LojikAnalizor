"""212: timing capacitor voltage-rating correction; catalog review, not electrical acceptance."""
import copy, hashlib, json, sys, zipfile
from pathlib import Path
from collections import Counter, defaultdict
BASE='81379d2247ad250e5581bb10f6f2d8721533025c51fd87c407cd7cb7aae72848'
MPN='C0603C332J5GACTU'
def sha(b):return hashlib.sha256(b).hexdigest()
def patch(raw):
    if sha(raw)!=BASE:raise ValueError('210 identity')
    a=json.loads(raw);old=copy.deepcopy(a['parts']);by={p['ref']:p for p in a['parts']}
    if len(by)!=643 or a['physical'] or a['production']!='BLOCKED':raise ValueError('baseline')
    edits=[]
    targets=[('C9511','U951','RCB_DV1','GND_L'),('C9512','U952','RCB_DV2','GND_L'),('A_MODULE/A_MODULE_C9511','A_MODULE/A_MODULE_U951','A_MODULE_RCB_DV1','GND_A')]
    for r,u,n,g in targets:
        p=by[r];s=by[u]
        if s['value']!='LM73100RPWR' or s['pins']['7']!=n or s['pins']['8']!=g or p['value']!='3.3nF 16V' or p['pins']!={'1':n,'2':g}:raise ValueError('boundary '+r)
        before=copy.deepcopy(p);p.update(value='3.3nF 50V C0G +/-5% candidate',mpn_candidate=MPN,footprint_status='OPEN');edits.append(dict(ref=r,before=before,after=copy.deepcopy(p)))
    prev={p['ref']:p for p in old};changed={r for r in prev if prev[r]!=by[r]}
    if changed!={r for r,_,_,_ in targets} or len(by)!=len(prev) or any(prev[r]['pins']!=p['pins'] for r,p in by.items()):raise ValueError('unexpected change')
    nets=Counter(n for p in by.values() for n in p['pins'].values() if n is not None)
    if len(nets)!=333 or min(nets.values())<2:raise ValueError('net boundary')
    # Structural isolation groups: matches earlier reviews; not dielectric qualification.
    adj=defaultdict(set)
    for p in by.values():
        v=p['value'];pins=p['pins']
        if v=='6N137':groups=[('2','3'),('5','6','7','8')]
        elif v.startswith('TLP2361'):groups=[('1','3'),('4','5','6')]
        elif v.startswith('TDK CC10-') or v.startswith('CC1R5-'):groups=[('1','2','3'),('5','6','7')]
        else:groups=[tuple(pins)]
        for group in groups:
            ns={pins[k] for k in group if k in pins}-{None}
            for n in ns:adj[n].update(ns-{n})
    roots=['GND_L','GND_A']+[f'F{i}_RET' for i in range(1,9)]+['VIN_RET','A_MODULE_VIN_RET','FIELD_BUS_RET'];seen=set();domains=[]
    for r in roots:
        reach={r};todo=[r]
        while todo:
            extra=adj[todo.pop()]-reach;reach.update(extra);todo.extend(extra)
        if seen&reach:raise ValueError('domain bridge')
        seen.update(reach);domains.append(dict(root=r,nets=len(reach)))
    if seen!=set(nets):raise ValueError('unclassified net')
    if any(by[r]['pins']['1'] is not None for r in ('J9','J10','J11')) or by['U952']['pins']['1']!='GND_L' or by['J906']['pins']['1']!='RX_VIO_A':raise ValueError('service boundary')
    # TI SNOSDC0A 6.3 rating VIN+5; 6.5 OVLO threshold min/max.
    # Necessary condition for one fixed, ideal divider to guarantee no trip at 5.145V and trip at 5.25V.
    # Leakage/resistor tolerances are deliberately excluded, so this is an optimistic feasibility check.
    kmin=5.145/1.183;kmax=5.25/1.223
    a['status']='DVDT_RATING_REVIEW_ONLY_G1_BLOCKED_G2_OPEN'
    a['delta212']=dict(modified=edits,added=[],removed=[])
    a['checks212']=dict(refs=len(by),pins=sum(len(p['pins']) for p in by.values()),nets=len(nets),nc=sum(n is None for p in by.values() for n in p['pins'].values()),domains=domains,prior_refs_preserved=len(prev),prior_refs_unchanged=len(prev)-len(changed),prior_pin_connections_unchanged=sum(len(p['pins']) for p in prev.values()),rating=dict(normal_5_145_V=10.145,conditional_fault_12_5_V=17.5,full_recommended_input_23_V=28,old_V=16,new_V=50),ideal_ovlo_divider=dict(no_trip_requires_multiplier_above=kmin,trip_requires_multiplier_at_most=kmax,feasible=kmin<kmax,scope='single monitored node, ideal divider only'),physical=False,electrical_transient='NOT_RUN')
    a['limits'].append('212: same 3.3nF timing capacitors with 50V C0G candidates meet catalog VIN+5 voltage rating for recommended input up to 23V; this does not prove actual fault stress, slew, dielectric derating or complete startup. Ideal LM73100 OVLO alone cannot guarantee both 5.145V no-trip and 5.25V trip at same node using specified threshold extremes; existing independent precision protection still requires validation.')
    return a
if __name__=='__main__':
    with zipfile.ZipFile(sys.argv[1]) as z:
        if z.testzip():raise ValueError('CRC')
        raw=z.read('INTEGRATED_REVIEW_210.json')
    a=patch(raw);out=Path(sys.argv[2]);out.write_text(json.dumps(a,indent=2)+'\n');print(json.dumps(a['checks212'],indent=2));print(out.stat().st_size,sha(out.read_bytes()))
