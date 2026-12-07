"""Real KiCad footprint placement subset, no routing or fabrication release.
Only existing R2 footprint candidates: exclude all unknown terminals/module/switch/caps/testpoints.
"""
import csv
import json
from collections import defaultdict
from pathlib import Path
import sys
import pcbnew as p

root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
rows=list(csv.DictReader((root/'PIN_MAP.csv').open()))
groups=defaultdict(list)
for r in rows:groups[r['cad_ref']].append(r)
board=p.BOARD()
board.SetCopperLayerCount(2)
def pt(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
for a,b in [((0,0),(158,0)),((158,0),(158,66)),((158,66),(0,66)),((0,66),(0,0))]:
    e=p.PCB_SHAPE();e.SetShape(p.SHAPE_T_SEGMENT);e.SetStart(pt(*a));e.SetEnd(pt(*b));e.SetLayer(p.Edge_Cuts);e.SetWidth(p.FromMM(.05));board.Add(e)
nets={}
included={};omitted=[];errors=[]
for ref,rs in groups.items():
    orig=rs[0]['original_ref'];candidate=rs[0]['footprint_candidate']
    if not candidate:
        omitted.append({'ref':ref,'original':orig,'reason':'no exact physical footprint candidate'})
        continue
    lib,name=candidate.split(':',1)
    libdir=Path('/usr/share/kicad/footprints')/(lib+'.pretty')
    fp=p.FootprintLoad(str(libdir),name)
    if fp is None:errors.append({'ref':ref,'reason':'footprint not found','id':candidate});continue
    pads={pad.GetNumber():pad for pad in fp.Pads()}
    expected={r['cad_pin'] for r in rs}
    if set(pads)!=expected or len(list(fp.Pads()))!=len(expected):
        errors.append({'ref':ref,'reason':'pad mismatch','expected':sorted(expected),'actual':sorted(pads)});continue
    import re
    m=re.fullmatch(r'([A-Z]+)([1-8])([A-Z]*)',orig)
    if not m:errors.append({'ref':ref,'reason':'unhandled placement'});continue
    kind,ch,suffix=m.groups();x=12+19*(int(ch)-1)
    pos={('D','R'):(0,12,0),('D','L'):(0,19,0),('R','B'):(-4,28,90),('R','S'):(4,28,90),('Q','P'):(-4,37,0),('Q','S'):(4,37,0),('U',''):(0,46,90),('R','P'):(0,57,0)}
    dx,y,ang=pos[kind,suffix]
    fp.SetReference(ref);fp.SetValue(orig)
    fp.SetOrientationDegrees(ang)
    if kind=='U':
        def cy(numbers):return sum(pads[n].GetPosition().y for n in numbers)/len(numbers)
        if cy(('1','2'))>cy(('3','4')):fp.SetOrientationDegrees(-90)
        assert cy(('1','2'))<cy(('3','4'))
    # Center using real pad coordinates rather than arbitrary footprint origin.
    pp=list(fp.Pads());center=p.VECTOR2I(round(sum(a.GetPosition().x for a in pp)/len(pp)),round(sum(a.GetPosition().y for a in pp)/len(pp)))
    fp.SetPosition(fp.GetPosition()+pt(x+dx,y)-center)
    board.Add(fp)
    for r in rs:
        net=r['net']
        if net not in nets:
            n=p.NETINFO_ITEM(board,net);board.Add(n);nets[net]=n
        pads[r['cad_pin']].SetNet(nets[net])
    included[ref]={r['cad_pin']:r['net'] for r in rs}
boardfile=out/'R2-placement-only.kicad_pcb'
p.SaveBoard(str(boardfile),board)
reread=p.LoadBoard(str(boardfile))
actual={f.GetReference():{pad.GetNumber():pad.GetNetname() for pad in f.Pads()} for f in reread.GetFootprints()}
result={'scope':'placement only, NO routing, NO production approval','board_mm':[158,66],
        'included_components':len(included),'included_pads':sum(map(len,included.values())),
        'omitted':omitted,'errors':errors,'readback_exact':actual==included,
        'tracks':len(list(reread.GetTracks()))}
(out/'placement-audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
sys.exit(int(bool(errors or actual!=included or len(included)!=64 or result['tracks']!=0)))
