"""R13 separate selected-fixed-resistor + recovery pulse guard; no physical release."""
import bisect,itertools,json,math,sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]/'R2DTR12'))
from dynamic_guard import design as prior,screen as r12_screen,evolve,crossing,ref,threshold,calibrate
from local_design import pair,part,Q,dip,C
E24=(10,11,12,13,15,16,18,20,22,24,27,30,33,36,39,43,47,51,56,62,68,75,82,91)
VALUES=sorted({i*10**k for i in E24 for k in (0,1,2,3) if 100<=i*10**k<=22000})
# Two soldered resistors, each >=100 ohm; sorted pairs, unique equivalent values.
PAIRS={}
for a,b in itertools.combinations_with_replacement(VALUES,2):
    if 8000<=a+b<=21000: PAIRS.setdefault(a+b,(a,b))
SUMS=sorted(PAIRS)

def nearest(r):
    i=bisect.bisect_left(SUMS,r);s=min(SUMS[max(0,i-1):i+1],key=lambda x:abs(x-r));return PAIRS[s]

def selected_screen():
    result={}
    for side,target in [('low',4.625),('high',5.375)]:
        rows=[];wrong=0
        for z,rt,rb,off,ir1,ir2,inj,fixed in itertools.product((2.40,2.59),(3861,3939),(9900,10100),(-.009,.009),(-.4e-6,.4e-6),(-.4e-6,.4e-6),(-.4e-6,.4e-6),(.99,1.01)):
            vr=ref(z,rt,rb,ir1,ir2);top,bottom=(0,10000*fixed) if side=='low' else (22000*fixed,0)
            want=calibrate(side,target,vr,off,inj,top,bottom);a,b=nearest(want)
            def th(total):return threshold(vr,off,inj,total if side=='low' else top,bottom if side=='low' else total)
            err=abs(th(a+b)-target)
            unmeasured=max(abs(th((a+b)*q)-target) for q in (.99,1.01))
            rows.append(dict(pair=[a,b],target_ohm=want,nominal_error_V=err,unmeasured_error_V=unmeasured))
            wrong+=err>.005
        result[side]=dict(cases=len(rows),nominal_within_5mV=sum(x['nominal_error_V']<=.005 for x in rows),nominal_max_error_V=max(x['nominal_error_V'] for x in rows),unmeasured_max_error_V=max(x['unmeasured_error_V'] for x in rows),required_total_ohm=[min(x['target_ohm'] for x in rows),max(x['target_ohm'] for x in rows)],rows=rows)
    # Measured/calibrated acceptance at +/-5mV and reference drift +/-25mV is inherited conditional R11 budget,
    # NOT automatically proved by E24 selection. Fixed-resistor shorts are not covered by that budget.
    vr=ref(2.495,3900,10000,0,0);l=nearest(calibrate('low',4.625,vr,0,0,0,10000));h=nearest(calibrate('high',5.375,vr,0,0,22000,0));faults=[]
    for name,lv,hv in [('nominal',sum(l),sum(h)),('low_a_short',l[1],sum(h)),('low_b_short',l[0],sum(h)),('high_a_short',sum(l),h[1]),('high_b_short',sum(l),h[0])]:
        a=threshold(vr,0,0,lv,10000);b=threshold(vr,0,0,22000,hv);faults.append(dict(fault=name,low_V=a,high_V=b,unsafe=a<4.5 or b>5.5))
    return dict(result=result,nominal_pairs={'low':l,'high':h},faults=faults,physical_acceptance=False)

def measured_pair(side,target,vr,offset,inj,fixed,inventory,budget=.005):
    """Select two measured distinct resistors; reject if installed threshold not within budget."""
    if side not in ('low','high') or not all(math.isfinite(x) and x>0 for x in inventory) or not 0<budget<=.005:raise ValueError('invalid calibration input')
    if len(inventory)<2:raise ValueError('need two separate resistors')
    def th(a,b):return threshold(vr,offset,inj,a+b if side=='low' else fixed,fixed if side=='low' else a+b)
    error,i,j=min((abs(th(a,b)-target),i,j) for i,a in enumerate(inventory) for j,b in enumerate(inventory) if i<j)
    return dict(indices=[i,j],measured_ohm=[inventory[i],inventory[j]],error_V=error,within_budget=error<=budget,installed_threshold_recheck_required=True)

def fixed_drift(ref_drift,cal_error):
    # Conditional model: measured installed threshold passed at initial temperature.
    result={}
    for side,target in [('low',4.625),('high',5.375)]:
        lo=math.inf;hi=-math.inf;count=0
        for z,rt,rb,off,ir1,ir2,inj,fixed,err in itertools.product((2.40,2.59),(3861,3939),(9900,10100),(-.009,.009),(-.4e-6,.4e-6),(-.4e-6,.4e-6),(-.4e-6,.4e-6),(.99,1.01),(-cal_error,cal_error)):
            vr=ref(z,rt,rb,ir1,ir2);top,bottom=(0,10000*fixed) if side=='low' else (22000*fixed,0)
            selected=calibrate(side,target+err,vr,off,inj,top,bottom)
            if side=='low':top=selected
            else:bottom=selected
            for dz,do,di,di1,di2,drt,drb,dt,db in itertools.product((-ref_drift,ref_drift),(-.005,.005),(-.2e-6,.2e-6),(-.2e-6,.2e-6),(-.2e-6,.2e-6),(.998,1.002),(.998,1.002),(.998,1.002),(.998,1.002)):
                v=threshold(ref(z+dz,rt*drt,rb*drb,ir1+di1,ir2+di2),off+do,inj+di,top*dt,bottom*db)
                lo=min(lo,v);hi=max(hi,v);count+=1
        result[side]=dict(corners=count,range_V=[lo,hi])
    lo,hi=result['low']['range_V'],result['high']['range_V']
    return dict(ref_drift_V=ref_drift,calibration_error_V=cal_error,results=result,static_pass=lo[0]>=4.5 and lo[1]<=4.75 and hi[0]>=5.25 and hi[1]<=5.5,physical_acceptance=False)

def timing_screen():
    # 100k*220nF, illustrative coefficient 0.30..0.65; datasheet typical coefficient not a guaranteed bound.
    values=[k*r*c for k,r,c in itertools.product((.30,.65),(99000,101000),(.198e-6,.242e-6))]
    reset=r12_screen()['timer_reset_ms'][1]/1000
    return dict(corners=len(values),hold_ms=[1000*min(values),1000*max(values)],r12_reset_max_ms=1000*reset,conditional_margin_ms=1000*(min(values)-reset),scope='requires qualified recovery edge, actual pulse width, valid logic rail and adequate discharge drive; not a guaranteed manufacturer pulse-width range',physical_acceptance=False)

def design():
    blocks=prior();b=blocks[-1];by={p['ref']:p for p in b};pairs=selected_screen()['nominal_pairs']
    for tag,num in [('A',101),('B',102)]:
        n=lambda x:x+'_'+tag;p=lambda x:by[x+str(num)];rail=p('RPG')['pins']['1'];gnd=p('RPGD')['pins']['2']
        def rvalue(v):return f'{v}R 1%' if v<1000 else f'{v/1000:g}k 1%'
        for old,base,new,side in [('RVL','RLT','RLS','low'),('RVH','RHB','RHS','high')]:
            a,z=p(old)['pins']['1'],p(old)['pins']['2'];x,y=pairs[side];p(base)['value']=rvalue(x)
            b.remove(p(old));b.append(pair(new+str(num),rvalue(y),a,z))
        # Use spare HCT14 gate to deliver CMOS-level recovery edge to HC123; no raw open-collector direct HC input.
        p('UI')['pins'].update({'13':n('RAW_BAD'),'12':n('RECOVERY')})
        pins=dict(zip(map(str,range(1,17)),(gnd,n('RECOVERY'),rail,None,None,None,None,gnd,gnd,gnd,gnd,None,n('HOLD'),n('MONO_C'),n('MONO_RC'),rail)))
        roles={str(i):('power_in' if i in (8,16) else 'input' if i in (1,2,3,9,10,11) else 'output' if i in (4,5,12,13) else 'passive') for i in range(1,17)}
        names=dict(zip(map(str,range(1,17)),('1A_N','1B','1CLR_N','1Q_N','2Q','2Cx','2RxCx','GND','2A_N','2B','2CLR_N','2Q_N','1Q','1Cx','1RxCx','VCC')))
        b.append(part('UMO'+str(num),'CD74HC123E',pins,dip(16),roles,names=names))
        b.extend([pair('RMO'+str(num),'100k 1%',rail,n('MONO_RC')),pair('CMO'+str(num),'220nF 10% film',n('MONO_C'),n('MONO_RC'),'Capacitor_THT:C_Rect_L7.2mm_W4.5mm_P5.00mm'),pair('CMB'+str(num),'100nF',rail,gnd,C)])
        # Separate open collectors in parallel with original direct paths: no diode OR or output contention.
        for k,collector in [('D',n('DIS_C')),('F',n('PG_WIRED'))]:
            base=n('HOLD_'+k+'_BASE');b.extend([pair('RM'+k+'B'+str(num),'4.7k',n('HOLD'),base),pair('RM'+k+'E'+str(num),'100k',base,gnd),part('QM'+k+str(num),'BC547',{'1':collector,'2':base,'3':gnd},Q,names={'1':'C','2':'B','3':'E'})])
    return blocks

def screen():
    s=selected_screen();return dict(fixed_selection={k:{i:v for i,v in x.items() if i!='rows'} for k,x in s['result'].items()},nominal_pairs=s['nominal_pairs'],fixed_faults=s['faults'],timing=timing_screen(),physical_acceptance=False)
if __name__=='__main__':print(json.dumps(screen(),indent=2))
