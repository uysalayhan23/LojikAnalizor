"""Independent serialized KiCad board audit; exact and explicit 1 nm discrepancy report."""
import json
import math
import re
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path
from route_template import build, WIDTH

def parse(text):
    stack=[];root=None
    for token in re.findall(r'"(?:\\.|[^"\\])*"|[^\s()"]+|[()]',text):
        if token=='(':
            node=[]
            if stack:stack[-1].append(node)
            elif root is None:root=node
            else:raise ValueError('multiple roots')
            stack.append(node)
        elif token==')':stack.pop()
        else:stack[-1].append(json.loads(token) if token.startswith('"') else token)
    if stack or not root or root[0]!='kicad_pcb':raise ValueError('invalid board')
    return root

def fields(node,tag):return [x for x in node if isinstance(x,list) and x and x[0]==tag]
def field(node,tag):return fields(node,tag)[0]
def nm(value):
    exact=Decimal(str(value))*1000000
    integer=int(exact)
    if exact!=integer:raise ValueError("sub-nanometre coordinate")
    return integer
def mm(value):return value/1000000

def pad_list(root):
    result=[]
    for fp in fields(root,'footprint'):
        x,y,*ang=field(fp,'at')[1:];x,y=nm(x),nm(y)
        angle=Decimal(ang[0]) if ang else Decimal(0)
        if angle%90:raise ValueError('unexpected footprint rotation')
        c,s=[(1,0),(0,1),(-1,0),(0,-1)][int(angle/90)%4]
        props={x[1]:x[2] for x in fields(fp,'property')}
        for pad in fields(fp,'pad'):
            if pad[2]!='thru_hole':raise ValueError('unexpected non-THT pad')
            dx,dy,*_=field(pad,'at')[1:];dx,dy=nm(dx),nm(dy)
            result.append(dict(ref=props['Reference'],orig=props['Value'],pin=pad[1],net=field(pad,'net')[2],
                               x=mm(x+c*dx+s*dy),y=mm(y-s*dx+c*dy)))
    return sorted(result,key=lambda p:(p['ref'],p['pin']))

def key(n,l,a,b,w):return n,l,*sorted([tuple(a),tuple(b)]),w

def audit(placement,routed):
    base=parse(Path(placement).read_text());actual=parse(Path(routed).read_text())
    pads=pad_list(base);after=pad_list(actual)
    if len(fields(actual,'footprint'))!=64 or pads!=after or fields(actual,'via'):raise ValueError('placement or vias changed')
    if fields(base,'footprint')!=fields(actual,'footprint'):
        # KiCad may reorder serialized footprints; compare each complete object by reference.
        def refs(r):return {next(x[2] for x in fields(fp,'property') if x[1]=='Reference'):fp for fp in fields(r,'footprint')}
        if refs(base)!=refs(actual):raise ValueError('footprint geometry or metadata changed')
    if fields(base,'gr_line')!=fields(actual,'gr_line'):raise ValueError('outline changed')
    paths=build(pads);expected=set()
    for t in paths:
        for a,b in zip(t['points'],t['points'][1:]):expected.add(key(t['net'],t['layer'],map(nm,a),map(nm,b),nm(WIDTH)))
    nets={x[1]:x[2] for x in fields(actual,'net')}
    got=Counter(key(nets[field(t,'net')[1]],field(t,'layer')[1],map(nm,field(t,'start')[1:]),map(nm,field(t,'end')[1:]),nm(field(t,'width')[1])) for t in fields(actual,'segment'))
    want=Counter({v:1 for v in expected});missing=list((want-got).elements());extra=list((got-want).elements())
    # Exact discrete identity of net/layer/width and at most 1 nm per coordinate. No rounded grouping or count-only acceptance.
    def diff(a,b):
        if a[:2]!=b[:2] or a[4]!=b[4]:return None
        return min(max(abs(x-y) for p,q in zip(a[2:4],end) for x,y in zip(p,q)) for end in (b[2:4],b[2:4][::-1]))
    remaining=extra.copy();deltas=[]
    for a in missing:
        matches=[(diff(a,b),i) for i,b in enumerate(remaining) if diff(a,b) is not None and diff(a,b)<=1]
        if len(matches)!=1:raise ValueError('unmatched or ambiguous segment '+repr(a))
        d,i=matches[0];deltas.append(d);remaining.pop(i)
    if remaining or sum(got.values())!=598 or len(expected)!=598:raise ValueError('track count or unmatched extras')
    return {'components':64,'pads':len(pads),'paths':len(paths),'expected_segments':len(expected),'actual_segments':sum(got.values()),
            'exact_segments':sum((want&got).values()),'coordinate_mismatch_segments':len(missing),
            'max_coordinate_delta_nm':max(deltas,default=0),'within_explicit_1nm_bound':True,'exact':not missing,
            'vias':0,'scope':'partial R2 only; no production acceptance'}

if __name__=='__main__':
    report=audit(*sys.argv[1:3]);print(json.dumps(report,indent=2))
    # Strict exit status. Report-only mode is explicit and never labels nonexact equality PASS.
    sys.exit(int(not report['exact'] and '--report-only' not in sys.argv[3:]))
