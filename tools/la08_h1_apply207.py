"""207: qualify final enable with first switch PG and input/raw presence; review only."""
import copy, hashlib, json, sys
from collections import defaultdict
from pathlib import Path
BASE='75226b2a48398848e4275d06c5b9a6eb0ef7b2b81333dee9b9e64a4f7acfff11'
def sha(b):return hashlib.sha256(b).hexdigest()
def patch(raw):
    if sha(raw)!=BASE:raise ValueError('206 identity')
    a=json.loads(raw);old=copy.deepcopy(a['parts']);by={p['ref']:p for p in a['parts']};added=[];edits=[];paths=[]
    if len(by)!=617 or a['physical'] or a['production']!='BLOCKED':raise ValueError('baseline status')
    def add(scope,r,v,p,mpn='OPEN_EXACT_MPN'):
        if r in by:raise ValueError('collision')
        x=dict(ref=r,source_ref=r.split('/')[-1],scope=scope,value=v,mpn_candidate=mpn,pins=p,footprint_status='OPEN');by[r]=x;a['parts'].append(x);added.append(r)
    def edit(r,p):
        x=by[r];before=copy.deepcopy(x);x['pins']=p;edits.append(dict(ref=r,before=before,after=copy.deepcopy(x)))
    for scope,p,np,g,rawnet,core in [('L_MODULE','L_MODULE/','','GND_L','USB_5V_RAW',''),('A_MODULE','A_MODULE/A_MODULE_','A_MODULE_','GND_A','A_MODULE_USB_5V_RAW','A_MODULE/A_MODULE_')]:
        vin=np+'OV5_BETWEEN';pg=np+'PG207_OK';sense=np+'PG207_TH';hk=np+'B_HK5';ref=np+'B_REF25';iso=np+'ISO12';permit=np+'FINAL206_PERMIT';out=np+'FINAL207_PERMIT';en=np+'RCB_EN1'
        s=by[p+'US950']['pins']
        if s['3'] is not None or s['4']!=g or s['5']!=vin or s['6']!=rawnet:raise ValueError('first switch interface')
        edit(p+'US950',{**s,'3':pg,'4':sense})
        add(scope,p+'RP207T','27k 0.1% candidate',{'1':rawnet,'2':sense})
        add(scope,p+'RP207B','10k 0.1% candidate',{'1':sense,'2':g})
        add(scope,p+'RPG207','22k 1% PG pullup',{'1':hk,'2':pg})
        for tag,node in [('IN',vin),('RAW',rawnet)]:
            sn=np+tag+'207_UV';stem=p+tag+'207_'
            add(scope,stem+'UC','TLV1701AIDBVR',{'1':sn,'2':g,'3':ref,'4':pg,'5':iso},'TLV1701AIDBVR')
            add(scope,stem+'RT','5.00k 0.1% candidate',{'1':node,'2':sn})
            add(scope,stem+'RB','10k 0.1% candidate',{'1':sn,'2':g})
            add(scope,stem+'CC','100nF local bypass',{'1':iso,'2':g})
            paths.append(dict(domain=scope,rail=node,comparator=stem+'UC',threshold_nominal_V=3.75,output=pg))
        add(scope,p+'UG207','SN74LVC1G08DBVR',{'1':permit,'2':pg,'3':g,'4':out,'5':hk},'SN74LVC1G08DBVR')
        add(scope,p+'CG207','100nF local bypass',{'1':hk,'2':g})
        if by[core+'R9611']['pins']!={'1':permit,'2':en}:raise ValueError('final enable boundary')
        edit(core+'R9611',{'1':out,'2':en})
    prev={p['ref']:p for p in old};changed={r for r,p in prev.items() if p!=by[r]}
    if changed!={e['ref'] for e in edits} or len(added)!=26:raise ValueError('delta')
    nets=defaultdict(list);parent={}
    def find(n):
        parent.setdefault(n,n)
        while parent[n]!=n:n=parent[n]
        return n
    for p in a['parts']:
        v=p['value'];pins=p['pins']
        for k,n in pins.items():
            if n is not None:nets[n].append(p['ref']+'.'+k);find(n)
        if v=='6N137':groups=[('2','3'),('5','6','7','8')]
        elif v.startswith('TLP2361'):groups=[('1','3'),('4','5','6')]
        elif v.startswith('TDK CC10-') or v.startswith('CC1R5-'):groups=[('1','2','3'),('5','6','7')]
        else:groups=[tuple(pins)]
        for group in groups:
            ns=sorted({pins[k] for k in group if k in pins}-{None})
            for n in ns[1:]:parent[find(n)]=find(ns[0])
    roots=['GND_L','GND_A']+[f'F{k}_RET' for k in range(1,9)]+['VIN_RET','A_MODULE_VIN_RET','FIELD_BUS_RET']
    if len({find(n) for n in nets})!=13 or len({find(r) for r in roots})!=13 or any(len(x)<2 for x in nets.values()):raise ValueError('domains/dangling')
    if any(by[r]['pins']['1'] is not None for r in ('J9','J10','J11')) or by['U952']['pins']['1']!='GND_L' or by['J906']['pins']['1']!='RX_VIO_A':raise ValueError('service')
    a['status']='PG_SEQUENCE_REVIEW_ONLY_G1_BLOCKED_G2_OPEN';a['delta207']=dict(modified=edits,added=added,removed=[])
    a['checks207']=dict(refs=len(by),pins=sum(len(p['pins']) for p in a['parts']),nets=len(nets),nc=sum(n is None for p in a['parts'] for n in p['pins'].values()),domains=[dict(root=r,nets=sum(find(n)==find(r) for n in nets)) for r in roots],prior_refs_preserved=len(prev),prior_refs_unchanged=len(prev)-len(changed),monitor_paths=paths,physical=False,electrical_transient='NOT_RUN')
    a['limits'].append('207 PG qualification and two UV guards per domain, not proof of safe rail voltage or timing. PG may be ambiguous when unpowered; guards only valid within comparator/reference/logic supply ranges. PGTH hysteresis, loading, brownout, restart, inrush and electrical/physical acceptance OPEN.')
    return a
if __name__=='__main__':
    p=Path(sys.argv[2]);a=patch(Path(sys.argv[1]).read_bytes());p.write_text(json.dumps(a,indent=2)+'\n');print(json.dumps(a['checks207'],indent=2));print(sha(p.read_bytes()),p.stat().st_size)
