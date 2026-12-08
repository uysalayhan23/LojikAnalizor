"""R19A review candidate: temperature-grade and sense-resistor fixes, not production."""
import csv, json, hashlib, sys, uuid
from pathlib import Path
from itertools import product
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'R2DTR19'))
import generate_product as gp

REV='R19A_URUN03'; BASE='c7dfa21779b2285eaf5e37f6b9a2cb80e4061069'
SENSE='100R 1% 0.25W'; CMP='LM2903BIDR'
# Manufacturer drawing or datasheet family, ordering source, logical physical pin names.
# All selections require incoming inspection, footprint and electrical requalification.
PARTS={
 '2N5401YBU':('onsemi','2N5401YBU','E B C','https://www.onsemi.com/pdf/datasheet/2n5401-d.pdf','p2 PDF; exact ordering'),
 '2N5551BU':('onsemi','2N5551BU','E B C','https://radio-hobby.org/uploads/datasheet/7/2n55/2n5551bu.pdf','Fairchild archived family drawing; onsemi orderable listing'),
 '2N3906':('onsemi','2N3906G','E B C','https://www.onsemi.com/pdf/datasheet/2n3906-d.pdf','p1,3; selected candidate'),
 'onsemi 2N3906BU':('onsemi','2N3906BU','E B C','https://www.onsemi.com/pdf/datasheet/2n3906-d.pdf','family pin drawing; existing exact suffix not confirmed by this sheet'),
 '2N3904':('onsemi','2N3904BU','E B C','https://www.onsemi.com/pdf/datasheet/2n3904-d.pdf','p1,6; exact ordering'),
 'BC547':('onsemi','BC547BBU','C B E','https://www.onsemi.com/pdf/datasheet/bc550-d.pdf','p1,4; BBU instead of generic BC547'),
 'onsemi BC547B':('onsemi','BC547BBU','C B E','https://www.onsemi.com/pdf/datasheet/bc550-d.pdf','p1,4; BC547B discontinued, BBU candidate'),
 'PC817':('Sharp/Socle','PC817X2NSZ9F','A K E C','https://media.digikey.com/pdf/Data%20Sheets/Sharp%20PDFs/PC817X%20Series.pdf','family pin drawing; exact suffix distributor listing only'),
 '6N137':('Vishay','6N137','NC A K NC GND VO VE VCC','https://www.vishay.com/docs/84732/6n137_vo2601_vo2611.pdf','p1; package selection candidate'),
 '74HCT14N':('TI','SN74HCT14N','1A 1Y 2A 2Y 3A 3Y GND 4Y 4A 5Y 5A 6Y 6A VCC','https://www.ti.com/lit/ds/symlink/sn74hct14.pdf','p3; PDIP N'),
 'SN74LV125AN':('TI','SN74LV125AN','1OE_N 1A 1Y 2OE_N 2A 2Y GND 3Y 3A 3OE_N 4Y 4A 4OE_N VCC','https://www.ti.com/lit/ds/symlink/sn74lv125a.pdf','p3; PDIP N'),
 'DS1233-5+':('ADI','DS1233-5+','GND RST_N VCC','https://www.analog.com/media/en/technical-documentation/data-sheets/DS1233.pdf','p1,5,6; reset 250/350/450 ms'),
 'LM4040AIZ-2.5/NOPB':('TI','LM4040AIZ-2.5/NOPB','NC K A','https://www.ti.com/lit/ds/symlink/lm4040-n.pdf','p3; leave starred pin unconnected'),
 CMP:('TI',CMP,'1OUT 1IN- 1IN+ GND 2IN+ 2IN- 2OUT VCC','https://www.ti.com/lit/ds/symlink/lm393.pdf','p3,4,7; SOIC D, -40..125C'),
 SENSE:('Yageo','MFR-25FBF52-100R','1 2','https://www.digikey.com/en/products/detail/yageo/MFR-25FBF52-100R/12795','distributor exact 100R 1% 0.25W 100ppm/K'),
 '2.4k 1% 1W Yageo FMP100FRF52-2K4':('Yageo','FMP100FRF52-2K4','1 2','https://www.digikey.com/en/products/detail/yageo/FMP100FRF52-2K4/9105629','distributor exact 2.4k 1% 1W; fit open'),
}

def make_candidate():
    if gp.r19.r18.r17.r16.git_blob(Path(gp.__file__).read_bytes())!=BASE:raise ValueError('Generator pin mismatch')
    b,t=gp.exact_design();old=json.loads(json.dumps(b));changes=[];bindings=[]
    for block in b:
        for p in block:
            ref=p['ref'];v=p['value'];f=p['foot']
            if ref.startswith(('RSH','RSL')):
                if v!='91R 1% 0.25W':raise ValueError(ref)
                p['value']=SENSE
            if ref in ('UW101','UW102'):
                if v!='LM393AP' or f!='Package_DIP:DIP-8_W7.62mm':raise ValueError(ref)
                p.update(value=CMP,foot='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm')
            if p['value']!=v or p['foot']!=f:changes.append(dict(ref=ref,old_value=v,new_value=p['value'],old_foot=f,new_foot=p['foot']))
            entry=PARTS.get(p['value']);names='';maker=mpn=url=note='';status='EXACT_MPN_OPEN'
            if entry:
                maker,mpn,names,url,note=entry;expected=dict(zip(map(str,range(1,len(names.split())+1)),names.split()))
                if set(expected)!=set(p['pins']):raise ValueError('Pin count '+ref)
                # Existing E/B/C, K/A and reset labels must remain compatible.
                for k,n in p['names'].items():
                    if n not in (expected[k], 'RST' if expected[k]=='RST_N' else expected[k]):raise ValueError('Pin name mismatch '+ref+'.'+k)
                if any(n=='NC' and p['pins'][k] is not None for k,n in expected.items()):raise ValueError('Wired NC '+ref)
                p['names']=expected;status='DOCUMENTED_CANDIDATE_FIT_OPEN'
            bindings.append(dict(ref=ref,model_value=p['value'],manufacturer=maker,mpn_candidate=mpn,physical_pin_names=names,footprint_candidate=p['foot'],evidence_url=url,evidence_scope=note,status=status,release='BLOCKED'))
    def nets(x):return {(p['ref'],k):v for block in x for p in block for k,v in p['pins'].items()}
    if nets(b)!=nets(old) or len(changes)!=18:raise ValueError('Unintended connectivity or delta')
    return b,t,changes,bindings

def thermal(nom):
    rows=[]
    for t,v,vs,sign,beta,short in product((-20,25,85),(4.5,5.5,10.8,13.2,19.2,28.8),(.5,.8),(-1,1),(40,200),(False,True)):
        tol=.01+abs(t-25)*.0001;r=nom*(1+sign*tol);bias=v/(2400*(1-tol)*(1 if short else 2));i=vs/r+bias/beta
        p=v*(i+bias/beta);limit=.625-.005*max(t-25,0);rows.append(dict(temp_C=t,input_V=v,sense_V=vs,sense_R=r,beta=beta,bias_short=short,pass_upper_W=p,limit80_W=.8*limit,conditional_LED_mA=i*1000))
    return dict(corners=len(rows),max_pass_W=max(x['pass_upper_W'] for x in rows),fail80=sum(x['pass_upper_W']>x['limit80_W'] for x in rows),min_conditional_LED_mA=min(x['conditional_LED_mA'] for x in rows),max_conditional_LED_mA=max(x['conditional_LED_mA'] for x in rows))

def window():
    lo=[];hi=[]
    for z,rt,rb,lt,lb,ht,hb,il,ih,ir1,ir2,ol,oh in product((2.48,2.52),*((v*.999,v*1.001) for v in (10000,10000,27000,10000,33000,10000)),*((-50e-9,50e-9),)*4,(-.004,.004),(-.004,.004)):
        ref=(z/rt-ir1-ir2)/(1/rt+1/rb);lo.append((ref+ol)*(1+lt/lb)+il*lt);hi.append((ref+oh)*(1+ht/hb)+ih*ht)
    return dict(corners=len(lo),low_V=[min(lo),max(lo)],high_V=[min(hi),max(hi)],scope='conditional: offset specified at VS >= 5V; 4.5V behavior and transient capture not proven')

def geometry(p):
    # Net-labelled conventional bipolar / optical symbols; every pin stays on the source grid.
    ref=p['ref'];names=p['names'];line=gp.line;rect=gp.rect
    if ref.startswith('Q') and set(names.values())=={'E','B','C'}:
        pnp='3906' in p['value'] or '5401' in p['value'];ey=5.08 if pnp else -5.08;cy=-ey
        art=[line(-5.08,-3.81,-5.08,3.81),line(-10.16,0,-5.08,0),line(-5.08,ey/2,5.08,ey),line(-5.08,cy/2,5.08,cy),line(5.08,ey,10.16,ey),line(5.08,cy,10.16,cy)]
        # Arrow on emitter branch, inward PNP / outward NPN.
        a=(-1.27,ey*.69) if pnp else (3.81,ey*.94);s=1 if pnp else -1
        art.extend([line(*a,a[0]+s*2.54,a[1]+(1 if ey>0 else -1)*1.9),line(*a,a[0]+s*2.54,a[1]-(1 if ey>0 else -1)*1.9)])
        co={'B':(-15.24,0,0),'E':(15.24,ey,180),'C':(15.24,cy,180)}
        return art,[co[names[k]] for k in p['pins']],7.62,7.62
    if ref.startswith('UO') and len(p['pins'])==4:
        art=[rect(-10.16,7.62,10.16,-7.62),line(0,-7.62,0,7.62),line(-10.16,5.08,-5.08,5.08),line(-5.08,5.08,-5.08,1.27),line(-7.62,1.27,-2.54,1.27),line(-7.62,1.27,-5.08,-1.27),line(-2.54,1.27,-5.08,-1.27),line(-7.62,-1.27,-2.54,-1.27),line(-5.08,-1.27,-5.08,-5.08),line(-5.08,-5.08,-10.16,-5.08),line(3.81,-2.54,3.81,2.54),line(3.81,1.27,8.89,5.08),line(8.89,5.08,10.16,5.08),line(3.81,-1.27,8.89,-5.08),line(8.89,-5.08,10.16,-5.08),line(8.89,-5.08,6.35,-4.57),line(8.89,-5.08,8.38,-2.54),line(-2.54,2.54,2.54,1.27),line(-2.54,0,2.54,-1.27)]
        co={'1':(-15.24,5.08,0),'2':(-15.24,-5.08,0),'3':(15.24,-5.08,180),'4':(15.24,5.08,180)}
        return art,[co[k] for k in p['pins']],10.16,7.62
    return ORIGINAL_GEOMETRY(p)

ORIGINAL_GEOMETRY=gp.geometry

def generate(dest):
    b,t,changes,bindings=make_candidate();dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);cad=dest/'KiCad';cad.mkdir();g=gp.groups(b)
    # Reuse the pinned writer without editing its source; distinct project and UUID namespace.
    gp.PROJECT=REV;gp.LIB='R19ADraft';gp.u=lambda *v:str(uuid.uuid5(uuid.NAMESPACE_URL,'LA08/'+REV+'/'+ '/'.join(map(str,v))));gp.geometry=geometry
    gp.make_root(cad,g);rows=[]
    for page,(key,title,parts) in enumerate(g,2):rows+=gp.make_sheet(cad,key,title,parts,page)
    gp.write(cad/(gp.LIB+'.kicad_sym'),'\n'.join(['(kicad_symbol_lib (version 20241209) (generator "la_r19a")',*[gp.definition(p) for block in b for p in block],')'])+'\n')
    gp.write(cad/'sym-lib-table','(sym_lib_table (version 7) (lib (name "R19ADraft")(type "KiCad")(uri "${KIPRJMOD}/R19ADraft.kicad_sym")(options "")(descr "R19A draft")))\n');gp.write(cad/(REV+'.kicad_pro'),'{}\n')
    for f in cad.glob('*.kicad_sch'):
        gp.write(f,f.read_text().replace('R19 DRAFT','R19A DRAFT').replace('LA08 R19 -','LA08 R19A -').replace('(rev "URUN02")','(rev "URUN03")'))
    gp.csvout(dest/'PIN_MAP.csv',rows);gp.csvout(dest/'PARTS.csv',bindings);gp.csvout(dest/'DELTA.csv',changes)
    nets={}
    for r in rows:
        if r['status']=='CONNECTED':nets.setdefault(r['net'],[]).append(r['ref']+'.'+r['pin'])
    gp.csvout(dest/'NETLIST.csv',[dict(net=k,endpoints=' '.join(v)) for k,v in sorted(nets.items())])
    gp.write(dest/'DESIGN.json',json.dumps(b,indent=2)+'\n');gp.write(dest/'CALCULATIONS.json',json.dumps(dict(old91=thermal(91),candidate100=thermal(100),window=window(),physical_acceptance=False),indent=2)+'\n')
    # Read actual S-expressions using the previously accepted parser, not writer assumptions.
    import verify_product as vp
    actual={}
    for key,title,parts in g:
        s=vp.parse(cad/(key+'.kicad_sch'));libs={x[1]:x for x in vp.nodes(vp.one(s,'lib_symbols'),'symbol')};labels={vp.xy(vp.one(x,'at')):x[1] for x in vp.nodes(s,'global_label')};wires={vp.xy(vp.nodes(vp.one(x,'pts'),'xy')[0]):vp.xy(vp.nodes(vp.one(x,'pts'),'xy')[1]) for x in vp.nodes(s,'wire')};nc={vp.xy(vp.one(x,'at')) for x in vp.nodes(s,'no_connect')};used=set()
        for x in vp.nodes(s,'symbol'):
            prop=vp.props(x);ref=prop['Reference'];p=next(p for p in parts if p['ref']==ref);sy=libs[vp.one(x,'lib_id')[1]];unit=next(y for y in vp.nodes(sy,'symbol') if y[1].endswith('_1_1'));sx,syy=vp.xy(vp.one(x,'at'))
            if prop['Value']!=p['value'] or prop['Footprint']!=p['foot']:raise ValueError('CAD value mismatch')
            for pin in vp.nodes(unit,'pin'):
                k=vp.one(pin,'number')[1];px,py=vp.xy(vp.one(pin,'at'));loc=(round(sx+px,4),round(syy-py,4));expected=p['pins'][k]
                if loc in used or (ref,k) in actual:raise ValueError('Duplicate pin location')
                used.add(loc);net=None if loc in nc else labels[wires[loc]]
                if net!=expected or vp.one(pin,'name')[1]!=p['names'].get(k,k):raise ValueError('CAD pin mismatch '+ref+'.'+k)
                actual[ref,k]=net
        if used!=set(wires)|nc or set(wires)&nc or set(wires.values())!=set(labels):raise ValueError('Unused or overlapping connection')
    if actual!={(p['ref'],k):v for block in b for p in block for k,v in p['pins'].items()}:raise ValueError('Missing pins')
    summary=dict(refs=len(bindings),pins=len(actual),nets=len(nets),changed_values=len(changes),mpn_candidates=sum(bool(r['mpn_candidate']) for r in bindings),physical_acceptance=False,native_erc='NOT_RUN',structural_readback='PASS')
    gp.write(dest/'SUMMARY.json',json.dumps(summary,indent=2)+'\n');gp.write(dest/'README.txt','R19A URUN03 engineering candidate, NOT FOR FABRICATION. R19 unchanged. G1/G2/G3 open; no PCB. PARTS.csv identifies selected candidate MPNs; original model values remain except 18 design changes. Physical fit, supply, CTR, SOA, timing and real hardware unqualified.\n')
    return summary

if __name__=='__main__':print(json.dumps(generate(sys.argv[1]),indent=2))
