"""Generic SPICE sweep of separate split-bias candidate (field circuit only)."""
import itertools,json,sys,subprocess,re
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]/'R2DTR'))
from spice_matrix import deck as old_deck,parse,TEMPS
FAULTS=('normal','high_short','low_short','high_bias_short','low_bias_short')

def scenarios():return list(itertools.product(FAULTS,TEMPS,('forward','reverse')))

def deck(fault,temp,direction):
    assert fault in FAULTS
    s=old_deck('vf_nominal',fault if fault in FAULTS[:3] else 'normal',temp,direction)
    assert s.count('RBH hb 0 4700')==s.count('RBL rect low_base 4700')==1
    s=s.replace('RBH hb 0 4700','RBH1 hb bh_mid 2400\nRBH2 bh_mid 0 2400').replace('RBL rect low_base 4700','RBL1 rect bl_mid 2400\nRBL2 bl_mid low_base 2400')
    extra={'high_bias_short':'RSHORT_BH bh_mid 0 .01','low_bias_short':'RSHORT_BL bl_mid low_base .01'}.get(fault,'')
    return s.replace('.model DS',extra+'\n.model DS',1)

def summary(rows,fault):
    def powers(voltage,shorted):
        other=2400*.01/(2400+.01) if shorted else 2400
        i=voltage/(2400+other)
        return max(i*i*2400,(i*other)**2/2400)
    return dict(points=len(rows),led_at_3V3_mA=rows[110][3] if rows[-1][1]>0 else None,max_led_mA=max(r[3] for r in rows),max_abs_input_mA=max(abs(r[2]) for r in rows),max_bias_each_W=max(max(powers(r[6],fault=='high_bias_short'),powers(r[4]-r[10],fault=='low_bias_short')) for r in rows))

def run(out,generate_only=False):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True);results=[];failures=[]
    for fault,temp,direction in scenarios():
        name=f'{fault}_{temp}_{direction}';d=out/name;d.mkdir(exist_ok=True)
        (d/'circuit.cir').write_text(deck(fault,temp,direction))
        if generate_only:continue
        (d/'sweep.tsv').unlink(missing_ok=True)
        try:
            with (d/'ngspice.log').open('w') as log:
                p=subprocess.run(['ngspice','-b','circuit.cir'],cwd=d,stdout=log,stderr=subprocess.STDOUT,timeout=45)
            if p.returncode or re.search(r'(?im)^\s*(?:PPerror|Error|Fatal|Warning:.*(?:failed|singular))',(d/'ngspice.log').read_text(errors='replace')):raise RuntimeError('ngspice error')
            results.append(dict(fault=fault,temp_C=temp,direction=direction,**summary(parse(d/'sweep.tsv',direction),fault)))
        except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as e:failures.append(dict(case=name,reason=str(e)))
    report=dict(scope='generic models, field circuit only, no physical acceptance',generated_cases=len(scenarios()),executed_cases=len(results),validated_points=sum(x['points'] for x in results),failed_cases=failures,results=results,production_release=False)
    (out/'matrix.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='results'},indent=2))
    if failures:raise SystemExit(1)
if __name__=='__main__':run(sys.argv[1],'--generate-only' in sys.argv[2:])
