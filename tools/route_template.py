"""Provisional routing of the 64-component R2 placement subset. Not a complete PCB."""
from collections import defaultdict
import math
WIDTH=.25
# Coordinates in mm for channel 1. Repeat only if actual pad centres match.
TEMPLATE=[
('BASE','F.Cu','Q1P','2','Q1S','3',[(8,37),(8,36),(8.25,36),(8.25,35.75),(17,35.75),(17,36),(17.25,36),(17.25,37),(17.27,37)]),
('BASE','F.Cu','Q1P','2','R1B','2',[(8,37),(8,33.25),(6.75,33.25),(6.75,33),(6.5,33),(6.5,24.25),(8,24.25),(8,24.19)]),
('SENSE','B.Cu','R1S','1','Q1S','2',[(16,31.81),(16,37)]),
('SENSE','F.Cu','Q1S','2','Q1P','1',[(16,37),(16,38),(15.75,38),(15.75,38.25),(6.75,38.25),(6.75,37),(6.73,37)]),
('LED_K','B.Cu','D1L','2','Q1P','3',[(15.81,19),(9.5,19),(9.5,33),(9.25,33),(9.25,37),(9.27,37)]),
('LED_K','B.Cu','Q1P','3','U1','2',[(9.27,37),(9.25,37),(9.25,42.25),(10.75,42.25),(10.73,42.19)]),
('RECT','F.Cu','D1L','1','D1R','1',[(8.19,19),(7,19),(7,12),(6.92,12)]),
('RECT','F.Cu','D1L','1','R1B','1',[(8.19,19),(8.25,19),(8.25,22.75),(9.25,22.75),(9.25,23),(9.5,23),(9.5,25.25),(9.25,25.25),(9.25,25.5),(8,25.5),(8,31.81)]),
('RECT','B.Cu','R1B','1','U1','1',[(8,31.81),(8,35.75),(5.75,35.75),(5.75,36),(5.5,36),(5.5,42.25),(8.5,42.25),(8.5,42.75),(8.75,42.75),(8.75,43),(9.25,43),(9.25,43.25),(9.5,43.25),(9.5,43.5),(12,43.5),(12,43.25),(12.25,43.25),(12.25,42.25),(13.25,42.25),(13.27,42.19)]),
('RET','B.Cu','R1S','2','Q1S','1',[(16,24.19),(16,24.25),(14.75,24.25),(14.75,30.75),(14.5,30.75),(14.5,37),(14.73,37)]),
]
def build(pads):
    if len(pads)!=160:raise ValueError('Expected 160 pads from exact placement candidate')
    lookup={(p['orig'],p['pin']):p for p in pads};out=[]
    if len(lookup)!=160:raise ValueError('Duplicate logical pad')
    def add(net,layer,a,b,pts):
        p,q=lookup[a],lookup[b]
        if p['net']!=net or q['net']!=net:raise ValueError('Net mismatch')
        if any(math.dist((o['x'],o['y']),v)>.00001 for o,v in [(p,pts[0]),(q,pts[-1])]):raise ValueError('Placement changed')
        if any(x==y for x,y in zip(pts,pts[1:])):raise ValueError('Zero-length segment')
        out.append(dict(net=net,layer=layer,a=[p['ref'],p['pin']],b=[q['ref'],q['pin']],points=pts))
    for ch in range(1,9):
        dx=19*(ch-1)
        for net,layer,a,ap,b,bp,pts in TEMPLATE:
            add(f'F{ch}_{net}',layer,(a.replace('1',str(ch)),ap),(b.replace('1',str(ch)),bp),[(round(x+dx,6),y) for x,y in pts])
        add(f'SIG{ch}','F.Cu',(f'R{ch}P','2'),(f'U{ch}','4'),[(round(x+dx,6),y) for x,y in [(15.81,57),(13.25,57),(13.25,49.75),(13.27,49.81)]])
    for ch in range(1,8):
        dx=19*(ch-1)
        for net,ref,pin,x,y,rail in [('GND_L','U{}','3',10.73,49.81,51.5),('+5V_L','R{}P','1',8.19,57,59)]:
            add(net,'B.Cu',(ref.format(ch),pin),(ref.format(ch+1),pin),[(round(x+dx,6),y),(round(x+dx,6),rail),(round(x+dx+19,6),rail),(round(x+dx+19,6),y)])
    groups=defaultdict(set)
    for p in pads:groups[p['net']].add((p['ref'],p['pin']))
    for n,ps in groups.items():
        edges=[(tuple(t['a']),tuple(t['b'])) for t in out if t['net']==n]
        seen={next(iter(ps))}
        for _ in ps:
            for a,b in edges:
                if a in seen or b in seen:seen.update([a,b])
        if seen!=ps or len(edges)!=len(ps)-1:raise ValueError('Incomplete routing tree '+n)
    return out
