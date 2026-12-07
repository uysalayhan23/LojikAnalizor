"""Independent audit of downloaded Run10 raw SPICE grids and actual KiCad outputs.
Not a physical qualification. Python standard library only.
"""
import hashlib,itertools,json,math,re,sys
from pathlib import Path
from audit_run9 import audit,net_audit

TEMPS=(-20,25,85)
BASE_MODELS=('r8_original','vf_nominal','stronger_bias')
BASE_FAULTS=('normal','high_short','low_short')
SPLIT_FAULTS=BASE_FAULTS+('high_bias_short','low_bias_short')
COLS='v-sweep input_v input_ma led_ma rect_v high_em_v high_base_v led_a_v led_k_v low_em_v low_base_v'.split()

def read_grid(path,direction):
    lines=Path(path).read_text().splitlines()
    assert lines[0].split()==COLS
    rows=[tuple(map(float,x.split())) for x in lines[1:] if x.strip()]
    assert len(rows)==961
    sign=1 if direction=='forward' else -1
    for i,row in enumerate(rows):
        assert len(row)==11 and all(map(math.isfinite,row))
        assert abs(row[0]-sign*i)<1e-7 and abs(row[1]-sign*i*.03)<1e-6
    return rows

def audit_matrix(root,split):
    root=Path(root);models=('split',) if split else BASE_MODELS;faults=SPLIT_FAULTS if split else BASE_FAULTS
    expect=set(itertools.product(models,faults,TEMPS,('forward','reverse')))
    report=json.loads((root/'matrix.json').read_text());got={}
    for r in report['results']:
        key=(r.get('model','split'),r['fault'],r['temp_C'],r['direction']);assert key not in got;got[key]=r
    assert set(got)==expect and not report['failed_cases'] and not report['production_release']
    assert report['generated_cases']==report['executed_cases']==len(expect)
    summary=[]
    for m,f,t,d in sorted(expect):
        name=f'{f}_{t}_{d}' if split else f'{m}_{f}_{t}_{d}'
        case=root/name;rows=read_grid(case/'sweep.tsv',d);log=(case/'ngspice.log').read_text(errors='replace')
        assert 'No. of Data Rows : 961' in log and 'ngspice-42 done' in log
        assert not re.search(r'(?im)^\s*(?:PPerror|Error|Fatal|Warning:.*(?:failed|singular))',log)
        r=got[(m,f,t,d)]
        maxled=max(x[3] for x in rows);maxinput=max(abs(x[2]) for x in rows)
        assert math.isclose(maxled,r['max_led_mA'],abs_tol=1e-10) and math.isclose(maxinput,r['max_abs_input_mA'],abs_tol=1e-10)
        if split:
            def branch_power(voltage,shorted):
                r2=2400*.01/(2400+.01) if shorted else 2400
                current=voltage/(2400+r2)
                return max(current**2*2400,(current*r2)**2/2400)
            maxbias=max(max(branch_power(x[6],f=='high_bias_short'),branch_power(x[4]-x[10],f=='low_bias_short')) for x in rows)
            assert math.isclose(maxbias,r['max_bias_each_W'],abs_tol=1e-10)
        else:
            rb=2200 if m=='stronger_bias' else 4700
            maxbias=max(max(x[6]**2,(x[4]-x[10])**2)/rb for x in rows)
            assert math.isclose(maxbias,r['max_bias_W'],abs_tol=1e-10)
        result=dict(case=name,model=m,fault=f,temp_C=t,direction=d,points=len(rows),max_led_mA=maxled,max_abs_input_mA=maxinput,max_bias_each_W=maxbias,max_abs_source_W=max(abs(x[1]*x[2])/1000 for x in rows),max_reverse_pass_BE_V=max(max(x[6]-x[5],x[9]-x[10]) for x in rows),max_forward_pass_CE_V=max(max(x[5]-x[7],x[8]-x[9]) for x in rows))
        if d=='forward':
            result['led_at_V_mA']={str(v):rows[round(v/.03)][3] for v in (2.97,3.3,4.5,12,24,28.8)}
            for k,v in result['led_at_V_mA'].items():
                if not split:assert math.isclose(v,r['led_at_V_mA'][k],abs_tol=1e-10)
                elif k=='3.3':assert math.isclose(v,r['led_at_3V3_mA'],abs_tol=1e-10)
        summary.append(result)
    assert {p.parent.name for p in root.glob('*/sweep.tsv')}=={x['case'] for x in summary}
    assert sum(x['points'] for x in summary)==report['validated_points']
    return summary

def run(root,original,local_sch,local_bom):
    root=Path(root);assert (root/'source-head.txt').read_text().strip()=='f912f90a637a829c7f8bf31e897fbe79c3eed37d'
    base=audit_matrix(root/'spice',False);split=audit_matrix(root/'spice_split',True);old=audit(root,original);new=net_audit(root/'R2DTR10','R2DTR10')
    assert new==dict(refs=179,pins=485,connected=461,nc=24,nets=132)
    assert (root/'R2DTR10/R2DTR10.kicad_sch').read_bytes()==Path(local_sch).read_bytes()
    assert (root/'BOM_TR.csv').read_bytes()==Path(local_bom).read_bytes()
    assert hashlib.sha256(Path(local_sch).read_bytes()).hexdigest()=='7d68a410e8d197629e5a1bd0d1a3efa3e99d5fd486c717d82b0dfd8767e2283e'
    statuses=(root/'status.tsv').read_text().splitlines()[1:];oks=[x for x in statuses if x.endswith('COMMAND_OK')];fails=[x.split('\t')[0] for x in statuses if x.endswith('FAIL_OR_BLOCKED')]
    assert len(oks)==30 and set(fails)=={'R3TR_erc','R2DTR_erc','R2DTR10_erc'}
    erc={}
    for rev,count in [('R3TR',20),('R2DTR',4),('R2DTR10',4)]:
        text=(root/rev/(rev+'.erc.txt')).read_text();issues=re.findall(r'^\[([^\]]+)\]',text,re.M);assert issues==['power_pin_not_driven']*count;erc[rev]=count
    mount=(root/'mount/mount.drc.txt').read_text();assert all(x in mount for x in ('Found 0 DRC violations','Found 0 unconnected pads','Found 0 Footprint errors'))
    assert not (root/'R2DTR10_netlist.log').read_text().strip()
    return dict(scope='actual downloaded generic ngspice and KiCad output, no physical qualification',scenarios=len(base)+len(split),points=sum(x['points'] for x in base+split),base=base,split=split,old_cad=old,new_cad=new,local_cloud_schematic_and_bom_equal=True,erc=erc,command_ok=len(oks),command_fail=fails,mount_drc_violations=0,production_release=False)
if __name__=='__main__':print(json.dumps(run(*sys.argv[1:5]),indent=2))
