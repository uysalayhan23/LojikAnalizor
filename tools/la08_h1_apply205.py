"""205: vendor-reference transient protection delta, review only; no dynamic acceptance."""
import copy, hashlib, json, sys, zipfile
from collections import defaultdict
from pathlib import Path
BASE='d24582135b08f030b9bee6ff7ae79554adf7504208aebcd543be618fec017af5'
def sha(x): return hashlib.sha256(x).hexdigest()
def patch(raw):
    if sha(raw)!=BASE: raise ValueError('204 identity')
    a=json.loads(raw); prior=copy.deepcopy(a['parts']); by={p['ref']:p for p in a['parts']}; edits=[]; added=[]
    if len(by)!=573 or a['physical'] or a['production']!='BLOCKED': raise ValueError('prior status')
    def update(ref,old,**new):
        p=by[ref]
        if p['value']!=old: raise ValueError(ref+' old value')
        edits.append(dict(ref=ref,before=copy.deepcopy(p)));p.update(new);edits[-1]['after']=copy.deepcopy(p)
    def add(scope,prefix,ref,value,mpn,pins,roles):
        r=prefix+ref
        if r in by:raise ValueError('collision')
        p=dict(ref=r,source_ref=r.split('/')[-1],scope=scope,value=value,mpn_candidate=mpn,pins=pins,pin_roles=roles,footprint_status='OPEN')
        a['parts'].append(p);by[r]=p;added.append(r)
    for scope,prefix,np,g,out in [('L_MODULE','L_MODULE/','','GND_L','USB_5V_RAW'),('A_MODULE','A_MODULE/A_MODULE_','A_MODULE_','GND_A','A_MODULE_USB_5V_RAW')]:
        vin=np+'OV5_BETWEEN';snub=np+'OV_DAMP203';ov=np+'OV204_SENSE'
        if by[prefix+'US950']['pins']['5']!=vin or by[prefix+'US950']['pins']['6']!=out or by[prefix+'US950']['pins']['2']!=ov:raise ValueError('switch boundary')
        if by[prefix+'CD203']['pins']!={'1':snub,'2':g}:raise ValueError('snub boundary')
        update(prefix+'CD203','47uF 25V polymer +/-20% ESR30mohm',value='47uF 63V PET film nonpolar +/-10%; ESR/ESL and mechanical OPEN',mpn_candidate='MKS4C054706G00KSSD',footprint_status='OPEN')
        update(prefix+'RT204','34k 0.1% candidate',value='374k 0.1% candidate; leakage/OVLO threshold OPEN',mpn_candidate='OPEN_EXACT_MPN',footprint_status='OPEN')
        update(prefix+'RB204','10k 0.1% candidate',value='110k 0.1% candidate; leakage/OVLO threshold OPEN',mpn_candidate='OPEN_EXACT_MPN',footprint_status='OPEN')
        update(prefix+'CI950','1uF 25V effective >=1uF',value='1uF 50V X7R +/-10% nominal; combined effective CIN >=1uF OPEN',mpn_candidate='C3216X7R1H105K160AB',footprint_status='OPEN')
        add(scope,prefix,'CI205','1uF 50V X7R +/-10% nominal; combined effective CIN >=1uF OPEN','C3216X7R1H105K160AB',{'1':vin,'2':g},{'1':'input','2':'return'})
        add(scope,prefix,'CO205','10uF 50V X7R +/-10% nominal; effective capacitance OPEN','CGA5L1X7R1H106K160AC',{'1':out,'2':g},{'1':'output','2':'return'})
        add(scope,prefix,'DT205','13V bidirectional TVS; 21.5V at specified 28A pulse; pulse/thermal OPEN','SMBJ13CA',{'1':vin,'2':g},{'1':'bidirectional','2':'bidirectional'})
        add(scope,prefix,'DN205','40V 10A Schottky; two anodes at return, cathode at output; pulse/negative voltage OPEN','SS10P4-M3/86A',{'1':g,'2':g,'K':out},{'1':'anode1','2':'anode2','K':'cathode'})
    prev={p['ref']:p for p in prior};changed={r for r,p in prev.items() if by[r]!=p}
    if changed!={e['ref'] for e in edits} or len(added)!=8 or any(r not in by for r in prev):raise ValueError('delta scope')
    for r in ('J9','J10','J11'):
        if by[r]['pins']['1'] is not None:raise ValueError('external supply restored')
    if by['U952']['pins']['1']!='GND_L' or by['J906']['pins']['1']!='RX_VIO_A':raise ValueError('service')
    nets=defaultdict(list);parent={}
    def find(n):
        parent.setdefault(n,n)
        while parent[n]!=n:n=parent[n]
        return n
    def union(x,y):parent[find(x)]=find(y)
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
            for n in ns[1:]:union(ns[0],n)
    roots=['GND_L','GND_A']+[f'F{k}_RET' for k in range(1,9)]+['VIN_RET','A_MODULE_VIN_RET','FIELD_BUS_RET']
    comps={find(n) for n in nets}
    if comps!={find(r) for r in roots} or len(comps)!=13 or any(len(x)<2 for x in nets.values()):raise ValueError('domain or dangling')
    a['status']='SOURCE_TRANSIENT_CLAMP_REVIEW_ONLY_G1_BLOCKED_G2_OPEN'
    a['delta205']=dict(modified=edits,added=added,removed=[])
    a['checks205']=dict(refs=len(by),pins=sum(len(p['pins']) for p in a['parts']),nets=len(nets),nc=sum(n is None for p in a['parts'] for n in p['pins'].values()),domains=[dict(root=r,nets=sum(find(n)==find(r) for n in nets)) for r in roots],prior_refs_preserved=len(prev),prior_refs_unchanged=len(prev)-len(changed),modified=len(changed),added=len(added),physical=False,electrical_transient='NOT_RUN')
    a['limits'].append('205 reference clamp topology and higher resistance OVLO only; output Schottky VF is not guaranteed above -0.3V or nonnegative polymer voltage; TVS pulse energy, negative IN/OVLO behavior, leakage, DC bias, film ESR/ESL/size, restart and actual complete chain not qualified. 204 encrypted/opaque model incompatibility remains.')
    return a
if __name__=='__main__':
    src=Path(sys.argv[1]);out=Path(sys.argv[2]);raw=src.read_bytes()
    if src.suffix=='.zip':
        with zipfile.ZipFile(src) as z:
            if z.testzip():raise ValueError('source CRC')
            raw=z.read('INTEGRATED_REVIEW_204.json')
    result=patch(raw);out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result['checks205'],indent=2));print('SHA256',sha(out.read_bytes()),'bytes',out.stat().st_size)
