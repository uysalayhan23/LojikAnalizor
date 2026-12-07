"""PC817 receiver sensitivity trade-off, no guaranteed CTR or dynamic qualification."""
import itertools,json,math

def evaluate():
    rows=[]
    for r,if_ma,ctr,c_pf,leak_uA in itertools.product((4700,6800,10000),(1,2,3,5,8),(.1,.2,.3,.5),(100,500,1000),(1,10,50)):
        # Worst independent bounds: VCC max for low, VCC min for high; R tolerance 1%.
        ilow=5.25*.7/(r*.99)*1000
        voff=4.75-leak_uA*1e-6*r*1.01
        # Conservative RC from 0 to 0.6VCC with leakage steady-state; excludes PC817 storage delay.
        rise_us=None if voff<=.6*4.75 else -r*1.01*c_pf*1e-6*math.log(1-.6*4.75/voff)
        rows.append(dict(pullup_ohm=r,led_mA=if_ma,assumed_effective_ctr=ctr,cap_pF=c_pf,leak_uA=leak_uA,sink_required_mA=ilow,low_current_screen=if_ma*ctr>=ilow,off_V=voff,high_screen=voff>=.6*4.75,rc_rise_us=rise_us))
    return {'scope':'assumed effective CTR at actual low VCE, not datasheet CTR guarantee; storage delay excluded','cases':len(rows),'rows':rows,'physical_acceptance':False}
if __name__=='__main__':print(json.dumps(evaluate(),indent=2))
