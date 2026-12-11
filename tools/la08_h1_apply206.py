"""206: downstream dual-latch monitoring and final-switch interlock; review only."""
import copy, hashlib, json, sys, zipfile
from collections import defaultdict
from pathlib import Path
BASE='8c28be3fa4ae33c66bb2b92f16bc8297a00127796af176606716596620ec8d84'
def sha(b):return hashlib.sha256(b).hexdigest()
def patch(raw):
    if sha(raw)!=BASE:raise ValueError('205 identity')
    a=json.loads(raw);prior=copy.deepcopy(a['parts']);by={p['ref']:p for p in a['parts']};added=[];edits=[];paths=[]
    if len(by)!=581 or a['physical'] or a['production']!='BLOCKED':raise ValueError('prior status')
    def add(scope,ref,value,pins,mpn='OPEN_EXACT_MPN'):
        if ref in by:raise ValueError('collision')
        p=dict(ref=ref,source_ref=ref.split('/')[-1],scope=scope,value=value,mpn_candidate=mpn,pins=pins,footprint_status='OPEN');a['parts'].append(p);by[ref]=p;added.append(ref)
    def update(ref,expected,**delta):
        p=by[ref]
        if p['pins']!=expected:raise ValueError('prior '+ref)
        before=copy.deepcopy(p);p.update(delta);edits.append(dict(ref=ref,before=before,after=copy.deepcopy(p)))
    for scope,prefix,np,g,rawnet,final,core in [('L_MODULE','L_MODULE/','','GND_L','USB_5V_RAW','+5V_L',''),('A_MODULE','A_MODULE/A_MODULE_','A_MODULE_','GND_A','A_MODULE_USB_5V_RAW','ADAPTER_5V','A_MODULE/A_MODULE_')]:
        for chain in ('','B_'):
            ref=np+chain+'REF25';wired=np+chain+'OV4_WIRED_N';hk=np+chain+'HK5';arm=np+chain+'ARM_Q';iso=np+'ISO12'
            original=by[prefix+chain+'UC940']['pins']
            if original!={'1':ref,'2':g,'3':np+chain+'OV4_SENSE','4':wired,'5':iso}:raise ValueError('upstream comparator')
            for label,node in [('RAW',rawnet),('FINAL',final)]:
                stem=prefix+chain+label+'206_';sense=np+chain+label+'206_SENSE'
                add(scope,stem+'UC','TLV1701AIDBVR',{'1':ref,'2':g,'3':sense,'4':wired,'5':iso},'TLV1701AIDBVR')
                add(scope,stem+'RT','10.8k 0.05% 10ppm/K',{'1':node,'2':sense})
                add(scope,stem+'RB','10k 0.05% 10ppm/K',{'1':sense,'2':g})
                add(scope,stem+'CC','100nF local bypass',{'1':iso,'2':g})
                paths.append(dict(domain=scope,chain=chain or 'A',monitored=node,comparator=stem+'UC',wired_reset=wired,arm=arm,nominal_threshold_V=5.2))
        enable=np+'RCB_EN1';permit=np+'FINAL206_PERMIT';q=np+'ARM_Q';bq=np+'B_ARM_Q'
        if by[core+'U951']['pins']['1']!=enable or by[core+'U951']['pins']['5']!=rawnet:raise ValueError('final switch')
        add(scope,prefix+'UG206','SN74LVC1G08DBVR',{'1':q,'2':bq,'3':g,'4':permit,'5':np+'B_HK5'},'SN74LVC1G08DBVR')
        add(scope,prefix+'CG206','100nF local bypass',{'1':np+'B_HK5','2':g})
        update(core+'R9611',{'1':rawnet,'2':enable},value='330ohm 1% series enable resistor',pins={'1':permit,'2':enable},mpn_candidate='OPEN_EXACT_MPN')
        update(core+'R9621',{'1':enable,'2':g},value='10k 1% final enable pulldown',mpn_candidate='OPEN_EXACT_MPN')
    old={p['ref']:p for p in prior};changed={r for r,p in old.items() if by[r]!=p}
    if changed!={e['ref'] for e in edits} or len(added)!=36 or len(changed)!=4:raise ValueError('delta scope')
    for r in ('J9','J10','J11'):
        if by[r]['pins']['1'] is not None:raise ValueError('external supply')
    if by['U952']['pins']['1']!='GND_L' or by['J906']['pins']['1']!='RX_VIO_A':raise ValueError('service')
    nets=defaultdict(list);graph=defaultdict(set)
    for p in a['parts']:
        pins=p['pins'];v=p['value']
        for k,n in pins.items():
            if n is not None:nets[n].append(p['ref']+'.'+k);graph[n]
        if v=='6N137':groups=[('2','3'),('5','6','7','8')]
        elif v.startswith('TLP2361'):groups=[('1','3'),('4','5','6')]
        elif v.startswith('TDK CC10-') or v.startswith('CC1R5-'):groups=[('1','2','3'),('5','6','7')]
        else:groups=[tuple(pins)]
        for group in groups:
            ns={pins[k] for k in group if k in pins}-{None}
            for n in ns:graph[n].update(ns-{n})
    roots=['GND_L','GND_A']+[f'F{k}_RET' for k in range(1,9)]+['VIN_RET','A_MODULE_VIN_RET','FIELD_BUS_RET'];seen=set();domains=[]
    for r in roots:
        reach={r};todo=[r]
        while todo:
            extra=graph[todo.pop()]-reach;reach.update(extra);todo.extend(extra)
        if reach&seen:raise ValueError('domain bridge')
        seen.update(reach);domains.append(dict(root=r,nets=len(reach)))
    if seen!=set(nets) or any(len(x)<2 for x in nets.values()):raise ValueError('dangling net')
    a['status']='DOWNSTREAM_MONITOR_INTERLOCK_REVIEW_ONLY_G1_BLOCKED_G2_OPEN'
    a['delta206']=dict(added=added,modified=edits,removed=[])
    a['checks206']=dict(refs=len(by),pins=sum(len(p['pins']) for p in a['parts']),nets=len(nets),nc=sum(n is None for p in a['parts'] for n in p['pins'].values()),domains=domains,prior_refs_preserved=len(old),prior_refs_unchanged=len(old)-len(changed),prior_pin_connections_changed=2,monitor_paths=paths,physical=False,electrical_transient='NOT_RUN')
    a['limits'].append('206 adds two downstream comparators per latch per domain and AND-gated final RCB enable. Logical coverage only; common housekeeping/source failures, brownout, Ioff leakage, loaded comparator thresholds/timing, independent cut timing, stored energy discharge and full electrical/physical acceptance OPEN. Nominal 5.2V trip is not guaranteed peak bound.')
    return a
if __name__=='__main__':
    src=Path(sys.argv[1]);out=Path(sys.argv[2]);raw=src.read_bytes()
    if src.suffix=='.zip':
        with zipfile.ZipFile(src) as z:
            if z.testzip():raise ValueError('CRC')
            raw=z.read('INTEGRATED_REVIEW_205.json')
    a=patch(raw);out.write_text(json.dumps(a,indent=2)+'\n');print(json.dumps(a['checks206'],indent=2));print(sha(out.read_bytes()),out.stat().st_size)
