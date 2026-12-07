"""Piecewise RC and Schmitt-state analysis, externally stipulated raw comparator states."""
import csv,json,sys
from pathlib import Path
from dynamic_guard import evolve,permit,screen

def trace(events,step=.00005):
    # Fixed 5V, nominal RC, assumed ideal saturated discharge and Schmitt thresholds.
    # Raw comparator decision is an input, not computed from power or proven on hardware.
    t=0.;v=.10;good=False;rows=[]
    for raw,duration in events:
        steps=round(duration/step)
        if abs(steps*step-duration)>1e-10:raise ValueError('event must align with step')
        for _ in range(steps):
            if v>=1.7:good=True
            elif v<=1.0:good=False
            rows.append(dict(t_ms=round(t*1000,6),raw_good=int(raw),timer_V=v,timer_good=int(good),enabled=int(permit(raw,good,5)=='ENABLE_CANDIDATE')))
            v=evolve(v,step,5,100000,1000000,1e-6,0,None if raw else 1000,.15);t+=step
    return rows

def run(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    patterns={'startup':[(False,.010),(True,.100)],'short_dip':[(True,.100),(False,.0001),(True,.020)],'long_dip':[(True,.100),(False,.005),(True,.100)],'chatter':[(True,.005),(False,.005)]*20}
    summary={}
    for name,events in patterns.items():
        rows=trace(events);assert all(not x['enabled'] for x in rows if not x['raw_good'])
        with (out/(name+'.csv')).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        summary[name]=dict(samples=len(rows),enabled_samples=sum(x['enabled'] for x in rows),first_enable_ms=next((x['t_ms'] for x in rows if x['enabled']),None),enable_transitions=[x['t_ms'] for i,x in enumerate(rows) if x['enabled'] and (not i or not rows[i-1]['enabled'])])
    # Conditional driver stress: HCT14 VOH >=3.84V at 4mA, assumed VBE <=0.9V.
    base_min=(3.84-.9)/4747-.9/99000
    drive=dict(base_min_mA=base_min*1000,discharge_collector_upper_mA=5.5/990*1000,conditional_discharge_forced_beta=(5.5/990)/base_min,raw_bad_two_base_load_upper_mA=2*5.5/4653*1000,stored_cap_clamp_upper_mA=5.5/9900*1000)
    result=dict(scope='ideal raw decisions, fixed rated 5V, discrete time trace; actual propagation and brownout not qualified',patterns=summary,total_samples=sum(x['samples'] for x in summary.values()),driver_screen=drive,physical_acceptance=False)
    (out/'sequence-summary.json').write_text(json.dumps(result,indent=2)+'\n');return result
if __name__=='__main__':print(json.dumps(run(sys.argv[1]),indent=2))
