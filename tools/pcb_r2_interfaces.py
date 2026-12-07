"""Add physical interface candidates to verified subset; never release fabrication."""
import csv,json,sys
from pathlib import Path
from collections import defaultdict,Counter
import pcbnew as p
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'hardware/R2/physical'
source,out=map(Path,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True)
rows=list(csv.DictReader((SRC/'PHYSICAL_PAD_MAP.csv').open()))
physical=[r for r in rows if r['physical_pad']]
active=[r for r in physical if r['net']]
assert len(physical)==216 and len(active)==203
groups=defaultdict(list)
for r in physical:groups[r['cad_ref']].append(r)
assert len(groups)==80
board=p.LoadBoard(str(source))
def pt(x,y):return p.VECTOR2I(round(float(x)*1000000),round(float(y)*1000000))
def trackkey(t):
    return (t.GetNetname(),t.GetLayer(),t.GetWidth(),*sorted(((t.GetStart().x,t.GetStart().y),(t.GetEnd().x,t.GetEnd().y))))
old=Counter(trackkey(t) for t in board.GetTracks())
assert len(old)==598 and sum(old.values())==598
existing={f.GetReference():f for f in board.GetFootprints()};assert len(existing)==64
nets={a.GetNetname():a.GetNetCode() for f in existing.values() for a in f.Pads()}
def setnet(pad,name):
    if not name:pad.SetNetCode(0);return
    if name not in nets:
        n=p.NETINFO_ITEM(board,name);board.Add(n);nets[name]=n.GetNetCode()
    pad.SetNetCode(nets[name])
for ref,rs in groups.items():
    if ref in existing:
        assert all(r['status']=='PRESERVE' for r in rs)
        assert {a.GetNumber():a.GetNetname() for a in existing[ref].Pads()}=={r['physical_pad']:r['net'] for r in rs}
        continue
    r=rs[0];lib,name=r['footprint'].split(':',1)
    directory=SRC/'LA08.pretty' if lib=='LA08' else Path('/usr/share/kicad/footprints')/(lib+'.pretty')
    fp=p.FootprintLoad(str(directory),name)
    if fp is None:raise RuntimeError('Footprint missing '+r['footprint'])
    pads={a.GetNumber():a for a in fp.Pads()}
    if set(pads)!={a['physical_pad'] for a in rs} or len(pads)!=len(list(fp.Pads())):raise ValueError('pad mismatch '+ref)
    fp.SetReference(ref);fp.SetValue(r['original_ref'])
    fp.SetOrientationDegrees(float(r['angle']))
    center=p.VECTOR2I(round(sum(a.GetPosition().x for a in pads.values())/len(pads)),round(sum(a.GetPosition().y for a in pads.values())/len(pads)))
    fp.SetPosition(fp.GetPosition()+pt(r['x_mm'],r['y_mm'])-center)
    board.Add(fp)
    for row in rs:setnet(pads[row['physical_pad']],row['net'])
    existing[ref]=fp
for shape in list(board.GetDrawings()):
    if shape.GetLayer()==p.Edge_Cuts:board.Remove(shape)
for a,b in [((0,-4),(158,-4)),((158,-4),(158,104)),((158,104),(0,104)),((0,104),(0,-4))]:
    e=p.PCB_SHAPE();e.SetShape(p.SHAPE_T_SEGMENT);e.SetStart(pt(*a));e.SetEnd(pt(*b));e.SetLayer(p.Edge_Cuts);e.SetWidth(50000);board.Add(e)
lookup={(f.GetValue(),pad.GetNumber()):pad for f in existing.values() for pad in f.Pads()}
def track(a,b,layer,net,via):
    assert a.GetNetname()==b.GetNetname()==net
    points=[a.GetPosition(),*(pt(*v) for v in via),b.GetPosition()]
    for x,y in zip(points,points[1:]):
        if x==y:continue
        t=p.PCB_TRACK(board);t.SetStart(x);t.SetEnd(y);t.SetWidth(250000);t.SetLayer(layer);t.SetNetCode(a.GetNetCode());board.Add(t)
for i in range(1,9):
    dx=19*(i-1)
    # Field terminal extension only. Separate copper layers, no ground sharing.
    track(lookup[f'J{i}','1'],lookup[f'D{i}R','2'],p.F_Cu,f'F{i}_IN',[(9.46+dx,8),(17.08+dx,8)])
    track(lookup[f'J{i}','2'],lookup[f'R{i}S','2'],p.B_Cu,f'F{i}_RET',[(19.5+dx,3),(19.5+dx,24.19)])
file=out/'R2-physical-interfaces-DRAFT.kicad_pcb'
p.SaveBoard(str(file),board);b=p.LoadBoard(str(file))
actual={f.GetReference():{pad.GetNumber():pad.GetNetname() for pad in f.Pads()} for f in b.GetFootprints()}
expected={ref:{r['physical_pad']:r['net'] for r in rs} for ref,rs in groups.items()}
new=Counter(trackkey(t) for t in b.GetTracks())
report={'components':len(actual),'pads':sum(map(len,actual.values())),'connected_pads':sum(bool(n) for ps in actual.values() for n in ps.values()),'mapping_exact':actual==expected,'original_tracks_preserved':not bool(old-new),'original_segments':sum(old.values()),'new_segments':sum((new-old).values()),'field_routes':16,'board_mm':[158,108],'full_logic_routing':'OPEN','fabrication':'BLOCKED'}
(out/'physical-audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
sys.exit(int(not(report['mapping_exact'] and report['original_tracks_preserved'] and report['components']==80 and report['pads']==216 and report['connected_pads']==203)))
