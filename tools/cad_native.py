"""KiCad 9 native embedded-symbol connectivity candidates from authoritative pin maps.
Electrical pin types remain passive placeholders; not a fabrication release.
"""
import csv
import json
import re
import sys
import uuid
from pathlib import Path
from collections import defaultdict
from cad_rebuild import ROOT,SPECS

def q(s):return json.dumps(str(s),ensure_ascii=False)
def uid(*parts):return q(uuid.uuid5(uuid.NAMESPACE_URL,'LA-cloud-native/'+ '/'.join(map(str,parts))))
def mm(mil):return f'{mil*.0254:.4f}'.rstrip('0').rstrip('.') or '0'
def at(x,y,angle=0):return f'(at {mm(x)} {mm(y)} {angle})'
def prop(name,value,x,y):return f'(property {q(name)} {q(value)} {at(x,y)} (effects (font (size 1 1))))'

def pin_type(ref,pname,value):
    # Actual functional roles. Discrete transistor pins are passive per schematic convention.
    if ref=='U9':
        if pname in ('VCC','GND','RAW'):return 'power_in'
        if pname in ('D0','RST') or pname in tuple('D'+str(i) for i in range(2,10)):return 'input'
        if pname=='D1':return 'output'
        return 'bidirectional' if pname.startswith(('D','A')) else 'passive'
    if 'LM393B' in value:
        return {'1':'open_collector','2':'input','3':'input','4':'power_in','5':'input','6':'input','7':'open_collector','8':'power_in'}[pname]
    if '2N7002' in value and pname=='1':return 'input'
    return 'passive'

def generate(rev,dest):
    directory,stem,ncomp,npin=SPECS[rev]
    source=ROOT/directory
    rows=list(csv.DictReader((source/'PIN_MAP.csv').open()))
    groups=defaultdict(list)
    for r in rows:
        if rev=='R0':
            ref,pin=r['cad_pin'].rsplit('.',1);name=r['original_pin'].rsplit('.',1)[-1]
        else:
            ref,pin,name=r['cad_ref'],r['cad_pin'],r['original_pin']
        groups[ref].append((pin,name,r['net']))
    assert len(groups)==ncomp and len(rows)==npin
    assert len({(r,p) for r,ps in groups.items() for p,_,_ in ps})==npin
    values={};footprints={}
    for block in re.findall(r'\$Comp\n(.*?)\$EndComp',(source/(stem+'.sch')).read_text(),re.S):
        ref=re.search(r'^L \S+ (\S+)',block,re.M).group(1)
        values[ref]=re.search(r'^F 1 "([^"]*)"',block,re.M).group(1)
        m=re.search(r'^F 2 "([^"]*)"',block,re.M)
        footprints[ref]=m.group(1) if m else ''
    assert set(values)==set(groups)
    dest.mkdir(parents=True,exist_ok=True)
    project=rev+'Native';libname=rev+'Draft';root=uid(rev,'root')
    embedded=[];library=[];placed=[];y=1000
    items=list(groups.items())
    for row in range(0,len(items),8):
        chunk=items[row:row+8]
        for col,(ref,pins) in enumerate(chunk):
            x=1300+col*5500
            sym='P_'+ref;full=libname+':'+sym;end=(len(pins)-1)*100
            def definition(symbol_name):
                return '\n'.join([
                    f'(symbol {q(symbol_name)} (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
                    prop('Reference',re.match('[A-Za-z]+',ref).group(),0,200),
                    prop('Value',sym,0,-end-200),
                    prop('Footprint',footprints[ref],0,0),prop('Datasheet','',0,0),prop('Description','Functional pin-role draft; logical module pads',0,0),
                    f'(symbol {q(sym+"_0_1")} (rectangle (start {mm(-600)} {mm(100)}) (end {mm(600)} {mm(-end-100)}) (stroke (width 0.254) (type default)) (fill (type background))))',
                    f'(symbol {q(sym+"_1_1")}',
                    *[f'(pin {pin_type(ref,pname,values[ref])} line {at(800,-j*100,180)} (length 5.08) (name {q(pname)} (effects (font (size 1 1)))) (number {q(pin)} (effects (font (size 1 1)))))' for j,(pin,pname,net) in enumerate(pins)],
                    '))'])
            embedded.append(definition(full));library.append(definition(sym))
            placed.extend([f'(symbol (lib_id {q(full)}) {at(x,y)} (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid {uid(rev,ref)})',
                           prop('Reference',ref,x,y-200),prop('Value',values[ref],x,y+end+200),
                           prop('Footprint',footprints[ref],x,y),prop('Datasheet','',x,y),prop('Description','Functional pin-role draft; logical module pads',x,y),
                           *[f'(pin {q(pin)} (uuid {uid(rev,ref,pin)}))' for pin,_,_ in pins],
                           f'(instances (project {q(project)} (path {q("/"+json.loads(root))} (reference {q(ref)}) (unit 1))))',
                           ')'])
            for j,(pin,pname,net) in enumerate(pins):
                yy=y+j*100
                if net.startswith('NC_') or net=='DTR_OPT':
                    placed.append(f'(no_connect (at {mm(x+800)} {mm(yy)}) (uuid {uid(rev,ref,pin,"nc")}))')
                else:
                    placed.append(f'(wire (pts (xy {mm(x+800)} {mm(yy)}) (xy {mm(x+1500)} {mm(yy)})) (stroke (width 0) (type default)) (uuid {uid(rev,ref,pin,"wire")}))')
                    placed.append(f'(label {q(net)} {at(x+1500,yy,180)} (effects (font (size 1 1)) (justify left bottom)) (uuid {uid(rev,ref,pin,"label")}))')
        y+=max((len(p)-1)*100 for _,p in chunk)+600
    assert y<32500,(rev,y)
    content=['(kicad_sch (version 20250114) (generator "la_cloud") (generator_version "1.0")',
             f'(uuid {root}) (paper "A0")',
             '(title_block (title "Native connectivity candidate - pin-role draft") (rev "Cloud R4"))',
             '(lib_symbols',*embedded,')',*placed,'(sheet_instances (path "/" (page "1")))','(embedded_fonts no)',')']
    (dest/(project+'.kicad_sch')).write_text('\n'.join(content)+'\n')
    (dest/(libname+'.kicad_sym')).write_text('\n'.join(['(kicad_symbol_lib (version 20241209) (generator "la_cloud")',*library,')'])+'\n')
    (dest/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "'+libname+'")(type "KiCad")(uri "${KIPRJMOD}/'+libname+'.kicad_sym")(options "")(descr "Pin-role draft")) )\n')
    (dest/'PIN_MAP.csv').write_bytes((source/'PIN_MAP.csv').read_bytes())
    (dest/(project+'.kicad_pro')).write_text('{}\n')
    print(rev,ncomp,npin,'native embedded-symbol draft generated')

if __name__=='__main__':
    for rev in SPECS:generate(rev,Path(sys.argv[1])/rev)
