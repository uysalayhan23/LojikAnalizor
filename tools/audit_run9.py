"""Strict independent actual-export audit, including all NC endpoints and mount source hash."""
import csv,json,re,hashlib,sys
from pathlib import Path
from collections import Counter

def parse(s):
    stack=[];root=None
    for t in re.findall(r'"(?:\\.|[^"\\])*"|[^\s()"]+|[()]',s):
        if t=='(':
            n=[]
            if stack:stack[-1].append(n)
            else:
                assert root is None;root=n
            stack.append(n)
        elif t==')':stack.pop()
        else:stack[-1].append(json.loads(t) if t.startswith('"') else t)
    assert not stack and root
    return root

def fields(x,k):return [n for n in x if isinstance(n,list) and n and n[0]==k]
def field(x,k):
    v=fields(x,k);assert len(v)==1,(k,v);return v[0]

def net_audit(path,rev):
    p=Path(path);rows=list(csv.DictReader((p/'PIN_MAP.csv').read_text().splitlines()))
    expected={(r['cad_ref'],r['cad_pin']):None if r['net'].startswith('NC_') else r['net'] for r in rows};assert len(expected)==len(rows)
    root=parse((p/(rev+'.net')).read_text());refs=[field(x,'ref')[1] for x in fields(field(root,'components'),'comp')];assert len(refs)==len(set(refs));assert set(refs)=={a for a,b in expected}
    got={};nets=set()
    for n in fields(field(root,'nets'),'net'):
        name=field(n,'name')[1].removeprefix('/');nodes=fields(n,'node');assert nodes
        nc=name.startswith('unconnected-')
        if nc:assert len(nodes)==1
        else:assert name not in nets;nets.add(name)
        for x in nodes:
            ep=(field(x,'ref')[1],field(x,'pin')[1]);assert ep not in got
            if nc:assert field(x,'pintype')[1].endswith('+no_connect')
            got[ep]=None if nc else name
    assert got==expected,(rev,set(got.items())^set(expected.items()))
    return dict(refs=len(refs),pins=len(got),connected=sum(v is not None for v in got.values()),nc=sum(v is None for v in got.values()),nets=len(nets))

def audit(root,original):
    root=Path(root);board=(root/'mount/R2-R6-mount-DRAFT.kicad_pcb').read_bytes();sha=hashlib.sha256(board).hexdigest();assert sha=='cf001ae9d16a8241bbda2ca6eeef574a10b4c5ead7ff33e234d540a49548dbb5'
    original=Path(original).read_bytes();assert hashlib.sha256(original).hexdigest()=='f0ece0fe72dc6eec3dd670643f52e7bd8ea9ff36d0a44228f5b0ebe9f4f0e319'
    a,b=parse(original.decode()),parse(board.decode());holes=fields(b,'footprint')[-4:];assert len(fields(a,'footprint'))==80 and len(fields(b,'footprint'))==84
    coords=[]
    for h in holes:
        assert h[1]=='LA08:Mount_NPTH_3.2';p=field(h,'pad');assert p[1:4]==['','np_thru_hole','circle'];assert field(p,'drill')[1]=='3.2';coords.append(tuple(map(float,field(h,'at')[1:3])));b.remove(h)
    assert coords==[(22.,0.),(136.,0.),(6.,98.),(152.,98.)] and a==b
    return {'R3TR':net_audit(root/'R3TR','R3TR'),'R2DTR':net_audit(root/'R2DTR','R2DTR'),'mount_board_sha256':sha,'preserved_segments':len(fields(a,'segment')),'preserved_vias':len(fields(a,'via')),'added_npth':len(holes),'production_release':False}
if __name__=='__main__':print(json.dumps(audit(*sys.argv[1:3]),indent=2))
