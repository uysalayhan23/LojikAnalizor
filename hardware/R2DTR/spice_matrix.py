"""Real ngspice matrix generator/runner. Generic models, not qualification."""
import itertools,json,math,re,subprocess,sys
from pathlib import Path
FAULTS=('normal','high_short','low_short')
MODELS={'r8_original':('1e-20',4700),'vf_nominal':('2e-15',4700),'stronger_bias':('2e-15',2200)}
TEMPS=(-20,25,85)
VECTORS=('input_v','input_ma','led_ma','rect_v','high_em_v','high_base_v','led_a_v','led_k_v','low_em_v','low_base_v')

def scenarios():
    return list(itertools.product(MODELS,FAULTS,TEMPS,('forward','reverse')))

def deck(model,fault,temp,direction):
    isled,rb=MODELS[model]
    assert fault in FAULTS and temp in TEMPS and direction in ('forward','reverse')
    short={'normal':'','high_short':'RFAULT_H he leda .01','low_short':'RFAULT_L ledk low_em .01'}[fault]
    stop,step=('960','1') if direction=='forward' else ('-960','-1')
    return f'''R9 generic dual current limiter; no vendor model or physical approval
Vindex idx 0 0
Edrive drive 0 idx 0 .03
Vin field_in drive 0
Drect field_in rect DS
RSH rect he 91
RBH hb 0 {rb}
QHP leda hb he QP
QHF hb he rect QP
Vled leda ledp 0
Dopto ledp ledk DLED
Dclamp ledk leda DREV
QLP ledk low_base low_em QN
QLF low_base low_em 0 QN
RSL low_em 0 91
RBL rect low_base {rb}
{short}
.model DS D(IS=1u N=1.1 RS=.5 BV=40 IBV=1m)
.model DLED D(IS={isled} N=1.6 RS=5)
.model DREV D(IS=2n N=1.8 RS=.5 BV=100 IBV=1u)
.model QN NPN(IS=1e-14 BF=100 VAF=70 BR=5)
.model QP PNP(IS=1e-14 BF=100 VAF=70 BR=5)
.temp {temp}
.control
set wr_singlescale
set wr_vecnames
dc Vindex 0 {stop} {step}
let input_v=v(field_in)
let input_ma=-i(vin)*1000
let led_ma=i(vled)*1000
let rect_v=v(rect)
let high_em_v=v(he)
let high_base_v=v(hb)
let led_a_v=v(leda)
let led_k_v=v(ledk)
let low_em_v=v(low_em)
let low_base_v=v(low_base)
wrdata sweep.tsv {' '.join(VECTORS)}
quit
.endc
.end
'''

def parse(path,direction):
    lines=Path(path).read_text().splitlines()
    header=lines[0].lower().split()
    if len(header)!=11 or header[1:]!=list(VECTORS):raise ValueError(f'bad header: {header}')
    rows=[];sgn=1 if direction=='forward' else -1
    for index,line in enumerate(lines[1:]):
        if not line.strip():continue
        a=list(map(float,line.split()))
        if len(a)!=11 or not all(map(math.isfinite,a)):raise ValueError('invalid row')
        expected=sgn*.03*len(rows)
        if abs(a[0]-sgn*len(rows))>1e-5 or abs(a[1]-expected)>1e-5:raise ValueError('incomplete or displaced sweep')
        rows.append(a)
    if len(rows)!=961:raise ValueError(f'wrong count {len(rows)}')
    return rows

def summary(rows,model):
    rb=MODELS[model][1]
    # Source power includes every branch; base resistor and sense powers calculated from actual voltages.
    # Not a per-transistor SOA calculation. Reverse leakage and BJT breakdown are not vendor validated.
    points={str(v):rows[round(v/.03)][3] for v in (2.97,3.3,4.5,12,24,28.8)} if rows[-1][1]>0 else {}
    return {'points':len(rows),'led_at_V_mA':points,'max_led_mA':max(r[3] for r in rows),'min_led_mA':min(r[3] for r in rows),
            'max_abs_input_mA':max(abs(r[2]) for r in rows),'max_abs_source_W':max(abs(r[1]*r[2]/1000) for r in rows),
            'max_bias_W':max(max(r[6]**2,(r[4]-r[10])**2)/rb for r in rows),
            'max_sense_W':max(max((r[4]-r[5])**2,r[9]**2)/91 for r in rows)}

def run(out,generate_only=False):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True);results=[];failures=[]
    for model,fault,temp,direction in scenarios():
        name=f'{model}_{fault}_{temp}_{direction}';d=out/name;d.mkdir(exist_ok=True)
        (d/'circuit.cir').write_text(deck(model,fault,temp,direction))
        if generate_only:continue
        (d/'sweep.tsv').unlink(missing_ok=True)
        try:
            with (d/'ngspice.log').open('w') as log:
                p=subprocess.run(['ngspice','-b','circuit.cir'],cwd=d,stdout=log,stderr=subprocess.STDOUT,timeout=45)
            logtext=(d/'ngspice.log').read_text(errors='replace')
            if p.returncode or re.search(r'(?im)^\s*(?:PPerror|Error|Fatal|Warning:.*(?:failed|singular))',logtext):
                raise RuntimeError(f'ngspice reported error, exit {p.returncode}')
            rows=parse(d/'sweep.tsv',direction);r=summary(rows,model);results.append(dict(model=model,fault=fault,temp_C=temp,direction=direction,**r))
        except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as exc:
            failures.append({'case':name,'reason':str(exc)})
    report={'scope':'generic model, no physical qualification','generated_cases':len(scenarios()),'executed_cases':len(results),'failed_cases':failures,'validated_points':sum(r['points'] for r in results),'results':results,'production_release':False}
    (out/'matrix.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='results'},indent=2))
    if failures:raise SystemExit(1)
    return report
if __name__=='__main__':run(sys.argv[1], '--generate-only' in sys.argv[2:])
