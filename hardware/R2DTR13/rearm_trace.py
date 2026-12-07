"""Conditional sampled rearm model, not actual propagation or hardware measurement."""
import csv,json,sys,math
from pathlib import Path
from fixed_rearm import evolve,timing_screen

def trace(events,hold_s,step=.00005,trigger_ok=True):
    if hold_s<0 or step<=0:raise ValueError('invalid time')
    t=0.;v=.1;good=False;raw_prev=False;until=0.;rows=[]
    for raw,duration in events:
        steps=round(duration/step)
        if abs(steps*step-duration)>1e-10:raise ValueError('event not on grid')
        if raw and not raw_prev and trigger_ok:until=t+hold_s
        raw_prev=raw
        for _ in range(steps):
            if v>=1.7:good=True
            elif v<=1.:good=False
            hold=t<until-1e-12;discharge=not raw or hold
            rows.append(dict(t_ms=round(t*1000,6),raw_good=int(raw),hold=int(hold),timer_V=v,timer_good=int(good),enabled=int(raw and not hold and good)))
            v=evolve(v,step,5,100000,1000000,1e-6,0,1000 if discharge else None,.15);t+=step
    return rows

def run(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);hold=timing_screen()['hold_ms'][0]/1000
    scenarios={'startup':([(False,.010),(True,.150)],True),'short_dip':([(True,.120),(False,.0001),(True,.100)],True),'long_dip':([(True,.120),(False,.005),(True,.100)],True),'chatter':([(True,.005),(False,.005)]*20,True),'missed_trigger':([(True,.120),(False,.0001),(True,.100)],False),'repeated_dips':([(True,.120),(False,.0001),(True,.002),(False,.0001),(True,.100)],True)}
    results={}
    for name,(events,ok) in scenarios.items():
        rows=trace(events,hold,trigger_ok=ok)
        assert all(not x['enabled'] for x in rows if not x['raw_good'] or x['hold'])
        with (out/(name+'.csv')).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        results[name]=dict(samples=len(rows),enable_transitions_ms=[x['t_ms'] for i,x in enumerate(rows) if x['enabled'] and (not i or not rows[i-1]['enabled'])],enabled_samples=sum(x['enabled'] for x in rows),assumed_trigger_ok=ok)
    summary=dict(hold_s=hold,samples=sum(x['samples'] for x in results.values()),results=results,physical_acceptance=False,scope='stipulated raw transitions, valid 5V rail, ideal trigger/retrigger and discharge, 50us grid; missed-trigger negative retained; actual retrigger limit/startup unknown')
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');return summary
if __name__=='__main__':print(json.dumps(run(sys.argv[1]),indent=2))
