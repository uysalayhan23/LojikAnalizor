"""R2D-TR: conditional dual independent current limiter, 5..24V nominal only.
No SPICE, physical, temperature or single-fault safety certification.
"""
from pathlib import Path
from itertools import product
import sys,json
sys.path.append(str(Path(__file__).resolve().parents[1]/'R3TR'))
from local_design import design as prior,part,pair,R,Q,T,dip

def design():
    blocks=[]
    for i in range(1,9):
        f=f'F{i}_';p=[]
        def add(ref,val,a,b,foot=R):p.append(pair(ref+str(i),val,f+a,f+b,foot))
        def transistor(ref,val,e,b,c):p.append(part(ref+str(i),val,dict(zip('123',(f+e,f+b,f+c))),Q,names={'1':'E','2':'B','3':'C'}))
        add('JIN','5.08mm terminal','IN','RET',T)
        add('DR','1N5819','RECT','IN','Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal') # K1 A2
        add('RSH','91R 1% 0.25W','RECT','HE')
        add('RBH','4.7k 1% 0.5W','HB','RET','Resistor_THT:R_Axial_DIN0411_L9.9mm_D3.6mm_P12.70mm_Horizontal')
        transistor('QHP','2N5401YBU','HE','HB','LED_A')
        transistor('QHF','2N3906','RECT','HE','HB')
        add('RSL','91R 1% 0.25W','LE','RET')
        add('RBL','4.7k 1% 0.5W','RECT','LB','Resistor_THT:R_Axial_DIN0411_L9.9mm_D3.6mm_P12.70mm_Horizontal')
        transistor('QLP','2N5551BU','LE','LB','LED_K')
        transistor('QLF','2N3904','RET','LE','LB')
        add('DL','1N4148','LED_A','LED_K','Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal') # reverse clamp K1 A2
        p.append(part('UO'+str(i),'PC817',{'1':f+'LED_A','2':f+'LED_K','3':'GND_L','4':'SIG'+str(i)},dip(4)))
        p.append(pair('RP'+str(i),'4.7k','+5V_L','SIG'+str(i)))
        blocks.append(p)
    # Keep previous isolated optical UART and common logic exactly; still unqualified.
    blocks.append(prior()[-1]);return blocks

def screen():
    rows=[]
    # Independent stress endpoints; beta_min is an assumption, not a guaranteed low-current spec.
    # Feedback base current <= resistor branch current / assumed feedback beta, if feedback active.
    for v,vd,vf,vs1,vs2,r1,r2,rb,beta,vc in product((2.97,3.3,4.5,5,10.8,12,19.2,24,28.8),(.15,.45),(1,1.4),(.5,.8),(.5,.8),(90.09,91.91),(90.09,91.91),(4653,4747),(40,200),(.1,.25)):
        head=v-vd-vf-vs1-vs2-2*vc
        ib=v/rb
        i1=vs1/r1+ib/beta;i2=vs2/r2+ib/beta
        # Bound only while at least one complete feedback loop is intact and regulating.
        led_normal=min(i1,i2);led_fault=max(i1,i2)
        rows.append((v,head,led_normal,led_fault,v*led_fault,v*v/rb,(led_fault**2)*max(r1,r2),led_fault+2*ib))
    by={}
    for v in sorted({x[0] for x in rows}):
        rr=[x for x in rows if x[0]==v];by[str(v)]={'corners':len(rr),'min_headroom_V':min(x[1] for x in rr),'negative_headroom_count':sum(x[1]<0 for x in rr),'conditional_led_max_mA':1000*max(x[2] for x in rr),'conditional_one_pass_short_LED_max_mA':1000*max(x[3] for x in rr),'pass_VI_upper_W':max(x[4] for x in rr),'bias_resistor_upper_W':max(x[5] for x in rr),'sense_resistor_upper_W':max(x[6] for x in rr),'input_current_upper_mA':1000*max(x[7] for x in rr)}
    return {'corners':len(rows),'voltage_cases':by,'nominal_range_candidate':'5/12/24V only, 4.5..28.8V screen','3V3_universal_accepted':False,'physical_acceptance':False,'limitations':'Headroom only, no lower LED current guarantee. Fault bound conditional on intact stage regulating, beta assumption; no SOA, dynamics, reverse, resistor shorts or common-cause approval.'}
if __name__=='__main__':print(json.dumps(screen(),indent=2))
