"""Net-labelled conventional drawing of the added R13 monostable and fixed divider pairs."""
from pathlib import Path
from html import escape
import sys
from fixed_rearm import design

def render(path):
    parts={p['ref']:p for b in design() for p in b};items=[];seen=set()
    def add(s):items.append(s)
    def text(x,y,s,anchor='middle',size=12,bold=False):add(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{"bold" if bold else "normal"}" stroke="none" fill="#19364a">{escape(str(s))}</text>')
    def line(x,y,X,Y):add(f'<path d="M{x} {y} L{X} {Y}"/>')
    def panel(x,y,w,h,title):
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#f8fafc" stroke="#c3cdd4"/>');text(x+14,y+25,title,'start',16,True)
    def port(x,y,n,side):text(x+(-8 if side=='left' else 8),y-5,n or 'NC','end' if side=='left' else 'start',11)
    def two(ref,x,y,cap=False):
        p=parts[ref];seen.add(ref);text(x,y-20,ref+' '+p['value'],size=12,bold=True)
        line(x-65,y,x-23,y);line(x+23,y,x+65,y)
        if cap:
            line(x-23,y,x-5,y);line(x-5,y-10,x-5,y+10);line(x+5,y-10,x+5,y+10);line(x+5,y,x+23,y)
        else:add(f'<rect x="{x-23}" y="{y-7}" width="46" height="14" fill="white"/>')
        port(x-65,y,p['pins']['1'],'left');port(x+65,y,p['pins']['2'],'right')
    def transistor(ref,x,y):
        p=parts[ref];seen.add(ref);text(x,y-34,ref+' '+p['value'],size=12,bold=True)
        add(f'<circle cx="{x}" cy="{y}" r="20" fill="white"/>');line(x-9,y-12,x-9,y+12);line(x-65,y,x-9,y);line(x-9,y-7,x+15,y-22);line(x-9,y+7,x+15,y+22);line(x+15,y-22,x+65,y-22);line(x+15,y+22,x+65,y+22)
        add(f'<path d="M{x+15} {y+22} l-10 -3 l5 -7 Z" fill="#19364a"/>');port(x-65,y,p['pins']['2'],'left');port(x+65,y-22,p['pins']['1'],'right');port(x+65,y+22,p['pins']['3'],'right');text(x-22,y-6,'2',size=10);text(x+24,y-26,'1',size=10);text(x+24,y+35,'3',size=10)
    add('<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="950" viewBox="0 0 1240 950"><rect width="1240" height="950" fill="white"/><g font-family="DejaVu Sans,sans-serif" fill="none" stroke="#19364a" stroke-width="1.5" stroke-linejoin="round">')
    text(22,30,'LA08 R13 — sabit direnç ve yeniden izin alt devresi','start',22,True)
    text(22,53,'UART A tarafı: 101 numaralı parçalar. B tarafı aynı topoloji, ayrı +5V_L / GND_L. Aynı net adı = bağlantı.','start',12)
    panel(20,75,590,275,'1. Sabit direnç çiftleri — nominal örnek')
    for ref,y in [('RLT101',155),('RLS101',215),('RHB101',275),('RHS101',335)]:two(ref,315,y)
    panel(630,75,590,275,'2. HC123 tetikleme ve zamanlama')
    p=parts['UI101'];seen.add('UI101');x=925;y=145;text(x,y-22,'UI101 (74HCT14) pin 13 → 12',bold=True);line(x-65,y,x-23,y);add(f'<path d="M{x-23} {y-15} L{x+19} {y} L{x-23} {y+15} Z" fill="white"/><circle cx="{x+24}" cy="{y}" r="5" fill="white"/>');line(x+29,y,x+65,y);port(x-65,y,p['pins']['13'],'left');port(x+65,y,p['pins']['12'],'right')
    two('RMO101',925,210);two('CMO101',925,270,True);two('CMB101',925,330,True)
    panel(20,370,590,480,'3. UMO101 — CD74HC123E DIP-16')
    p=parts['UMO101'];seen.add('UMO101');add('<rect x="220" y="425" width="190" height="375" rx="5" fill="white"/>');text(315,448,'74HC123',bold=True)
    for i in range(1,9):
        y=478+(i-1)*42
        for j,x,side in [(i,220,'left'),(17-i,410,'right')]:
            n=p['pins'][str(j)];name=p['names'][str(j)];X=x+(-34 if side=='left' else 34);line(x,y,X,y);port(X,y,n,side);text(x+(-5 if side=='right' else 5),y-5,f'{j} {name}', 'end' if side=='right' else 'start',10)
    panel(630,370,590,480,'4. Dodatkowe ścieżki inhibit — BC547')
    # Keep labels in Turkish; collector paths parallel to R12 QD/QF.
    for ref,y in [('RMDB101',451),('RMDE101',510),('RMFB101',665),('RMFE101',724)]:two(ref,925,y)
    transistor('QMD101',925,580);transistor('QMF101',925,794)
    text(22,881,'DİKKAT: Koşullu tasarım adayı. Gerçek tetikleme, besleme çökmesi, zamanlama ve direnç arızası kabulü açık.','start',13,True)
    text(22,903,'Bu çizim sadece R13 değişikliklerini gösterir; R12 kalan devreleri, PC817 ve sekiz saha kanalı tam KiCad taslağındadır.','start',12)
    add('</g></svg>');expected={'RLT101','RLS101','RHB101','RHS101','UI101','RMO101','CMO101','CMB101','UMO101','RMDB101','RMDE101','RMFB101','RMFE101','QMD101','QMF101'};assert seen==expected
    Path(path).write_text('\n'.join(items).replace('Dodatkowe ścieżki inhibit','Ek doğrudan izin kesme yolları')+'\n',encoding='utf-8')
if __name__=='__main__':render(sys.argv[1])
