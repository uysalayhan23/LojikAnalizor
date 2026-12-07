"""Complete net-labelled symbol atlas; not routed conventional KiCad sheets."""
from html import escape
from pathlib import Path
import json,sys
from service_isolation import design

def render(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);blocks=design();logic={p['ref']:p for p in blocks[-1]}
    groups=[(f'field-{i}',f'Saha kanalı {i}',b) for i,b in enumerate(blocks[:8],1)]
    for num,other,name in [(101,102,'A → B'),(102,101,'B → A')]:
        p=[x for x in logic.values() if x['ref'].endswith(str(num)) and not x['ref'].startswith(('JR','RISO','RIDLE','RDIS'))]
        p.extend(logic[k+str(other)] for k in ('JR','RISO','RIDLE'));groups.append((f'uart-{num}',f'UART {name}',p))
    groups.append(('power','Besleme, konektörler ve Pro Mini',[p for p in logic.values() if p['ref'] in ('J9','J10','J11','SW9','C1','C2','U9','RDIS101','RDIS102')]))
    seen=[];report=[]
    for file,title,parts in groups:
        items=[];ys=[100,100]
        def add(s):items.append(s)
        def txt(x,y,s,anchor='middle',size=12,bold=False):add(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{"bold" if bold else "normal"}" fill="#19364a" stroke="none">{escape(str(s))}</text>')
        def line(x,y,X,Y):add(f'<path d="M{x} {y} L{X} {Y}"/>')
        def terminal(x,y,pin,net,side):
            txt(x+(-5 if side=='left' else 5),y-6,f'{pin}  {net or "NC"}', 'end' if side=='left' else 'start',11)
        for p in parts:
            ref=p['ref'];seen.append(ref);pins=p['pins'];col=0 if ys[0]<=ys[1] else 1;x=350+col*700;y=ys[col];n=len(pins);is_bjt=ref.startswith('Q') and n==3
            h=105 if n==2 or is_bjt else 65+max(2,n)*24
            add(f'<rect x="{x-335}" y="{y}" width="670" height="{h-8}" rx="5" stroke="#ccd7df" fill="#f8fafc"/>');txt(x,y+19,ref+'  '+p['value'],size=13,bold=True)
            if n==2:
                Y=y+59;line(x-72,Y,x-26,Y);line(x+26,Y,x+72,Y)
                if ref.startswith('C'):
                    line(x-26,Y,x-5,Y);line(x-5,Y-12,x-5,Y+12);line(x+5,Y-12,x+5,Y+12);line(x+5,Y,x+26,Y)
                    if ref=='C2':txt(x-16,Y-16,'+',size=11)
                elif ref.startswith(('DR','DL')):
                    add(f'<path d="M{x+15} {Y-12} L{x-13} {Y} L{x+15} {Y+12} Z" fill="white"/>');line(x-13,Y-14,x-13,Y+14);line(x-26,Y,x-13,Y);line(x+15,Y,x+26,Y)
                elif ref.startswith('J'):
                    add(f'<circle cx="{x-24}" cy="{Y}" r="3" fill="white"/><circle cx="{x+24}" cy="{Y}" r="3" fill="white"/>')
                    if ref.startswith(('JE','JR')):line(x-21,Y-2,x+15,Y-18)
                else:add(f'<rect x="{x-26}" y="{Y-8}" width="52" height="16" fill="white"/>')
                terminal(x-72,Y,'1',pins['1'],'left');terminal(x+72,Y,'2',pins['2'],'right')
            elif is_bjt:
                Y=y+58;names=p['names'] or {'1':'C','2':'B','3':'E'};m={v:k for k,v in names.items()};pn=p['value'].startswith(('2N5401','2N3906'))
                add(f'<circle cx="{x}" cy="{Y}" r="23" fill="white"/>');line(x-12,Y-13,x-12,Y+13);line(x-72,Y,x-12,Y);line(x-12,Y-7,x+20,Y-26);line(x-12,Y+7,x+20,Y+26);line(x+20,Y-26,x+72,Y-26);line(x+20,Y+26,x+72,Y+26)
                # E branch arrow is inward for PNP, outward for NPN.
                arrow=f'M{x+3} {Y+16} l11 -1 -5 9 Z' if pn else f'M{x+16} {Y+24} l-11 -2 5 -8 Z';add(f'<path d="{arrow}" fill="#19364a"/>')
                for k,xx,yy,side in [('B',x-72,Y,'left'),('C',x+72,Y-26,'right'),('E',x+72,Y+26,'right')]:terminal(xx,yy,k+m[k],pins[m[k]],side)
            else:
                # Functional IC / optocoupler / connector symbols with every physical pin.
                add(f'<rect x="{x-67}" y="{y+30}" width="134" height="{n*24+8}" fill="white"/>')
                for j,(pin,net) in enumerate(pins.items()):
                    Y=y+47+j*24;line(x+67,Y,x+100,Y);terminal(x+100,Y,pin,net,'right');txt(x+61,Y-3,p['names'].get(pin,pin),'end',10)
            ys[col]+=h
        H=max(ys)+55;header=f'<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="{H}" viewBox="0 0 1400 {H}"><rect width="1400" height="{H}" fill="white"/><g font-family="DejaVu Sans,sans-serif" stroke="#19364a" stroke-width="1.5" fill="none">'
        content=header+f'<text x="20" y="30" fill="#19364a" stroke="none" font-size="22" font-weight="bold">LA08-R14 — {escape(title)}</text><text x="20" y="55" fill="#19364a" stroke="none" font-size="12">Aynı net adı = elektriksel bağlantı. NC: bağlanmayacak uç. Fiziksel kabul açık; üretim çizimi değildir.</text>'+''.join(items)+'</g></svg>'
        (out/(file+'.svg')).write_text(content,encoding='utf-8');report.append({'sheet':file,'refs':[p['ref'] for p in parts],'pins':sum(len(p['pins']) for p in parts)})
    expected=[p['ref'] for b in blocks for p in b];assert sorted(seen)==sorted(expected)
    (out/'coverage.json').write_text(json.dumps(report,indent=2)+'\n');(out/'index.html').write_text('<!doctype html><html lang="tr"><meta charset="utf-8"><title>LA08-R14 net etiketli şema atlası</title><style>body{font:16px system-ui;max-width:1400px;margin:20px auto;background:#eef3f6}img{width:100%;background:white}section{margin:24px}</style><h1>LA08-R14 şema atlası</h1><p>11 sayfa; geleneksel iki uçlu eleman ve transistör sembolleri, IC pin blokları. Otomatik güvenlik veya üretim onayı değildir.</p>'+''.join(f'<section><h2>{escape(title)}</h2><img src="{file}.svg" alt="{escape(title)}"></section>' for file,title,_ in groups)+'</html>',encoding='utf-8')
    return report
if __name__=='__main__':render(sys.argv[1])
