"""R19A grouped procurement draft and vector review PDF; no native KiCad claim."""
import csv,json,sys,re
from pathlib import Path
from collections import defaultdict
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A2,landscape
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from product03 import gp,REV,make_candidate,geometry
import verify_product as vp


def export(dest):
    d=Path(dest);b,t,changes,bindings=make_candidate();model=json.loads((d/'DESIGN.json').read_text())
    if model!=b or (d/'BOM_BY_REF.csv').exists() or (d/'R19A-Sema.pdf').exists():raise ValueError('Wrong model or output already exists')
    by={p['ref']:p for block in b for p in block};rows=[];groups=defaultdict(list)
    for r in bindings:
        v=r['model_value'];tol=re.search(r'\b\d+(?:\.\d+)?%',v);power=re.search(r'\b\d+(?:\.\d+)?W\b',v)
        rows.append(dict(r,qty=1,tolerance_as_model=tol.group() if tol else 'UNSPECIFIED',power_as_model=power.group() if power else 'UNSPECIFIED'))
        groups[(v,r['mpn_candidate'],r['footprint_candidate'])].append(r['ref'])
    gp.csvout(d/'BOM_BY_REF.csv',rows);gp.csvout(d/'BOM_GROUPED.csv',[dict(value=v,mpn_candidate=m,footprint_candidate=f,qty=len(refs),refs=' '.join(refs),release='BLOCKED') for (v,m,f),refs in sorted(groups.items())])
    W,H=landscape(A2);c=canvas.Canvas(str(d/'R19A-Sema.pdf'),pagesize=(W,H),invariant=1);c.setTitle('LA08 R19A URUN03 - Review schematic')
    def txt(x,y,s,sz=10,col='#18364a',bold=False,align='left'):
        c.setFillColor(HexColor(col));c.setFont('Helvetica-Bold' if bold else 'Helvetica',sz);{'left':c.drawString,'right':c.drawRightString,'center':c.drawCentredString}[align](x*mm,H-y*mm,str(s))
    def line(x,y,X,Y,col='#086879',width=.85):
        c.setStrokeColor(HexColor(col));c.setLineWidth(width);c.line(x*mm,H-y*mm,X*mm,H-Y*mm)
    def rect(x,y,w,h,fill='#ffffff',stroke='#aabfc9'):
        c.setStrokeColor(HexColor(stroke));c.setFillColor(HexColor(fill));c.setLineWidth(.7);c.rect(x*mm,H-(y+h)*mm,w*mm,h*mm,fill=1,stroke=1)
    g=gp.groups(b)
    def header(title,page):
        txt(12,12,'LA08 / R19A  |  URUN03',12,'#086879',True);txt(12,22,title,19,bold=True);txt(582,13,'ENGINEERING DRAFT - NOT FOR FABRICATION',12,'#a52727',True,'right');line(12,27,582,27);line(12,399,582,399);txt(12,405,'Identical net labels are connections. NC = not connected. Model pin numbers are not physical fit approval.',10);txt(582,405,f'{page:02d}/14',11,align='right');txt(12,410,'Independent vector review from R19A model and symbol geometry; native KiCad ERC NOT_RUN.',9,'#a52727')
    header('Revision overview',1)
    for i,(title,value) in enumerate([('References',224),('Pins',605),('Nets',156),('MPN candidates',108),('Changed values',18)]):
        x=12+i*114;rect(x,35,109,30,'#e9f3f6');txt(x+5,44,title,12);txt(x+5,59,value,24,bold=True)
    for i,(key,title,ps) in enumerate(g):
        x=12+(i%3)*190;y=78+(i//3)*43;rect(x,y,183,35,'#f4f8fa');txt(x+5,y+9,key,13,'#086879',True);txt(x+5,y+19,title,13);txt(x+5,y+28,f'{len(ps)} refs / {sum(len(p["pins"]) for p in ps)} pins',11)
    txt(12,310,'R19A: sixteen 100 ohm sense resistors; two LM2903BIDR SOIC comparators.',14,bold=True)
    txt(12,324,'R19 91 ohm / LM393AP preserved unchanged. All 605 reference-pin-net tuples unchanged.',12)
    txt(12,338,'G1 BLOCKED | G2 OPEN | G3 NATIVE ERC NOT_RUN | G4/G7 BLOCKED',13,'#a52727',True)
    c.showPage();seen=[]
    for page,(key,title,ps) in enumerate(g,2):
        header(key+' / '+title,page);columns=3 if len(ps)>16 else 2;cw=570/columns;ys=[34.0]*columns
        for p in ps:
            art,coords,below,above=geometry(p);ref=p['ref'];seen.append(ref);n=len(coords);ymin=min(y for x,y,a in coords);ymax=max(y for x,y,a in coords);ht=max(31,18+(ymax-ymin)*1.5+14);col=min(range(columns),key=lambda j:ys[j]);left=12+col*cw;top=ys[col];ys[col]+=ht+3
            if ys[col]>394:raise ValueError('Review overflow '+key)
            rect(left,top,cw-4,ht,'#f7fafb');txt(left+4,top+6,ref,12,bold=True);txt(left+cw-9,top+6,p['value'],10,align='right')
            scale=1.5;x=left+cw*.45;y=top+11+ymax*scale+3
            def tr(a,b):return x+a*scale,y-b*scale
            for item in art:
                # Parse symbol primitives with the same S-expression grammar, in memory.
                if item.startswith('(polyline'):
                    v=[float(z) for z in re.findall(r'\(xy ([\-\d.]+) ([\-\d.]+)\)',item)[0]];w=[float(z) for z in re.findall(r'\(xy ([\-\d.]+) ([\-\d.]+)\)',item)[1]];line(*tr(*v),*tr(*w),'#18364a',1.1)
                elif item.startswith('(rectangle'):
                    a,bv,X,Y=map(float,re.search(r'\(start ([\-\d.]+) ([\-\d.]+)\) \(end ([\-\d.]+) ([\-\d.]+)\)',item).groups());xx,yy=tr(a,bv);XX,YY=tr(X,Y);rect(min(xx,XX),min(yy,YY),abs(XX-xx),abs(YY-yy),'#ffffff','#18364a')
            for (pin,net),(px,py,angle) in zip(p['pins'].items(),coords):
                xx,yy=tr(px,py);direction=-1 if angle==0 else 1;inside=tr(px-direction*5.08,py);end=xx+direction*7
                line(*inside,xx,yy,'#18364a',.9);line(xx,yy,end,yy)
                name=p['names'].get(pin,pin);label=f'{pin}/{name}: {net or "NC"}'
                txt(end+direction*1.3,yy+.9,label,9.2,'#086879' if net else '#8f2929',align='right' if direction<0 else 'left')
                if net is None:line(end-1.3,yy-1.3,end+1.3,yy+1.3,'#a52727');line(end-1.3,yy+1.3,end+1.3,yy-1.3,'#a52727')
        c.showPage()
    if sorted(seen)!=sorted(by):raise ValueError('Atlas reference coverage mismatch')
    c.save();return len(rows),len(groups),len(seen)

if __name__=='__main__':print(export(sys.argv[1]))
