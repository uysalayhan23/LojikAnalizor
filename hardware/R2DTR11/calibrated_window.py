"""R11 conditional, calibrated UART window. Static model; not startup or physical safety proof."""
import itertools,json
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).resolve().parents[1]/'R2DTR10'))
from design_r10 import design as prior
from local_design import part,pair,R

TRIM='Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical'
def design():
    blocks=prior();by={p['ref']:p for p in blocks[-1]}
    for tag,num in [('A',101),('B',102)]:
        n=lambda s:s+'_'+tag
        def p(s):return by[s+str(num)]
        # Independent lower/upper calibration; wiper strapped to the end.
        p('RRT')['value']='3.9k 1%';p('RZ')['value']='470R 1%';p('RLT').update(value='12k 1%',pins={'1':p('RLT')['pins']['1'],'2':n('LOW_TRIM')})
        p('RHT')['value']='22k 1%';p('RHB').update(value='8.2k 1%',pins={'1':n('HIGH_SENSE'),'2':n('HIGH_TRIM')})
        ground=p('RLB')['pins']['2']
        blocks[-1].extend([part('RVL'+str(num),'10k 3296W trim',{'1':n('LOW_TRIM'),'2':n('LOW_SENSE'),'3':n('LOW_SENSE')},TRIM),part('RVH'+str(num),'5k 3296W trim',{'1':n('HIGH_TRIM'),'2':ground,'3':ground},TRIM)])
    return blocks

def ref(z,rt,rb,i1,i2):
    return (z/rt+i1+i2)/(1/rt+1/rb)
def threshold(vref,offset,inj,top,bottom):
    return (vref+offset)*(1+top/bottom)-inj*top

def calibrate(side,target,vref,offset,inj,top,bottom):
    if side=='low':return (target-vref-offset)/((vref+offset)/bottom-inj)-top
    return (vref+offset)*top/(target-vref-offset+inj*top)-bottom

def screen(ref_drift=.034,cal_error=.01):
    if not 0<=ref_drift<=.1 or not 0<=cal_error<=.05:raise ValueError("invalid stress budget")
    initial=0;unreachable=0;lo=[];hi=[];settings={'low':[],'high':[]};cm=[]
    # Initial tolerances incl independent comparator input currents and 10% pot tolerance.
    # Drift bounds are conditional engineering budgets, NOT verified lot specifications.
    for side,base_top,base_bottom,nom_trim,target,out in [('low',12000,10000,10000,4.625,lo),('high',22000,8200,5000,5.375,hi)]:
        for z,rt,rb,off,ir1,ir2,inj,tf,bf,avail,err in itertools.product((2.40,2.59),(3861,3939),(9900,10100),(-.009,.009),(-.4e-6,.4e-6),(-.4e-6,.4e-6),(-.4e-6,.4e-6),(.99,1.01),(.99,1.01),(.9,1.1),(-cal_error,cal_error)):
            initial+=1;top=base_top*tf;bottom=base_bottom*bf;vr=ref(z,rt,rb,ir1,ir2)
            trim=calibrate(side,target+err,vr,off,inj,top,bottom)
            if not 0<=trim<=nom_trim*avail:unreachable+=1;continue
            settings[side].append(trim)
            for dz,do,di,diref,drt,drb,dt,db,dp in itertools.product((-ref_drift,ref_drift),(-.005,.005),(-.2e-6,.2e-6),(-.2e-6,.2e-6),(.998,1.002),(.998,1.002),(.998,1.002),(.998,1.002),(.995,1.005)):
                v2=ref(z+dz,rt*drt,rb*drb,ir1+diref,ir2+diref)
                a=top*dt+(trim*dp if side=='low' else 0);b=bottom*db+(trim*dp if side=='high' else 0)
                out.append(threshold(v2,off+do,inj+di,a,b));cm.append(4.5-2-v2-abs(off+do))
    ranges={'low':[min(lo),max(lo)],'high':[min(hi),max(hi)]}
    return dict(ref_drift_V=ref_drift,cal_error_V=cal_error,initial_cases=initial,unreachable=unreachable,drift_cases=len(lo)+len(hi),thresholds_V=ranges,trim_ohm={k:[min(v),max(v)] for k,v in settings.items()},reference_feed_min_mA=1000*((4.5-2.624)/474.7-2.624/(3861*.998+9900*.998)-1e-6),common_mode_margin_at_4_5V=min(cm),static_window_pass=unreachable==0 and min(lo)>=4.5 and max(lo)<=4.75 and min(hi)>=5.25 and max(hi)<=5.5,physical_acceptance=False,scope='calibrated static conditional drift screen; no startup, chatter, output or single fault approval')
if __name__=='__main__':print(json.dumps(screen(),indent=2))
