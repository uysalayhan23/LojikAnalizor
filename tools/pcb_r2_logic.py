"""Apply verified logic-only routing plan, preserving the 646 existing copper segments.
Real pcbnew readback required. No fabrication approval."""
import json,sys,csv
from pathlib import Path
from collections import Counter
from decimal import Decimal
import pcbnew as p
ROOT=Path(__file__).resolve().parents[1]
physical=ROOT/'hardware/R2/physical'
source,out=map(Path,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True)
board=p.LoadBoard(str(source))
def pos(v):return (v.x,v.y)
def pt(v):return p.VECTOR2I(*v)
def nm(x):return int(Decimal(x)*1000000)
def coord(s):return tuple(nm(x) for x in s.split(','))
def pads(b):
    return {(f.GetReference(),a.GetNumber()):(a.GetNetname(),pos(a.GetPosition()),pos(a.GetSize()),a.GetDrillSize().x,a.GetDrillSize().y) for f in b.GetFootprints() for a in f.Pads()}
def trackkey(t):
    return (t.GetNetname(),t.GetLayer(),t.GetWidth(),*sorted((pos(t.GetStart()),pos(t.GetEnd()))))
def viakey(t):return (t.GetNetname(),pos(t.GetPosition()),t.GetWidth(),t.GetDrillValue())
def snapshot(b):
    t,v=Counter(),Counter()
    for item in b.GetTracks():
        if isinstance(item,p.PCB_VIA):v[viakey(item)]+=1
        else:t[trackkey(item)]+=1
    return t,v
original=pads(board);old,oldv=snapshot(board)
assert len(list(board.GetFootprints()))==80 and len(original)==216 and sum(old.values())==646 and not oldv
rows=list(csv.DictReader((physical/'PHYSICAL_PAD_MAP.csv').open()))
expected={(r['cad_ref'],r['physical_pad']):r['net'] for r in rows if r['physical_pad']}
assert {k:v[0] for k,v in original.items()}==expected
nets={a.GetNetname():a.GetNetCode() for f in board.GetFootprints() for a in f.Pads() if a.GetNetname()}
layers={'F.Cu':p.F_Cu,'B.Cu':p.B_Cu};allowed={'GND_L','+5V_L','USB_5V','EXT_5V','UART_RX','UART_TX'}|{'SIG'+str(i) for i in range(1,9)}
want=old.copy();wantv=Counter()
for line in (physical/'LOGIC_ROUTES.txt').read_text().splitlines():
    if not line.strip():continue
    n,l,*points=line.split()
    if n=='VIA':
        n=l;assert n in allowed and len(points)==1
        a=coord(points[0]);assert 1500000<=a[0]<=156500000 and 49500000<=a[1]<=102500000
        v=p.PCB_VIA(board);v.SetViaType(p.VIATYPE_THROUGH);v.SetPosition(pt(a));v.SetWidth(700000);v.SetDrill(300000);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNetCode(nets[n]);board.Add(v);wantv[(n,a,700000,300000)]+=1
    else:
        assert n in allowed and l in layers and len(points)>=2
        points=list(map(coord,points))
        assert all(1500000<=x<=156500000 and 49500000<=y<=102500000 for x,y in points)
        for a,b in zip(points,points[1:]):
            assert a!=b
            k=(n,layers[l],250000,*sorted((a,b)));assert k not in want
            t=p.PCB_TRACK(board);t.SetStart(pt(a));t.SetEnd(pt(b));t.SetWidth(250000);t.SetLayer(layers[l]);t.SetNetCode(nets[n]);board.Add(t);want[k]+=1
assert sum(want.values())==884 and sum(wantv.values())==8
file=out/'R2-full-routing-DRAFT.kicad_pcb';p.SaveBoard(str(file),board);reloaded=p.LoadBoard(str(file))
got,gotv=snapshot(reloaded)
report={'components':len(list(reloaded.GetFootprints())),'pads':len(pads(reloaded)),'connected_pads':sum(bool(v[0]) for v in pads(reloaded).values()),'pad_exact':pads(reloaded)==original,'old_tracks_exact':not bool(old-got),'segments':sum(got.values()),'new_segments':sum((got-old).values()),'vias':sum(gotv.values()),'track_exact':got==want,'via_exact':gotv==wantv,'fabrication':'BLOCKED'}
(out/'logic-audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
sys.exit(int(not(report['pad_exact'] and report['old_tracks_exact'] and report['track_exact'] and report['via_exact'] and report['components']==80 and report['pads']==216 and report['connected_pads']==203)))
