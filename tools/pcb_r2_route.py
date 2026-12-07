"""Add actual copper tracks to the verified R2 partial placement, not a full PCB."""
import json
import sys
from pathlib import Path
from collections import Counter
import pcbnew as p
from route_template import build, WIDTH

src=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
board=p.LoadBoard(str(src))
def extract(b):
    return sorted([dict(ref=f.GetReference(),orig=f.GetValue(),pin=a.GetNumber(),net=a.GetNetname(),
                        x=round(p.ToMM(a.GetPosition().x),6),y=round(p.ToMM(a.GetPosition().y),6))
                   for f in b.GetFootprints() for a in f.Pads()],key=lambda v:(v['ref'],v['pin']))
pads=extract(board)
if len(list(board.GetFootprints()))!=64 or len(list(board.GetTracks())):raise ValueError('Unexpected initial board')
paths=build(pads)
nets={a.GetNetname():a.GetNetCode() for f in board.GetFootprints() for a in f.Pads()}
layers={'F.Cu':p.F_Cu,'B.Cu':p.B_Cu}
def pt(x,y):return p.VECTOR2I(round(x*1000000),round(y*1000000))
def point(v):return (v.x,v.y)
def key(n,l,a,b,w):return (n,l,*sorted([tuple(a),tuple(b)]),w)
want=set()
for r in paths:
    for a,b in zip(r['points'],r['points'][1:]):
        k=key(r['net'],r['layer'],point(pt(*a)),point(pt(*b)),round(WIDTH*1000000))
        if k in want:continue
        want.add(k)
        t=p.PCB_TRACK(board);t.SetStart(pt(*a));t.SetEnd(pt(*b));t.SetWidth(round(WIDTH*1000000))
        t.SetLayer(layers[r['layer']]);t.SetNetCode(nets[r['net']]);board.Add(t)
path=out/'R2-routed-subset-DRAFT.kicad_pcb'
p.SaveBoard(str(path),board)
readback=p.LoadBoard(str(path))
names={v:k for k,v in layers.items()}
actual=Counter(key(t.GetNetname(),names[t.GetLayer()],point(t.GetStart()),point(t.GetEnd()),t.GetWidth()) for t in readback.GetTracks())
result={'scope':'64 of 80 components only; 16 omitted; not fabrication approved','paths':len(paths),
        'segments':len(want),'readback_track_exact':actual==Counter({k:1 for k in want}),
        'readback_pad_exact':extract(readback)==pads,'board_mm':[158,66],'vias':0,
        'omitted_components':16,'full_board_drc':'BLOCKED'}
(out/'route-audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
sys.exit(int(not(result['paths']==102 and result['segments']==598 and result['readback_track_exact'] and result['readback_pad_exact'])))
