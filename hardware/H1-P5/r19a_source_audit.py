"""Audit the *executed* original R19A model against retained interface extracts.
Read-only engineering evidence; does not apply a protection delta or approve hardware.
Run after original source_bridge.py; use a new output directory.
"""
import ast, csv, hashlib, json, sys
from collections import defaultdict
from pathlib import Path

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):
    b=p.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def run(root, base, model_dir, out):
    root,base,model_dir,out=map(Path,(root,base,model_dir,out))
    chain=json.loads((model_dir/'SOURCE_CHAIN.json').read_text())
    if chain['full_R19A']!='SOURCE_EXECUTED_INTERFACE_CHECKED' or len(chain['source_status'])!=11 or set(chain['source_status'].values())!={'MATCH'}:raise ValueError('source execution incomplete')
    bridge=root/'hardware/H1-P5/source_bridge.py'
    if blob(bridge)!='6271d9bfa9cf55521290908edce79e513151742e':raise ValueError('bridge identity')
    pins=next(ast.literal_eval(n.value) for n in ast.parse(bridge.read_text()).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PINS' for t in n.targets))
    for name,h in {'p2_interface.json':'9223b6ade2fb1dbcbc6c8618ed57639f73371974','inherited_interface.json':'cf7f32e12ce2757e92639f95c5c1dc72388ff451','field_template.json':'b8cf2e0e06d98dcb618a625769524f36f41a3e6b'}.items():
        if blob(base/name)!=h:raise ValueError('extract identity '+name)
    files={}
    for k,want in pins.items():
        f=root/k; h=blob(f)
        if h!=want:raise ValueError('source pin mismatch '+k)
        files[k]=dict(git_blob=h,bytes=f.stat().st_size,sha256=sha(f))
    if set(files)!=set(chain['source_status']):raise ValueError('source set mismatch')
    source=model_dir/'R19A_SOURCE_MODEL.json';blocks=json.loads(source.read_text())
    by={};nets=defaultdict(list);rows=[]
    for i,b in enumerate(blocks):
        for p in b:
            ref=p['ref'];pins=p['pins']
            if ref in by:raise ValueError('duplicate reference '+ref)
            by[ref]=p
            for k,n in pins.items():
                if n is not None:nets[n].append(ref+'.'+k)
                rows.append(dict(block=i+1,ref=ref,pin=k,net=n or '',status='NC' if n is None else 'CONNECTED',value=p['value'],footprint=p['foot']))
    nc=sum(r['status']=='NC' for r in rows)
    counts=dict(refs=len(by),pins=len(rows),nets=len(nets),wired=len(rows)-nc,nc=nc,field_refs=sum(map(len,blocks[:8])),logic_refs=len(blocks[-1]))
    if counts!=dict(refs=224,pins=605,nets=156,wired=581,nc=24,field_refs=120,logic_refs=104):raise ValueError('R19A model shape')
    # Direct field pin/value comparison against the exact P4 template, separately from the bridge.
    template=json.loads((base/'field_template.json').read_text())['rows']
    field_pin_count=0
    for ch,b in enumerate(blocks[:8],1):
        def name(n):return n if n in ('+5V_L','GND_L') else 'SIG'+str(ch) if n=='SIG' else f'F{ch}_{n}'
        expected={ref+str(ch):(val,{str(i):name(n) for i,n in enumerate(pins,1)}) for ref,val,pins in template}
        if expected!={p['ref']:(p['value'],p['pins']) for p in b}:raise ValueError('field block mismatch')
        field_pin_count+=sum(len(p['pins']) for p in b)
    comparisons={}
    for fn in ('p2_interface.json','inherited_interface.json'):
        extract=json.loads((base/fn).read_text()); diff=[]; count=0; ref_count=0
        for b in extract:
            for p in b:
                ref=p['ref'];ref_count+=1
                for k,n in p['pins'].items():
                    count+=1; actual=by[ref]['pins'][k]
                    if actual!=n:diff.append(dict(ref=ref,pin=k,extract=n,source=actual))
        comparisons[fn]=dict(refs=ref_count,pins=count,matched=count-len(diff),differences=diff,scope='pin/net only')
    expected=[dict(ref='J9',pin='3',extract='ADAPTER_TX',source='EXT_ADAPTER_TX'),dict(ref='J9',pin='4',extract='ADAPTER_RX',source='EXT_ADAPTER_RX')]
    if comparisons['p2_interface.json']['differences']!=expected or comparisons['inherited_interface.json']['differences']:raise ValueError('unexpected retained extract comparison')
    links={r:by[r]['pins'] for r in ('J9','JTX101','JRX101','J10','J11','SW9','U9')}
    if links['JTX101']!={'1':'EXT_ADAPTER_TX','2':'ADAPTER_TX'} or links['JRX101']!={'1':'EXT_ADAPTER_RX','2':'ADAPTER_RX'}:raise ValueError('service boundary mismatch')
    result=dict(source_chain='SOURCE_EXECUTED_INTERFACE_CHECKED',source_files=files,source_bytes=sum(v['bytes'] for v in files.values()),source_bridge_blob=blob(root/'hardware/H1-P5/source_bridge.py'),model_sha256=sha(source),counts=counts,field_blocks_matched=8,field_pins_matched=field_pin_count,extract_comparisons=comparisons,service_ports=links,adapter_harness_status='RECONCILIATION_REQUIRED: preserve JTX101/JRX101 and external/internal nets',physical=False,production='BLOCKED')
    out.mkdir()
    with (out/'PIN_MAP.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    with (out/'NETLIST.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['net','endpoints']);w.writerows((k,' '.join(v)) for k,v in sorted(nets.items()))
    (out/'SOURCE_AUDIT.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
if __name__=='__main__': print(json.dumps(run(*sys.argv[1:]),indent=2))
