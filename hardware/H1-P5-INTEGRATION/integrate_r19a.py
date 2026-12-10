"""Source-level composition of existing R19A and OV5-CONTROL. Not a CAD/physical release."""
import copy,csv,hashlib,importlib.util,json,sys
from pathlib import Path
from collections import defaultdict,Counter
MODEL_SHA='651dced5a5772ad9da0f874d8cef6e4a8c375f277fa09f498d80298f0a0b828d'
CONTROL='d8b5ef913d0e467206666ad000c11fb6797409e8'
AUDIT='0aacab50a4ac2eb74800815edb0e586dcd7252fc'

def blob(p):
    b=p.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def load_module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def load(root):
    root=Path(root).resolve();model=root/'r19a_model/R19A_SOURCE_MODEL.json';audit=root/'r19a_audit/SOURCE_AUDIT.json'
    if hashlib.sha256(model.read_bytes()).hexdigest()!=MODEL_SHA or blob(audit)!=AUDIT:raise ValueError('R19A identity')
    if blob(root/'control_review.py')!=CONTROL:raise ValueError('control identity')
    a=json.loads(audit.read_text())
    for name,s in a['source_files'].items():
        if blob(root/'original_chain'/name)!=s['git_blob']:raise ValueError('original identity '+name)
    base=root/'base';sys.path.insert(0,str(base));c=load_module('control_review',root/'control_review.py');d,p,v,z,m,rx=c.load(base)
    import protection,refinement
    return json.loads(model.read_text()),c,d,p,v,z,m,rx,protection,refinement

def index(parts):
    by={p['ref']:p for p in parts}
    if len(by)!=len(parts):raise ValueError('duplicate reference')
    return by

def reconcile(by):
    expected={'J9':{'1':'ADAPTER_5V','2':'GND_A','3':'EXT_ADAPTER_TX','4':'EXT_ADAPTER_RX'},'JTX101':{'1':'EXT_ADAPTER_TX','2':'ADAPTER_TX'},'JRX101':{'1':'EXT_ADAPTER_RX','2':'ADAPTER_RX'}}
    for r,p in expected.items():
        if by[r]['pins']!=p:raise ValueError('service boundary '+r)
    return [dict(port='J9.'+k,net=n,link='JTX101' if k=='3' else 'JRX101' if k=='4' else None) for k,n in expected['J9'].items()]

def compose(root):
    old,c,d,p,v,z,m,rx,pr,rf=load(root);base=Path(root)/'base';flat=[q for b in old for q in b];old_by=index(flat);service=reconcile(old_by)
    # Use actual full source for all applicable original overlays, never a pin-only fixture.
    dd=pr.overlay(old);tx=rf.refine_tx(dd['tx_inhibit']);rev=dd['reverse_supply'];rd=rx.design(m,old)
    core=copy.deepcopy(old[-1]);by=index(core);edits=[]
    for name,delta in [('P4_TX',tx),('P3_RCB',rev),('RX2',rd)]:
        for e in delta['edits']:
            q=by[e['ref']];k=e['pin']
            if q['pins'][k]!=e['old_net']:raise ValueError('stale delta')
            q['pins'][k]=e['new_net'];edits.append(dict(scope=name,**e))
        for q in delta['add']:
            if q['ref'] in by:raise ValueError('core reference collision')
            q=copy.deepcopy(q);core.append(q);by[q['ref']]=q
    pw=c.control(d,p,v,z,m);f,s=c.field_supply(d,p,m);am=c.adapter_module(base,pw)
    p.verify_domains(v,base,f)
    # The existing OV5 permits one L module assigned to J11 or J10. Freeze J11 for
    # this source review; J10 remains a separate raw input, not tied to J11.
    # A module is a separate conditional harness assignment, not permission to parallel USB supplies.
    parts=[]
    def attach(scope,qs,qualify=False):
        for q in qs:
            a=copy.deepcopy(q);a['source_ref']=q['ref'];a['scope']=scope
            if qualify:a['ref']=scope+'/'+q['ref']
            parts.append(a)
    attach('CORE',core)
    for i,b in enumerate(f,1):attach('FIELD'+str(i),b)
    attach('FIELD_SUPPLY',s,True);attach('L_MODULE',pw['parts'],True);attach('A_MODULE',am,True)
    by=index(parts);reconcile(by)
    # Explicit inter-module contracts. These are harness net associations, not PCB routing.
    contracts=[('L_MODULE/US950','6','J11','1','USB_5V_RAW'),('J11','1','U951','5','USB_5V_RAW'),('J10','1','U952','5','EXT_5V_RAW'),('A_MODULE/A_MODULE_U951','6','J9','1','ADAPTER_5V'),('A_MODULE/A_MODULE_U951','8','J9','2','GND_A')]
    for i in range(1,9):
        contracts.extend([('FIELD_SUPPLY/PSF'+str(i),'7','JF94'+str(i),'1',f'F{i}_ISO12'),('FIELD_SUPPLY/PSF'+str(i),'5','JF94'+str(i),'2',f'F{i}_RET')])
    for a,k,b,l,n in contracts:
        if by[a]['pins'][k]!=n or by[b]['pins'][l]!=n:raise ValueError('harness contract '+n)
    checks=validate(parts)
    # Full delta with source refs preserved; old field components replaced only in separate review.
    retained=[];changed=[];removed=[];added=[]
    for r,q in old_by.items():
        if r not in by:removed.append(r);continue
        a={k:v for k,v in by[r].items() if k not in ('scope','source_ref')}
        if a==q:retained.append(r)
        else:changed.append(dict(ref=r,before=q,after=a))
    added=[q['ref'] for q in parts if q['ref'] not in old_by]
    return dict(status='SOURCE_COMPOSED_REVIEW_ONLY',parts=parts,delta=dict(retained=retained,changed=changed,removed_from_review_only=removed,added=added,explicit_core_pin_edits=edits),service=service,contracts=[dict(source=a+'.'+k,destination=b+'.'+l,net=n) for a,k,b,l,n in contracts],checks=checks,negative_evidence=dict(energy=c.energy(),rail=c.budget(d,p),step_ramp=d.transient(p),field=d.field_screen(p)),limits=['J11 assigned one L module; J10 independent input not qualified','A module conditional assignment only; J9 adapter power direction/USB source conflict OPEN','J906 VIO actual target supply required','Qualified IDs are not final KiCad references or footprint approval','New field UO pin count differs from legacy PC817; no old footprint reuse','G1/G2 remain open; no electrical simulation or physical acceptance'],physical=False,production='BLOCKED')

def validate(parts):
    by=index(parts);reconcile(by);nets=defaultdict(list);graph=defaultdict(set)
    for q in parts:
        pins=q['pins'];r=q['ref'];value=q['value']
        for k,n in pins.items():
            if n is not None:nets[n].append(r+'.'+k);graph[n]
        # Connectivity-domain partition only, not equivalent-circuit or conduction model.
        if value=='6N137':groups=[('2','3'),('5','6','7','8')]
        elif value.startswith('TLP2361'):groups=[('1','3'),('4','5','6')]
        elif value.startswith('TDK CC10-') or value.startswith('CC1R5-'):groups=[('1','2','3'),('5','6','7')]
        else:groups=[tuple(pins)]
        for g in groups:
            ns={pins[k] for k in g if k in pins}-{None}
            for n in ns:graph[n].update(ns-{n})
    for n,ends in [('EXT_ADAPTER_TX',{'J9.3','JTX101.1'}),('EXT_ADAPTER_RX',{'J9.4','JRX101.1'})]:
        if set(nets[n])!=ends:raise ValueError('external service bypass '+n)
    if set(nets['RX_VIO_A'])!={'J906.1','U97101.5','RP97101.1','CP97101.1'}:raise ValueError('VIO boundary')
    if by['SW9']['pins']!={'1':'USB_5V','2':'+5V_L','3':'EXT_5V'}:raise ValueError('selector boundary')
    roots=['GND_L','GND_A']+[f'F{i}_RET' for i in range(1,9)]+['VIN_RET','A_MODULE_VIN_RET','FIELD_BUS_RET'];domains=[];seen=set()
    for root in roots:
        reachable={root};todo=[root]
        while todo:
            ns=graph[todo.pop()]-reachable;reachable.update(ns);todo.extend(ns)
        if reachable&seen:raise ValueError('domain bridge '+root)
        seen.update(reachable);domains.append(dict(root=root,nets=len(reachable)))
    if seen!=set(graph):raise ValueError('unclassified nets '+str(set(graph)-seen))
    return dict(refs=len(by),pins=sum(len(q['pins']) for q in parts),nets=len(nets),nc=sum(n is None for q in parts for n in q['pins'].values()),domains=domains,one_endpoint_nets=sorted(n for n,v in nets.items() if len(v)==1),scope_counts=dict(Counter(q['scope'] for q in parts)))

def generate(root,out):
    a=compose(root);out=Path(out);out.mkdir();(out/'INTEGRATED_REVIEW.json').write_text(json.dumps(a,indent=2)+'\n');nets=defaultdict(list)
    with (out/'PIN_MAP.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['scope','ref','source_ref','value','pin','net','footprint_candidate']);
        for q in a['parts']:
            for k,n in q['pins'].items():
                w.writerow([q['scope'],q['ref'],q['source_ref'],q['value'],k,n,q.get('foot','OPEN')]);
                if n is not None:nets[n].append(q['ref']+'.'+k)
    with (out/'NETLIST.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['net','endpoints']);w.writerows((n,' '.join(v)) for n,v in sorted(nets.items()))
    return a
if __name__=='__main__':
    a=generate(*sys.argv[1:]);print(json.dumps(a['checks'],indent=2));print({k:len(v) for k,v in a['delta'].items()})
