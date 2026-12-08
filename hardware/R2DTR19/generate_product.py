"""R19 complete net-labelled schematic and procurement draft, never a PCB release.
Run: python hardware/R2DTR19/generate_product.py NEW_DIRECTORY
Requires Python and Node for the original pinned design chain. PDF optional (ReportLab).
"""
import argparse,csv,json,re,uuid
from collections import defaultdict
from pathlib import Path
import field_qualification as r19

ROOT=Path(__file__).resolve().parents[2]
PINS=dict(r19.r18.r17.r16.PINS,**{
    'hardware/R2DTR16/window_guard.py':'119c4c71d90a6b685844981a4c9d3cefd874838e',
    'hardware/R2DTR17/buffer_guard.py':'6ab2c8eedec09b084db398b5b882633ff8f575f6',
    'hardware/R2DTR18/idle_guard.py':'f84aa8be8ad979171ffc34b44d4d622a0a923fdc',
    'hardware/R2DTR19/field_qualification.py':'4afbbae6ff7f412f67ff2765857ba72e1b158ed7'})
PROJECT='R19_DRAFT';LIB='R19Draft'; STEP=2.54

def q(x):return json.dumps(str(x),ensure_ascii=False)
def u(*v):return str(uuid.uuid5(uuid.NAMESPACE_URL,'LA08/R19/URUN02/'+ '/'.join(map(str,v))))
def num(n):return f'{n:.4f}'.rstrip('0').rstrip('.') or '0'
def at(x,y,a=0):return f'(at {num(x)} {num(y)} {a})'
def prop(k,v,x,y,hide=False,just=''):
    return f'(property {q(k)} {q(v)} {at(x,y)} (effects (font (size 1.27 1.27))'+(' (justify '+just+')' if just else '')+(' (hide yes)' if hide else '')+'))'
def line(x,y,X,Y):return f'(polyline (pts (xy {num(x)} {num(y)}) (xy {num(X)} {num(Y)})) (stroke (width 0.254) (type default)) (fill (type none)))'
def rect(x,y,X,Y):return f'(rectangle (start {num(x)} {num(y)}) (end {num(X)} {num(Y)}) (stroke (width 0.254) (type default)) (fill (type background)))'
def write(p,s):p.write_text(s,encoding='utf-8')
def csvout(p,rows):
    with p.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)

def exact_design():
    for p,h in PINS.items():
        if r19.r18.r17.r16.git_blob((ROOT/p).read_bytes())!=h:raise ValueError('Source mismatch: '+p)
    old=r19.baseline();b=r19.design(old);t=r19.r18.r17.r16.topology(b)
    if t!=dict(refs=224,pins=605,wired=581,nc=24,nets=156,domains=10,bom_groups=48):raise ValueError('Unexpected R19 topology')
    if old[-1]!=b[-1] or sum(p!=z for x,y in zip(old,b) for p,z in zip(x,y))!=32:raise ValueError('Unexpected R19 delta')
    return b,t

def groups(b):
    g=[(f'CH{i:02d}',f'Field channel {i}',v) for i,v in enumerate(b[:8],1)]
    common={'J9','J10','J11','SW9','C1','C2','U9','JTX101','JRX101'}
    g.append(('POWER','Power, service links and MCU',[p for p in b[-1] if p['ref'] in common]))
    for side,tag in [('A','101'),('B','102')]:
        parts=[p for p in b[-1] if p['ref'].endswith(tag) and p['ref'] not in common]
        guard=lambda p:p['ref'].startswith(('US','RRS','CRS','CS','URF','RRF','RRT','RRB','RLT','RLB','RHT','RHB','UW','RWP','CW','RWB','QW','RWD','RBRAW','RPRAW','QRAW','RBRST','RPRST','QRST'))
        g.append((f'UART_{side}',f'UART {side} and buffer', [p for p in parts if not guard(p)]))
        g.append((f'GUARD_{side}',f'Voltage guard {side}', [p for p in parts if guard(p)]))
    allrefs=[p['ref'] for _,_,v in g for p in v]
    if sorted(allrefs)!=sorted(p['ref'] for v in b for p in v):raise ValueError('Sheet partition mismatch')
    return g

# Custom pin-complete symbols, not vendor library qualification. All nets explicit global labels.
def geometry(p):
    n=len(p['pins']);ref=p['ref']
    if n==2:
        if ref.startswith('R'): art=[rect(-3.81,1.27,3.81,-1.27)]
        elif ref.startswith('C'):art=[line(-1.27,3.81,-1.27,-3.81),line(1.27,3.81,1.27,-3.81),line(-3.81,0,-1.27,0),line(1.27,0,3.81,0)]
        elif ref.startswith('D'):art=[line(-1.27,3.81,-1.27,-3.81),line(3.81,3.81,-1.27,0),line(-1.27,0,3.81,-3.81),line(3.81,-3.81,3.81,3.81),line(-3.81,0,-1.27,0)]
        else:art=[rect(-3.81,2.54,3.81,-2.54)]
        return art,[(-8.89,0,0),(8.89,0,180)],5.08,5.08
    height=(n-1)*STEP;art=[rect(-10.16,2.54,10.16,-height-2.54)]
    return art,[(15.24,-j*STEP,180) for j in range(n)],height+2.54,5.08

def definition(p,full=False):
    ref=p['ref'];sym='P_'+ref;art,coords,below,_=geometry(p)
    pins=[]
    for (pin,net),(x,y,a) in zip(p['pins'].items(),coords):
        pins.append(f'(pin {p["roles"].get(pin,"passive")} line {at(x,y,a)} (length 5.08) (name {q(p["names"].get(pin,pin))} (effects (font (size 1 1)))) (number {q(pin)} (effects (font (size 1 1)))))')
    return '\n'.join([f'(symbol {q(LIB+":"+sym if full else sym)} (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes)',prop('Reference',re.match('[A-Za-z]+',ref).group(),0,6.35),prop('Value',p['value'],0,-below-2.54),prop('Footprint',p['foot'],0,0,True),prop('Datasheet','',0,0,True),prop('Description','R19 engineering draft, physical qualification open',0,0,True),f'(symbol {q(sym+"_0_1")}',*art,')',f'(symbol {q(sym+"_1_1")}',*pins,'))'])

def placements(parts):
    ys=[25.4]*3
    for p in parts:
        col=min(range(3),key=lambda i:ys[i]);x=60.96+col*177.8;y=ys[col];_,coords,below,above=geometry(p)
        ys[col]+=below+20.32
        if ys[col]>380:raise ValueError('Sheet exceeds A2 drawing area')
        yield p,x,y,coords,below

def make_sheet(out,key,title,parts,page):
    sid=u('sheet',key);root=u('root');items=[];mapping=[]
    for p,x,y,coords,below in placements(parts):
        ref=p['ref'];items.extend([f'(symbol (lib_id {q(LIB+":P_"+ref)}) {at(x,y)} (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid {u(ref)})',prop('Reference',ref,x,y-6.35),prop('Value',p['value'],x,y+below+3.81),prop('Footprint',p['foot'],x,y,True),prop('Datasheet','',x,y,True),*[f'(pin {q(pin)} (uuid {u(ref,pin)}))' for pin in p['pins']],f'(instances (project {q(PROJECT)} (path {q("/"+root+"/"+sid)} (reference {q(ref)}) (unit 1))))',')'])
        for (pin,net),(px,py,a) in zip(p['pins'].items(),coords):
            xx=x+px;yy=y-py;end=xx+(-15.24 if a==0 else 15.24)
            mapping.append(dict(sheet=key,ref=ref,pin=pin,net=net or '',status='NC' if net is None else 'CONNECTED',pin_name=p['names'].get(pin,pin),role=p['roles'].get(pin,'passive'),value=p['value'],footprint_candidate=p['foot']))
            if net is None:items.append(f'(no_connect (at {num(xx)} {num(yy)}) (uuid {u(ref,pin,"nc")}))')
            else:
                items.append(f'(wire (pts (xy {num(xx)} {num(yy)}) (xy {num(end)} {num(yy)})) (stroke (width 0) (type default)) (uuid {u(ref,pin,"wire")}))')
                items.append(f'(global_label {q(net)} (shape bidirectional) {at(end,yy,0 if a==0 else 180)} (effects (font (size 1 1)) (justify {"right" if a==0 else "left"})) (uuid {u(ref,pin,"label")}) (property "Intersheetrefs" "${{INTERSHEET_REFS}}" {at(end,yy)} (effects (font (size 1 1)) (hide yes))))')
    write(out/(key+'.kicad_sch'),'\n'.join(['(kicad_sch (version 20250114) (generator "la_r19_product") (generator_version "1.0")',f'(uuid {u("file",key)}) (paper "A2")',f'(title_block (title {q("R19 DRAFT - "+title)}) (rev "URUN02") (comment 1 "NOT FOR FABRICATION - G1/G2/G3 OPEN"))','(lib_symbols',*[definition(p,True) for p in parts],')',*items,'(embedded_fonts no)',')'])+'\n')
    return mapping

def make_root(out,g):
    items=[];root=u('root')
    for i,(key,title,parts) in enumerate(g,2):
        col=(i-2)%3;row=(i-2)//3;x=20.32+col*88.9;y=25.4+row*30.48
        items.append(f'(sheet {at(x,y)} (size 76.2 20.32) (stroke (width 0.254) (type default)) (fill (color 0 0 0 0.0000)) (uuid {u("sheet",key)}) {prop("Sheetname",title,x,y-2.54,just="left bottom")} {prop("Sheetfile",key+".kicad_sch",x,y+22.86,just="left top")} (instances (project {q(PROJECT)} (path {q("/"+root)} (page {q(i)})))))')
    write(out/(PROJECT+'.kicad_sch'),'\n'.join(['(kicad_sch (version 20250114) (generator "la_r19_product") (generator_version "1.0")',f'(uuid {root}) (paper "A3")','(title_block (title "LA08 R19 - complete net-labelled engineering draft") (rev "URUN02") (comment 1 "NOT FOR FABRICATION - global labels connect sheets"))','(lib_symbols)',*items,'(sheet_instances (path "/" (page "1")))','(embedded_fonts no)',')'])+'\n')

def generate(dest):
    b,t=exact_design();g=groups(b);dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);cad=dest/'KiCad';cad.mkdir();parts=[p for v in b for p in v]
    make_root(cad,g);rows=[]
    for page,(key,title,ps) in enumerate(g,2):rows+=make_sheet(cad,key,title,ps,page)
    write(cad/(LIB+'.kicad_sym'),'\n'.join(['(kicad_symbol_lib (version 20241209) (generator "la_r19_product")',*[definition(p) for p in parts],')'])+'\n')
    write(cad/'sym-lib-table',f'(sym_lib_table (version 7) (lib (name "{LIB}")(type "KiCad")(uri "${{KIPRJMOD}}/{LIB}.kicad_sym")(options "")(descr "R19 engineering draft")))\n');write(cad/(PROJECT+'.kicad_pro'),'{}\n')
    csvout(dest/'PIN_MAP.csv',rows);nets=defaultdict(list)
    for r in rows:
        if r['status']!='NC':nets[r['net']].append(r['ref']+'.'+r['pin'])
    csvout(dest/'NETLIST.csv',[dict(net=k,endpoints=' '.join(v)) for k,v in sorted(nets.items())])
    bom=[];grouped=defaultdict(list)
    # Candidate identifiers come from the pinned design, not a current purchasing release.
    exact={'2N5401YBU':'onsemi (historical candidate)','2N5551BU':'UNSPECIFIED',
           'SN74LV125AN':'TI (historical candidate)','LM4040AIZ-2.5/NOPB':'TI (historical candidate)',
           'LM393AP':'UNSPECIFIED','DS1233-5+':'UNSPECIFIED',
           'onsemi 2N3906BU':'onsemi','onsemi BC547B':'onsemi'}
    for p in parts:
        val=p['value'];mpn=r19.MPN if r19.MPN in val else val.removeprefix('onsemi ') if val in exact else ''
        maker='Yageo' if r19.MPN in val else exact.get(val,'UNSPECIFIED')
        tolerance=re.search(r'\b\d+(?:\.\d+)?%',val);power=re.search(r'\b\d+(?:\.\d+)?W\b',val);voltage=re.search(r'\b\d+(?:\.\d+)?V\b',val)
        bom.append(dict(ref=p['ref'],qty=1,value=val,tolerance_as_model=tolerance.group() if tolerance else 'UNSPECIFIED',power_as_model=power.group() if power else 'UNSPECIFIED',voltage_in_value=voltage.group() if voltage else 'UNSPECIFIED',manufacturer_candidate=maker,mpn_pinned_candidate=mpn,footprint_candidate=p['foot'],mpn_status='CANDIDATE_NOT_QUALIFIED' if mpn else 'EXACT_MPN_LOT_REVIEW_REQUIRED',physical_pin_fit='OPEN',release='BLOCKED'))
        grouped[(val,p['foot'])].append(p['ref'])
    csvout(dest/'BOM_BY_REF.csv',bom);csvout(dest/'BOM_GROUPED.csv',[dict(value=v,footprint_candidate=f,qty=len(refs),refs=' '.join(refs),release='BLOCKED') for (v,f),refs in sorted(grouped.items())])
    csvout(dest/'SERVICE_INTERFACES.csv',[r for r in rows if r['ref'] in ('J9','J10','J11','SW9','U9','JTX101','JRX101')])
    write(dest/'DESIGN.json',json.dumps(b,ensure_ascii=False,indent=2)+'\n');write(dest/'SOURCES.json',json.dumps(PINS,indent=2)+'\n')
    summary=dict(t,sheets=len(g)+1,grouped_bom=len(grouped),physical_acceptance=False,native_kicad='NOT_RUN',pcb='BLOCKED')
    write(dest/'SUMMARY.json',json.dumps(summary,indent=2)+'\n');write(dest/'README.txt','LA08 R19 URUN02 - DRAFT / NOT FOR FABRICATION\nOpen KiCad/R19_DRAFT.kicad_pro or root .kicad_sch in a compatible KiCad version.\nCustom pin-complete net-labelled symbols, not vendor-certified symbols. Global labels are cross-sheet connections.\nNative KiCad loading, ERC and exported netlist comparison NOT_RUN. No PCB or Gerber.\nAll MPN, pin/footprint, SOA, thermal, reverse, UART and isolation gates remain open.\n')
    return g,summary

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination');args=p.parse_args();_,s=generate(args.destination);print(json.dumps(s,indent=2))
