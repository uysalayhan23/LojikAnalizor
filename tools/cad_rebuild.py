"""Generate isolated grid-aligned legacy import candidates from authoritative pin maps.
No change to historical schematics. All pins remain passive draft placeholders.
"""
import csv
from pathlib import Path
import re
import sys
from collections import defaultdict

ROOT=Path(__file__).resolve().parents[1]
SPECS={'R0':('hardware/kicad','LA04_HW_R0',80,226),
       'R1':('hardware/R1/kicad','R1',224,570),
       'R2':('hardware/R2/kicad','R2',80,218)}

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
    source_sch=(source/(stem+'.sch')).read_text()
    values={}
    footprints={}
    for block in re.findall(r'\$Comp\n(.*?)\$EndComp',source_sch,re.S):
        ref=re.search(r'^L \S+ (\S+)',block,re.M).group(1)
        values[ref]=re.search(r'^F 1 "([^"]*)"',block,re.M).group(1)
        m=re.search(r'^F 2 "([^"]*)"',block,re.M)
        footprints[ref]=m.group(1) if m else ''
    assert set(values)==set(groups)
    dest.mkdir(parents=True,exist_ok=True)
    name=rev+'Grid'
    lib=['EESchema-LIBRARY Version 2.4','#encoding utf-8']
    cache=lib.copy()
    sch=['EESchema Schematic File Version 4','LIBS:'+name+'-cache','EELAYER 29 0','EELAYER END',
         '$Descr A0 46811 33110','encoding utf-8','Sheet 1 1',
         'Title "LA '+rev+' grid-aligned connectivity candidate"','Rev "CLOUD-R2 DRAFT"',
         'Comment1 "Passive placeholders; no production approval."','$EndDescr']
    y=1000
    items=list(groups.items())
    for row in range(0,len(items),8):
        chunk=items[row:row+8]
        for col,(ref,pins) in enumerate(chunk):
            x=1300+col*5500
            sym='P_'+ref
            pmax=(len(pins)-1)*100
            def definition(sym):
                return ['# '+sym,'DEF '+sym+' X 0 40 Y Y 1 F N',
                        'F0 "X" 0 0 50 H V C CNN','F1 "'+sym+'" 0 0 50 H V C CNN',
                        'DRAW',f'S -600 100 600 {-pmax-100} 0 1 10 N',
                        *[f'X {pname} {pnum} 800 {-j*100} 200 L 40 40 1 1 P'
                          for j,(pnum,pname,net) in enumerate(pins)],'ENDDRAW','ENDDEF']
            lib.extend(definition(sym))
            # KiCad legacy cache identifies symbols by flattened nickname_symbol.
            cache.extend(definition(name+'_'+sym))
            sch.extend(['$Comp',f'L {name}:{sym} {ref}',f'U 1 1 {0x68000000+row+col:08X}',f'P {x} {y}',
                        f'F 0 "{ref}" H {x} {y-200} 50 0000 C CNN',
                        f'F 1 "{values[ref]}" H {x} {y+pmax+200} 50 0000 C CNN',
                        f'F 2 "{footprints[ref]}" H {x} {y} 50 0001 C CNN',
                        f'\t1 {x} {y}','\t1 0 0 -1','$EndComp'])
            for j,(pin,pname,net) in enumerate(pins):
                yy=y+j*100
                if net.startswith('NC_') or net=='DTR_OPT':
                    sch.append(f'NoConn ~ {x+800} {yy}')
                else:
                    sch.extend(['Wire Wire Line',f'\t{x+800} {yy} {x+1500} {yy}',f'Text Label {x+1500} {yy} 2 45 ~ 0',net])
        y+=max((len(p)-1)*100 for _,p in chunk)+600
    assert y<32500,(rev,y)
    sch.append('$EndSCHEMATC')
    for suffix,lines in (('.sch',sch),('.lib',lib+['#End Library']),('-cache.lib',cache+['#End Library'])):
        (dest/(name+suffix)).write_text('\n'.join(lines)+'\n')
    (dest/'sym-lib-table').write_text('(sym_lib_table\n (lib (name "'+name+'")(type "Legacy")(uri "${KIPRJMOD}/'+name+'.lib")(options "")(descr "Draft grid symbols"))\n)\n')
    (dest/'PIN_MAP.csv').write_bytes((source/'PIN_MAP.csv').read_bytes())
    print(rev,len(groups),len(rows),'grid candidate generated; not ERC')

if __name__=='__main__':
    output=Path(sys.argv[1])
    for rev in SPECS:generate(rev,output/rev)
