"""Separate R5 board mounting candidate. Local geometry only; actual DRC pending."""
import hashlib,json,math,sys,uuid
from pathlib import Path
from shapely.geometry import Point,LineString,box
from shapely.affinity import rotate,translate
from power_optimize import parse,fields,field,xy
HOLES=((22,0),(136,0),(6,98),(152,98))
SOURCE='f0ece0fe72dc6eec3dd670643f52e7bd8ea9ff36d0a44228f5b0ebe9f4f0e319'
def build(src):
    assert hashlib.sha256(src.encode()).hexdigest()==SOURCE
    root=parse(src);obstacles=[]
    for f in fields(root,'footprint'):
        x,y,*a=map(float,field(f,'at')[1:]);ang=a[0] if a else 0
        def tr(g):return translate(rotate(g,-ang,origin=(0,0)),x,y)
        for p in fields(f,'pad'):
            px,py,*_=map(float,field(p,'at')[1:]);w,h=xy(p,'size');obstacles.append(tr(Point(px,py).buffer(math.hypot(w,h)/2)))
        bounds=[]
        for z in f:
            if not isinstance(z,list) or not z or not z[0].startswith('fp_'):continue
            l=fields(z,'layer')
            if not l or not l[0][1].endswith('CrtYd'):continue
            if z[0] in ('fp_rect','fp_line'):bounds.extend([xy(z,'start'),xy(z,'end')])
            elif z[0]=='fp_circle':
                cx,cy=xy(z,'center');r=math.dist((cx,cy),xy(z,'end'));bounds.extend([(cx-r,cy-r),(cx+r,cy+r)])
            else:raise ValueError('unhandled courtyard')
        assert bounds
        obstacles.append(tr(box(min(x for x,y in bounds),min(y for x,y in bounds),max(x for x,y in bounds),max(y for x,y in bounds))))
    for z in fields(root,'segment'):obstacles.append(LineString([xy(z,'start'),xy(z,'end')]).buffer(float(field(z,'width')[1])/2))
    for z in fields(root,'via'):obstacles.append(Point(xy(z,'at')).buffer(float(field(z,'size')[1])/2))
    report=[];add=[]
    for i,(x,y) in enumerate(HOLES,1):
        d=min(Point(x,y).distance(o) for o in obstacles);edge=min(x,158-x,y+4,104-y)
        assert d>=3.1 and edge>=3.5,(x,y,d,edge)
        report.append(dict(ref=f'H{i}',pcb_xy=[x,y],case_xy=[x+11,y+15],obstacle_center_clearance_mm=d,edge_center_clearance_mm=edge,drill_mm=3.2,boss_diameter_mm=5.6))
        u=lambda suffix:uuid.uuid5(uuid.NAMESPACE_URL,f'LA08-R6-mount-{i}-{suffix}')
        add.append(f'''\t(footprint "LA08:Mount_NPTH_3.2" (layer "F.Cu") (at {x} {y}) (uuid "{u('fp')}") (attr board_only exclude_from_pos_files exclude_from_bom)
\t\t(property "Reference" "H{i}" (at 0 3.5 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
\t\t(property "Value" "NPTH 3.2" (at 0 0 0) (layer "F.Fab") (hide yes) (effects (font (size 1 1) (thickness 0.15))))
\t\t(fp_circle (center 0 0) (end 3 0) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd") (uuid "{u('courtyard')}"))
\t\t(pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask") (uuid "{u('pad')}"))
\t)''')
    at=src.rfind('\n)');assert at>0
    dst=src[:at]+'\n'+'\n'.join(add)+src[at:];after=parse(dst)
    extra=fields(after,'footprint')[-4:]
    assert len(fields(root,'footprint'))==80 and len(fields(after,'footprint'))==84
    for obj in extra:after.remove(obj)
    assert after==root
    return dst,dict(scope='four new NPTH mounting holes; original copper and all objects preserved; DRC pending',holes=report,old_segments=884,old_vias=8,physical_fit=False)
if __name__=='__main__':
    src,out=map(Path,sys.argv[1:3]);dst,r=build(src.read_text());out.mkdir(parents=True,exist_ok=True);(out/'R2-R6-mount-DRAFT.kicad_pcb').write_text(dst);(out/'mount-audit.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
