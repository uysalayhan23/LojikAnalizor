import csv,json,re,sys,uuid
from pathlib import Path
from dynamic_guard import design,screen
def q(x):return json.dumps(str(x),ensure_ascii=False)
def uid(*v):return q(uuid.uuid5(uuid.NAMESPACE_URL,'LA08R12DTR/'+ '/'.join(map(str,v))))
def mm(x):return f'{x*.0254:.4f}'.rstrip('0').rstrip('.') or '0'
def at(x,y,a=0):return f'(at {mm(x)} {mm(y)} {a})'
def prop(k,v,x,y,hide=False):return f'(property {q(k)} {q(v)} {at(x,y)} (effects (font (size 1 1))'+(' (hide yes)' if hide else '')+'))'

def generate(dest):
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=True);blocks=design();parts=[p for b in blocks for p in b]
    root=uid('root');project='R2DTR12';lib='R2DTR12Draft';embedded=[];library=[];placed=[];rows=[]
    # Nine columns: separate field domains plus logic. A0 landscape, grid-aligned labels.
    for col,block in enumerate(blocks[:8]+[blocks[-1][:20],blocks[-1][20:40],blocks[-1][40:60],blocks[-1][60:]]):
        x=900+col*3600;y=900
        for p in block:
            ref=p['ref'];sym='P_'+ref;full=lib+':'+sym;pins=list(p['pins'].items());end=(len(pins)-1)*100
            def definition(name):
                return '\n'.join([f'(symbol {q(name)} (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes)',prop('Reference',re.match('[A-Za-z]+',ref).group(),0,200),prop('Value',sym,0,-end-200),prop('Footprint',p['foot'],0,0,True),prop('Datasheet','',0,0,True),prop('Description','Engineering candidate',0,0,True),f'(symbol {q(sym+"_0_1")} (rectangle (start {mm(-600)} {mm(100)}) (end {mm(600)} {mm(-end-100)}) (stroke (width 0.254) (type default)) (fill (type background))))',f'(symbol {q(sym+"_1_1")}',*[f'(pin {p["roles"].get(pin,"passive")} line {at(800,-j*100,180)} (length 5.08) (name {q(p["names"].get(pin,pin))} (effects (font (size 1 1)))) (number {q(pin)} (effects (font (size 1 1)))))' for j,(pin,n) in enumerate(pins)],'))'])
            embedded.append(definition(full));library.append(definition(sym))
            placed.extend([f'(symbol (lib_id {q(full)}) {at(x,y)} (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid {uid(ref)})',prop('Reference',ref,x,y-200),prop('Value',p['value'],x,y+end+200),prop('Footprint',p['foot'],x,y,True),prop('Datasheet','',x,y,True),prop('Description','Engineering candidate',x,y,True),*[f'(pin {q(pin)} (uuid {uid(ref,pin)}))' for pin,n in pins],f'(instances (project {q(project)} (path {q("/"+json.loads(root))} (reference {q(ref)}) (unit 1))))',')'])
            for j,(pin,n) in enumerate(pins):
                yy=y+j*100;rows.append(dict(cad_ref=ref,cad_pin=pin,net=n or 'NC_'+ref+'_'+pin,footprint=p['foot'],value=p['value']))
                if n is None:placed.append(f'(no_connect (at {mm(x+800)} {mm(yy)}) (uuid {uid(ref,pin,"nc")}))')
                else:placed.extend([f'(wire (pts (xy {mm(x+800)} {mm(yy)}) (xy {mm(x+1500)} {mm(yy)})) (stroke (width 0) (type default)) (uuid {uid(ref,pin,"wire")}))',f'(label {q(n)} {at(x+1500,yy,180)} (effects (font (size 1 1)) (justify left bottom)) (uuid {uid(ref,pin,"label")}))'])
            y+=end+700
        assert y<32500,(col,y)
    assert len({p['ref'] for p in parts})==len(parts)
    (dest/(project+'.kicad_sch')).write_text('\n'.join(['(kicad_sch (version 20250114) (generator "la_r12dtr") (generator_version "1.0")',f'(uuid {root}) (paper "A0")','(title_block (title "R2DTR12 alternative, physical qualification OPEN"))','(lib_symbols',*embedded,')',*placed,'(sheet_instances (path "/" (page "1")))','(embedded_fonts no)',')'])+'\n')
    (dest/(lib+'.kicad_sym')).write_text('\n'.join(['(kicad_symbol_lib (version 20241209) (generator "la_r12dtr")',*library,')'])+'\n')
    (dest/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "'+lib+'")(type "KiCad")(uri "${KIPRJMOD}/'+lib+'.kicad_sym")(options "")(descr "R2DTR12 candidate")))\n')
    (dest/(project+'.kicad_pro')).write_text('{}\n')
    with (dest/'PIN_MAP.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary=dict(refs=len(parts),pins=len(rows),nc=sum(r['net'].startswith('NC_') for r in rows),nets=len({r['net'] for r in rows if not r['net'].startswith('NC_')}),model=screen(),physical_acceptance=False)
    (dest/'design.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
    return summary
if __name__=='__main__':generate(sys.argv[1])
