"""Synthetic fixtures test the capture reader ONLY; never electrical evidence."""
import csv, io, json, copy, sys
from pathlib import Path
from la08_capture208 import GRAPH, CHANNELS, graph_file, mapping, sha, evaluate
raw=graph_file(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
def fixture(domain,scenario):
    s=io.StringIO();w=csv.writer(s,lineterminator='\n');w.writerow(('t_s',*CHANNELS))
    for k in range(101):
        t=k*50e-9;post=k>=30;settled=k>=70
        if scenario=='startup':
            rail=5 if settled else (4.5 if post else 0);enable=5 if settled else 0;pg=enable;buck=5 if post else 0
        else:
            rail=0 if settled else 5;enable=0 if post else 5;pg=enable;buck=(0 if scenario=='collapse' else 12.5) if post else 5
        w.writerow((format(t,'.12g'),buck,5 if (not post or scenario!='collapse') else 0,rail,rail,5 if scenario=='startup' or not post else 0,5 if scenario in ('startup','stuck_enable') or not post else 0,pg,enable,.1,.1,5 if rail else 0))
    tr=s.getvalue().encode();mp=mapping(raw,domain)
    m=dict(domain=domain,kind='SYNTHETIC_SELFTEST',scenario=scenario,graph_sha256=GRAPH,trace_sha256=sha(tr),reference=mp['reference'],mapping=mp,selector='USB' if domain=='L' else 'N/A',instrument='synthetic parser fixture, not actual instrument',uncertainty={k:.001 for k in CHANNELS},bandwidth_hz=100e6,window_start_s=0,event_s=1.5e-6,settled_start_s=3.5e-6,window_end_s=5e-6)
    # zero-voltage samples would guardband below 0; choose small positive values for the passing fixture.
    text=tr.decode();lines=text.splitlines();adjusted=[lines[0]]
    for line in lines[1:]:
        fields=line.split(',')
        for j in (3,4):
            if float(fields[j])==0:fields[j]='0.002'
        adjusted.append(','.join(fields))
    tr=('\n'.join(adjusted)+'\n').encode();m['trace_sha256']=sha(tr)
    if scenario=='stuck_enable':m['fault_injection']='B_ARM_Q_HELD_HIGH'
    return m,tr
results=[]
def check(name,fn):
    try:ok=bool(fn());results.append(dict(name=name,pass_selftest=ok))
    except Exception as e:results.append(dict(name=name,pass_selftest=False,error=str(e)))
def rejects(m,t,r=raw):
    try:evaluate(r,m,t);return False
    except (ValueError,KeyError):return True
for domain in ('L','A'):
    for case in ('startup','overvoltage','collapse','stuck_enable'):
        m,t=fixture(domain,case);check(domain+'_'+case,lambda:evaluate(raw,m,t)['all_sample_screens'])
m,t=fixture('L','overvoltage')
def modify(col,value,k=35):
    lines=t.decode().splitlines();f=lines[k+1].split(',');f[col]=str(value);lines[k+1]=','.join(f);q=('\n'.join(lines)+'\n').encode();mm=copy.deepcopy(m);mm['trace_sha256']=sha(q);return mm,q
for name,col,v,target in [('overshoot',3,5.26,'raw'),('guardband',4,5.2495,'final'),('sequence',8,5,'sequence_observed'),('saturation',10,2.7,'inductor_a'),('negative_input',2,-15.1,'filtered')]:
    mm,q=modify(col,v);check(name,lambda:not evaluate(raw,mm,q)['checks'][target]['pass_screen'])
mm,q=modify(4,'NaN');check('nan',lambda:rejects(mm,q))
mm,q=modify(0,0);check('nonmonotonic_time',lambda:rejects(mm,q))
mm=copy.deepcopy(m);mm['trace_sha256']='0'*64;check('trace_hash',lambda:rejects(mm,t))
mm=copy.deepcopy(m);mm['mapping']['voltage']['final']='WRONG';check('wrong_pin',lambda:rejects(mm,t))
mm=copy.deepcopy(m);mm['reference']='GND_A';check('cross_domain_reference',lambda:rejects(mm,t))
mm=copy.deepcopy(m);mm['bandwidth_hz']=1e6;check('low_bandwidth',lambda:rejects(mm,t))
lines=t.decode().splitlines();q=('\n'.join(lines[:30]+lines[34:])+'\n').encode();mm=copy.deepcopy(m);mm['trace_sha256']=sha(q);check('sample_gap',lambda:rejects(mm,q))
check('wrong_graph',lambda:rejects(m,t,raw+b' '))
check('no_physical_pass',lambda:evaluate(raw,m,t)['physical_acceptance']=='NOT_ESTABLISHED')
# 209 regressions: safe-looking traces without the named excitation or arm state must fail.
def edit_fixture(domain,case,col,value,window):
    mm,q=fixture(domain,case);lines=q.decode().splitlines()
    for k in range(101):
        if window(k):
            f=lines[k+1].split(',');f[col]=str(value);lines[k+1]=','.join(f)
    q=('\n'.join(lines)+'\n').encode();mm['trace_sha256']=sha(q);return mm,q
for domain in ('L','A'):
    for case,col,value,window,target in [('overvoltage',1,5,lambda k:k>=30,'overvoltage_source_after'),('collapse',1,5,lambda k:k>=30,'collapse_source_after'),('startup',1,5,lambda k:k<30,'cold_source_before'),('startup',8,0,lambda k:k>=70,'settled_enable_high'),('stuck_enable',6,0,lambda k:k>=30,'stuck_b_arm_observed'),('overvoltage',8,0,lambda k:k<30,'pre_enable_high')]:
        mm,q=edit_fixture(domain,case,col,value,window);check(domain+'_'+case+'_'+target,lambda:not evaluate(raw,mm,q)['checks'][target]['pass_screen'] and not evaluate(raw,mm,q)['all_sample_screens'])
    mm,q=fixture(domain,'stuck_enable');del mm['fault_injection'];check(domain+'_stuck_injection_label',lambda:rejects(mm,q))
mm,q=fixture('L','startup');(out/'SYNTHETIC_META.json').write_text(json.dumps(mm,indent=2)+'\n');(out/'SYNTHETIC_TRACE.csv').write_bytes(q);(out/'SYNTHETIC_RESULT.json').write_text(json.dumps(evaluate(raw,mm,q),indent=2)+'\n')
report=dict(status='SOFTWARE_SELFTEST_ONLY',review_revision=209,passed=sum(r['pass_selftest'] for r in results),total=len(results),results=results,physical_measurements=0,native_electrical_runs=0,production='BLOCKED')
(out/'SELFTEST208.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));sys.exit(0 if report['passed']==report['total'] else 1)
