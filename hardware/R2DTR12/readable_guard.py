"""Readable net-labelled conventional-symbol drawing of the R12 delay subcircuit only."""
from pathlib import Path
from html import escape
import sys
from dynamic_guard import design

def render(path):
    parts={p['ref']:p for block in design() for p in block}
    items=[]
    def raw(s):items.append(s)
    def line(x1,y1,x2,y2):raw(f'<path d="M{x1} {y1} L{x2} {y2}"/>')
    def label(x,y,t,anchor='middle',size=13,colour='#163349',weight='normal'):
        raw(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{colour}" stroke="none" font-weight="{weight}">{escape(str(t))}</text>')
    def pin(x,y,net,side):label(x+(-8 if side=='left' else 8),y-5,net,'end' if side=='left' else 'start',12)
    def panel(x,y,w,h,title,sub):
        raw(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#f7fafc" stroke="#bdcbd4"/>');label(x+18,y+26,title,'start',17,weight='bold');label(x+18,y+45,sub,'start',11)
    def two(ref,x,y,cap=False):
        p=parts[ref];n=p['pins'];label(x,y-23,ref+'  '+p['value'],size=13,weight='bold');line(x-87,y,x-30,y);line(x+30,y,x+87,y)
        if cap:
            line(x-30,y,x-5,y);line(x-5,y-12,x-5,y+12);line(x+5,y-12,x+5,y+12);line(x+5,y,x+30,y)
        else:raw(f'<rect x="{x-30}" y="{y-9}" width="60" height="18" fill="white"/>')
        pin(x-87,y,n['1'],'left');pin(x+87,y,n['2'],'right')
    def transistor(ref,x,y):
        p=parts[ref];n=p['pins'];label(x,y-39,ref+'  '+p['value'],size=13,weight='bold')
        raw(f'<circle cx="{x}" cy="{y}" r="22" fill="white"/>');line(x-10,y-14,x-10,y+14);line(x-87,y,x-10,y);line(x-10,y-8,x+16,y-25);line(x-10,y+8,x+16,y+25);line(x+16,y-25,x+87,y-25);line(x+16,y+25,x+87,y+25)
        raw(f'<path d="M{x+16} {y+25} l-11 -3 l5 -8 Z" fill="#163349"/>');pin(x-87,y,n['2'],'left');pin(x+87,y-25,n['1'],'right');pin(x+87,y+25,n['3'],'right');label(x-24,y-6,'B2',size=10);label(x+25,y-29,'C1',size=10);label(x+25,y+39,'E3',size=10)
    def inv(a,b,x,y):
        p=parts['UI101'];n=p['pins'];label(x,y-23,'UI101  74HCT14  ('+a+'→'+b+')',size=13,weight='bold');line(x-87,y,x-27,y);raw(f'<path d="M{x-27} {y-18} L{x+24} {y} L{x-27} {y+18} Z" fill="white"/><circle cx="{x+29}" cy="{y}" r="5" fill="white"/>');line(x+34,y,x+87,y);raw(f'<path d="M{x-21} {y+5} h7 v-10 h7 m-4 0 v10 h7"/>');pin(x-87,y,n[a],'left');pin(x+87,y,n[b],'right')
    raw('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 1175" width="1200" height="1175"><rect width="1200" height="1175" fill="white"/><g font-family="DejaVu Sans, sans-serif" stroke="#163349" stroke-width="1.5" fill="none" stroke-linejoin="round">')
    label(24,34,'LA08 R12 — UART zamanlama ve doğrudan inhibit', 'start',24,weight='bold');label(24,56,'A tarafı / 101 numaralı parçalar. B tarafı aynı mimari, ayrı besleme ve GND_L. Aynı net etiketi elektriksel bağlantıyı belirtir.','start',12)
    panel(20,75,570,370,'1. RC zamanlama','PG_RAW_A → RAW_BAD_A; zamanlama düğümü yerel beslemeden şarj olur.')
    inv('3','4',305,166);two('RTC101',305,230);two('RTBLEED101',305,294);two('CT101',305,358,True);two('RTI101',305,422)
    panel(610,75,570,370,'2. Zamanlayıcı boşaltma','RAW_BAD_A yüksekken QD101 üzerinden kondansatör boşalır.')
    two('RTD101',895,166);two('RDB101',895,236);two('RDE101',895,306);transistor('QD101',895,391)
    panel(20,465,570,595,'3. Doğrudan inhibit ve wired-AND','QF ve QT, PG_WIRED_A düğümünü ayrı ayrı aşağı çeker.')
    two('RWP101',305,556);two('RFB101',305,622);two('RFE101',305,688);transistor('QF101',305,766);two('RTB101',305,854);two('RTE101',305,920);transistor('QT101',305,998)
    panel(610,465,570,595,'4. Schmitt mantığı ve çıkış','PG_INV_A → mevcut PNP sürücüsü; PG_A → UX102 pin 7.')
    inv('5','6',895,550);inv('9','8',895,634);inv('11','10',895,718)
    label(630,810,'UI101 pin 7 = GND_A; pin 14 = ADAPTER_5V.','start',13);label(630,835,'Pin 1/2: önceki UART TX eviricisi korunur.','start',13);label(630,860,'Pin 13 = GND_A; pin 12 = NC.','start',13)
    label(630,910,'Gerilim penceresi, PNP ve manuel jumper önceki şemadadır.','start',12);label(630,934,'Bu çizim sadece R12 zamanlama alt devresini gösterir.','start',12);label(630,958,'Fiziksel açılış / brownout / tek arıza kabulü AÇIK.','start',12,'#9c3415',weight='bold')
    label(24,1097,'DİKKAT: Üretim şeması değildir. Pin numaraları kaynak topolojiye bağlıdır; kesin MPN ve ayak izi fiziksel doğrulama gerektirir.','start',13,'#9c3415',weight='bold')
    label(24,1122,'Kaynak: hardware/R2DTR12/dynamic_guard.py — R12. Önceki sekiz saha devresi değiştirilmedi.','start',12)
    raw('</g></svg>');Path(path).write_text('\n'.join(items)+'\n',encoding='utf-8')
if __name__=='__main__':render(sys.argv[1])
