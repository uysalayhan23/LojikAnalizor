"""Audit actual KiCad exported netlist: exact component refs and connected pin groups.
A successful CLI export with an empty netlist is a failure.
"""
import csv
import json
import re
import sys
from pathlib import Path
from collections import defaultdict

def parse(text):
    tokens=re.findall(r'"(?:\\.|[^"\\])*"|[^\s()"]+|[()]',text)
    stack=[];root=None
    for t in tokens:
        if t=='(':
            obj=[]
            if stack:stack[-1].append(obj)
            else:root=obj
            stack.append(obj)
        elif t==')':stack.pop()
        else:stack[-1].append(json.loads(t) if t.startswith('"') else t)
    if stack or not root:raise ValueError('malformed netlist')
    return root

def fields(node,key):
    return [v for v in node if isinstance(v,list) and v and v[0]==key]
def field(node,key):
    return fields(node,key)[0]
def audit(rev,pinmap,netlist):
    expected=defaultdict(set);nc=set();refs=set()
    for row in csv.DictReader(Path(pinmap).open()):
        if rev=='R0':ref,pin=row['cad_pin'].rsplit('.',1)
        else:ref,pin=row['cad_ref'],row['cad_pin']
        ep=(ref,pin);refs.add(ref)
        if row['net'].startswith('NC_') or row['net']=='DTR_OPT':nc.add(ep)
        else:expected[row['net']].add(ep)
    obj=parse(Path(netlist).read_text())
    actual_refs={field(c,'ref')[1] for c in fields(field(obj,'components'),'comp')}
    actual=defaultdict(set);unexpected=[]
    for n in fields(field(obj,'nets'),'net'):
        name=field(n,'name')[1].removeprefix('/')
        nodes={(field(x,'ref')[1],field(x,'pin')[1]) for x in fields(n,'node')}
        if name in expected:actual[name].update(nodes)
        elif len(nodes)!=1 or not nodes<=nc:unexpected.append((name,sorted(nodes)))
    missing={k:sorted(v-actual[k]) for k,v in expected.items() if v-actual[k]}
    extra={k:sorted(actual[k]-v) for k,v in expected.items() if actual[k]-v}
    result={'revision':rev,'expected_components':len(refs),'actual_components':len(actual_refs),
            'expected_connected_pins':sum(map(len,expected.values())),
            'actual_named_pins':sum(map(len,actual.values())),
            'missing_refs':sorted(refs-actual_refs),'extra_refs':sorted(actual_refs-refs),
            'missing':missing,'extra':extra,'unexpected_nets':unexpected}
    print(json.dumps(result,indent=2))
    return int(bool(missing or extra or unexpected or refs!=actual_refs))

if __name__=='__main__':sys.exit(audit(*sys.argv[1:]))
