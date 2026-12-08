"""Vector PDF review atlas from the same pinned R19 design. Not a KiCad plot."""
import argparse
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A2,landscape
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from generate_product import exact_design,groups

INK='#152e43';NET='#006c76';MUTED='#536675';PALE='#eaf2f5';WARN='#8f2929'

def render(path):
    b,t=exact_design();g=groups(b);path=Path(path)
    if path.exists():raise FileExistsError(path)
    W,H=landscape(A2);c=canvas.Canvas(str(path),pagesize=(W,H),invariant=1);c.setTitle('LA08 R19 - Net-labelled schematic review atlas');c.setAuthor('LA08 engineering draft')
    def text(x,y,s,size=9,color=INK,bold=False,align='left'):
        c.setFillColor(HexColor(color));c.setFont('Helvetica-Bold' if bold else 'Helvetica',size)
        {'left':c.drawString,'center':c.drawCentredString,'right':c.drawRightString}[align](x*mm,H-y*mm,str(s))
    def line(x,y,X,Y,color=NET,width=.8):
        c.setStrokeColor(HexColor(color));c.setLineWidth(width);c.line(x*mm,H-y*mm,X*mm,H-Y*mm)
    def rect(x,y,w,h,fill=PALE,stroke=INK):
        c.setFillColor(HexColor(fill));c.setStrokeColor(HexColor(stroke));c.setLineWidth(.8);c.rect(x*mm,H-(y+h)*mm,w*mm,h*mm,fill=1,stroke=1)
    def header(title,page):
        text(12,12,'LA08 / R19   |   URUN02',12,NET,True);text(12,21,title,19,INK,True);text(580,13,'ENGINEERING DRAFT / NOT FOR FABRICATION',12,WARN,True,'right');line(12,26,582,26,INK,1.1)
        line(12,398,582,398,INK);text(12,404,'Same net name = same model connection. NC = no connection. Pin/MPN/footprint fit and native ERC open.',9,MUTED);text(580,404,f'{page:02d} / {len(g)+1:02d}',10,INK,True,'right');text(12,410,'Independent review atlas, not a native KiCad export. No PCB or physical acceptance.',9,WARN)
    header('Complete design / sheet index',1)
    for i,(k,v) in enumerate([('References',224),('Logical pins',605),('Connected',581),('NC',24),('Nets',156),('Domains (model)',10)]):
        x=12+i*94;rect(x,35,89,26);text(x+4,43,k,12,MUTED);text(x+4,55,v,22,INK,True)
    for i,(key,title,ps) in enumerate(g,2):
        x=12+((i-2)%3)*190;y=75+((i-2)//3)*43;rect(x,y,183,35,'#f4f8fa');text(x+5,y+9,f'{i:02d}   {key}',12,NET,True);text(x+5,y+18,title,13,INK,True);text(x+5,y+27,f'{len(ps)} references / {sum(len(p["pins"]) for p in ps)} pins',11,MUTED)
    text(12,307,'Design basis: exact R3TR -> R2DTR -> R10 -> R14 -> R15 -> R16 -> R17 -> R18 -> R19 chain.',14,INK,True)
    text(12,320,'R19 changes 32 split-bias resistors only; R18 logic unchanged. R20 remains a separate experiment.',12,MUTED)
    text(12,333,'G1 BLOCKED | G2 OPEN | G3 OPEN | G4 PCB BLOCKED | G7 FABRICATION BLOCKED',13,WARN,True)
    text(12,345,'All net labels and pin identifiers are from the model. No physical pin or insulation rating is implied.',12,MUTED)
    c.showPage()
    for page,(key,title,ps) in enumerate(g,2):
        header(f'{key}  /  {title}',page)
        columns=2 if len(ps)<=16 else 3
        cw=570/columns; used=[34.0]*columns; cards=[]
        for p in ps:
            n=len(p['pins']);h=34 if n==2 else max(34,16+n*4.3)
            col=min(range(columns),key=lambda j:used[j]);cards.append((p,col,h));used[col]+=h+3
        if max(used)>390:raise ValueError('Atlas page overflow')
        ycols=[34.0]*columns
        for p,col,h in cards:
            left=12+col*cw;top=ycols[col];ycols[col]+=h+3;ref=p['ref'];n=len(p['pins']);x=left+cw*.43;y=top+17
            rect(left,top,cw-5,h,'#f8fafb','#c8d9df');text(left+5,top+6,ref,12,INK,True);text(left+cw-10,top+6,p['value'],10.2,INK,False,'right')
            if n==2:
                if ref.startswith('R'):rect(x-5,y-2.5,10,5,'#ffffff')
                elif ref.startswith('C'):
                    for dx in (-1.7,1.7):line(x+dx,y-5,x+dx,y+5,INK,1.1)
                    line(x-5,y,x-1.7,y,INK);line(x+1.7,y,x+5,y,INK)
                elif ref.startswith('D'):
                    line(x-2,y-5,x-2,y+5,INK,1.1);line(x+5,y-5,x-2,y,INK);line(x-2,y,x+5,y+5,INK);line(x+5,y-5,x+5,y+5,INK);line(x-5,y,x-2,y,INK)
                else:rect(x-5,y-3,10,6,'#ffffff')
                for j,(pin,net) in enumerate(p['pins'].items()):
                    a=-1 if j==0 else 1;end=x+a*18;line(x+a*5,y,end,y)
                    text(end+a*1.4,y+1,f'{pin}: {net or "NC"}',10.3,NET,False,'right' if j==0 else 'left')
            else:
                x=left+cw*.30;y=top+12;bh=(n-1)*4.3+5.4;rect(x-12,y-2.7,24,bh,'#ffffff')
                for j,(pin,net) in enumerate(p['pins'].items()):
                    yy=y+j*4.3;text(x+10.2,yy+1,p['names'].get(pin,pin),9,INK,False,'right');line(x+12,yy,x+24,yy)
                    text(x+25.5,yy+1,f'{pin}: {net or "NC"}',10,NET if net else MUTED)
                    if net is None:
                        line(x+22.5,yy-1.4,x+25.5,yy+1.4,WARN);line(x+22.5,yy+1.4,x+25.5,yy-1.4,WARN)
        c.showPage()
    c.save()
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('path');render(p.parse_args().path)
