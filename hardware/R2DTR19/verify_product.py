"""Independent structural readback of generated schematic; not native KiCad ERC."""
import argparse,csv,json,re
from pathlib import Path
from generate_product import exact_design,groups,geometry,placements,u,PROJECT,LIB

def parse(path):
    tokens=re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()]+',path.read_text())
    stack=[];root=None
    for token in tokens:
        if token=='(':
            item=[]
            if stack:stack[-1].append(item)
            elif root is None:root=item
            else:raise ValueError('Multiple roots')
            stack.append(item)
        elif token==')':
            if not stack:raise ValueError('Unbalanced close')
            stack.pop()
        else:
            if not stack:raise ValueError('Token outside root')
            stack[-1].append(json.loads(token) if token.startswith('"') else token)
    if stack or root is None:raise ValueError('Unbalanced schematic')
    return root

def nodes(x,tag):return [v for v in x if isinstance(v,list) and v[0]==tag]
def one(x,tag):
    a=nodes(x,tag)
    if len(a)!=1:raise ValueError(f'Expected one {tag}')
    return a[0]
def props(x):return {v[1]:v[2] for v in nodes(x,'property')}
def xy(a):return tuple(round(float(v),4) for v in a[1:3])
def readcsv(p):
    with p.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))

def verify(dest,field_map=None):
    if not __debug__:raise RuntimeError('Run without Python -O for structural assertions')
    d=Path(dest);cad=d/'KiCad';b,t=exact_design();g=groups(b);expected={(p['ref'],k):v for block in b for p in block for k,v in p['pins'].items()};actual={};allrefs={};ncs=0
    root=parse(cad/(PROJECT+'.kicad_sch'));assert root[0]=='kicad_sch' and one(root,'uuid')[1]==u('root')
    sheets={props(x)['Sheetfile']:x for x in nodes(root,'sheet')};assert set(sheets)=={k+'.kicad_sch' for k,_,_ in g}
    for key,title,ps in g:
        r=parse(cad/(key+'.kicad_sch'));lib={x[1]:x for x in nodes(one(r,'lib_symbols'),'symbol')};labels={};wires={};nc=set()
        for x in nodes(r,'global_label'):
            a=xy(one(x,'at'));assert a not in labels;labels[a]=x[1]
        for x in nodes(r,'wire'):
            a,bp=[xy(p) for p in nodes(one(x,'pts'),'xy')];assert bp in labels
            if a in wires:raise ValueError('Duplicate wire start')
            wires[a]=bp
        for x in nodes(r,'no_connect'):
            a=xy(one(x,'at'));assert a not in nc;nc.add(a)
        pins_seen=set();used_labels=set();used_wires=set();used_nc=set()
        by={p['ref']:p for p in ps}
        for s in nodes(r,'symbol'):
            p=props(s);ref=p['Reference'];assert ref in by and ref not in allrefs;allrefs[ref]=p
            assert p['Value']==by[ref]['value'] and p['Footprint']==by[ref]['foot']
            libid=one(s,'lib_id')[1];assert libid==LIB+':P_'+ref
            sy=lib[libid];unit=next(x for x in nodes(sy,'symbol') if x[1].endswith('_1_1'));sx,syy=xy(one(s,'at'))
            pins=nodes(unit,'pin');assert len(pins)==len(by[ref]['pins'])
            assert {one(x,'number')[1] for x in pins}==set(by[ref]['pins'])
            for pin in pins:
                k=one(pin,'number')[1];px,py=xy(one(pin,'at'));loc=round(sx+px,4),round(syy-py,4)
                assert loc not in pins_seen;pins_seen.add(loc)
                if loc in nc:
                    assert loc not in wires;net=None;used_nc.add(loc);ncs+=1
                else:
                    end=wires[loc];net=labels[end];used_wires.add(loc);used_labels.add(end)
                actual[(ref,k)]=net
        assert used_labels==set(labels) and used_wires==set(wires) and used_nc==nc
        assert set(by)=={p['Reference'] for s in nodes(r,'symbol') for p in [props(s)]}
    assert actual==expected
    pins=readcsv(d/'PIN_MAP.csv');assert len(pins)==605 and {(p['ref'],p['pin']):p['net'] or None for p in pins}==expected
    bom=readcsv(d/'BOM_BY_REF.csv');assert len(bom)==224 and {p['ref']:(p['value'],p['footprint_candidate']) for p in bom}=={p['ref']:(p['value'],p['foot']) for block in b for p in block}
    nets=readcsv(d/'NETLIST.csv');assert len(nets)==156 and {tuple(v.split('.')):r['net'] for r in nets for v in r['endpoints'].split()}=={k:v for k,v in expected.items() if v is not None}
    grouped=readcsv(d/'BOM_GROUPED.csv');assert len(grouped)==48 and sum(int(x['qty']) for x in grouped)==224
    assert sorted(ref for x in grouped for ref in x['refs'].split())==sorted(allrefs)
    checked=0
    if field_map:
        old=readcsv(Path(field_map));assert len(old)==288
        for r in old:
            assert expected[(r['ref'],r['pin'])]==r['net'] and allrefs[r['ref']]['Value']==r['value'] and allrefs[r['ref']]['Footprint']==r['footprint_candidate'];checked+=1
    return dict(structural_readback='PASS',refs=len(allrefs),pins=len(actual),nc=ncs,field_prior_rows=checked,sheets=len(sheets)+1,native_kicad='NOT_RUN',physical_acceptance=False)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination');p.add_argument('--field-map');a=p.parse_args();print(json.dumps(verify(a.destination,a.field_map),indent=2))
