"""Run pinned original source chain, without replacing it with a fixture."""
import json, subprocess, sys
from pathlib import Path
import candidate as c
PINS={
 'hardware/R3TR/local_design.py':'0532f759916dd3e3727e08b9bcb8e6142222b5ae',
 'hardware/R2DTR/dual_limit.py':'f6234147e742882be0b57e2094f25223f1b57b52',
 'hardware/R2DTR10/design_r10.py':'a76df5b89847db1565f013bae50ac81afbef2dc3',
 'hardware/R2DTR14/service_isolation.py':'8394e4a455eeb45f60360dd76bbb90de69fa1322',
 'hardware/R2DTR15/guard.mjs':'6b230e0403cbf80f1e14db53b4b8e3d2c0dc0341',
 'hardware/R2DTR16/window_guard.py':'119c4c71d90a6b685844981a4c9d3cefd874838e',
 'hardware/R2DTR17/buffer_guard.py':'6ab2c8eedec09b084db398b5b882633ff8f575f6',
 'hardware/R2DTR18/idle_guard.py':'f84aa8be8ad979171ffc34b44d4d622a0a923fdc',
 'hardware/R2DTR19/field_qualification.py':'4afbbae6ff7f412f67ff2765857ba72e1b158ed7',
 'hardware/R2DTR19/generate_product.py':'c7dfa21779b2285eaf5e37f6b9a2cb80e4061069',
 'hardware/R2DTR19A/product03.py':'63424868fca85c78f435a3d56365724841ce6ea0',
}
P4={'refinement.py':'1cb13c514af966906afd059d6e65cd61f1e1d626','field_template.json':'b8cf2e0e06d98dcb618a625769524f36f41a3e6b'}
def run(root,p4,out):
    root,p4,out=Path(root).resolve(),Path(p4).resolve(),Path(out)
    status={k:('MISSING' if not (root/k).is_file() else 'MATCH' if c.blob(root/k)==h else 'MISMATCH') for k,h in PINS.items()}
    if 'MISMATCH' in status.values():raise ValueError('pinned source mismatch')
    if any(status[k]!='MATCH' for k in list(PINS)[:5]):raise ValueError('prefix missing')
    if any(c.blob(p4/k)!=h for k,h in P4.items()):raise ValueError('P4 mismatch')
    sys.path.insert(0,str(p4));import refinement
    sys.path.insert(0,str(root/'hardware/R2DTR14'));import service_isolation
    r14=service_isolation.design()
    uri=(root/'hardware/R2DTR15/guard.mjs').as_uri()
    script='import {patchR14} from '+json.dumps(uri)+"; import fs from 'node:fs'; console.log(JSON.stringify(patchR14(JSON.parse(fs.readFileSync(0,'utf8')))));"
    r15=json.loads(subprocess.check_output(['node','--input-type=module','-e',script],input=json.dumps(r14),text=True))
    if r14[:8]!=r15[:8]:raise ValueError('R15 field changed')
    old=refinement.inherited_fields();changes=[]
    for actual,target in zip(r15[:8],old):
        a={p['ref']:p for p in actual};b={p['ref']:p for p in target}
        if a.keys()!=b.keys():raise ValueError('reference mismatch')
        for k,p in a.items():
            if p['pins']!=b[k]['pins']:raise ValueError('pin mismatch '+k)
            if p['value']!=b[k]['value']:
                allowed=(k.startswith(('RSH','RSL')) and p['value']=='91R 1% 0.25W' and b[k]['value']=='100R 1% 0.25W') or (k.startswith(('RBH','RBL')) and p['value']=='2.4k 1% 0.5W' and b[k]['value']=='2.4k 1% 1W Yageo FMP100FRF52-2K4')
                if not allowed:raise ValueError('unexpected value change '+k)
                changes.append(k)
    if len(changes)!=48:raise ValueError('expected 48 value changes')
    result={'source_status':status,'R14_refs':sum(map(len,r14)),'R15_refs':sum(map(len,r15)),'R15_pins':sum(len(p['pins']) for b in r15 for p in b),'field_refs':sum(map(len,r15[:8])),'field_pins':sum(len(p['pins']) for b in r15[:8] for p in b),'field_value_deltas':changes,'full_R19A':'NOT_RUN_MISSING_SOURCE','physical':False}
    out.mkdir()
    (out/'R15_SOURCE_MODEL.json').write_text(json.dumps(r15,indent=2)+'\n')
    if all(v=='MATCH' for v in status.values()):
        sys.path.insert(0,str(root/'hardware/R2DTR19A'));import product03
        blocks,topology,changes,bindings=product03.make_candidate()
        c.verify_full(blocks)
        (out/'R19A_SOURCE_MODEL.json').write_text(json.dumps(blocks,indent=2)+'\n')
        result['full_R19A']='SOURCE_EXECUTED_INTERFACE_CHECKED'
        result['R19A_refs']=sum(map(len,blocks));result['R19A_pins']=sum(len(p['pins']) for b in blocks for p in b)
    (out/'SOURCE_CHAIN.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
if __name__=='__main__':print(json.dumps(run(*sys.argv[1:]),indent=2))
