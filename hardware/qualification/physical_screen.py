"""Analytical engineering screens, NOT device qualification or test authorization."""
import json, math
from itertools import product

def sink_required(vcc, pullup, vil_fraction=.3):
    if vcc<=0 or pullup<=0 or not 0<vil_fraction<1:raise ValueError('invalid operating assumptions')
    return vcc*(1-vil_fraction)/pullup

def fault_short(v, vd, vf, rs, series=0):
    if min(v,vd,vf,series)<0 or rs<=0:raise ValueError('invalid assumptions')
    i=max(0,v-vd-vf)/(rs+series)
    return i,i*i*rs,i*i*series

def series_tradeoff(v_hi=28.8,v_lo=3.3,vd_min=.15,vf_min=1.,rs_min=99,limit=.01,if_target=.005):
    # Optimistic DC fault branch: Qpass C-E short, LED and series diode forward.
    # Ignore base/feedback branch and real semiconductor I-V dependence.
    needed=max(0,(v_hi-vd_min-vf_min)/limit-rs_min)
    # Even granting ZERO LED, diode, transistor and sense voltage drops, this is an upper bound.
    allowed=v_lo/if_target
    return {'min_added_R_ohm_fault':needed,'optimistic_max_added_R_ohm_3V3':allowed,'compatible':needed<=allowed}

def supply_margin(source_min,rail_min,copper_drop):
    return source_min-rail_min-copper_drop

def screen():
    cases=[]
    for v,vd,vf,rs in product((24,28.8),(.15,.45),(1.,1.4),(99,101)):
        i,p,_=fault_short(v,vd,vf,rs)
        cases.append(dict(v=v,vd=vd,vf=vf,rs=rs,i_A=i,rs_W=p))
    sink=sink_required(5.25,4700*.99)
    return {'scope':'illustrative analytical screening, physical acceptance OPEN',
            'pc817':{'assumed_VCC_max':5.25,'pullup_min_ohm':4700*.99,'assumed_VIL_fraction':.3,'required_sink_mA':sink*1000,'effective_ctr_percent_at_assumed_4_83mA':100*sink/.00483,'guaranteed_ctr_at_low_VCE_temperature_aging':False},
            'fault':{'cases':cases,'max_i_A':max(x['i_A'] for x in cases),'max_rs_W':max(x['rs_W'] for x in cases),'series_tradeoff':series_tradeoff(),'fault_qualified':False},
            'supply':{'source_min_assumed':4.75,'rail_min_design_target':4.5,'usb_remaining_budget_V':supply_margin(4.75,4.5,.07197496696650911),'ext_remaining_budget_V':supply_margin(4.75,4.5,.059631314652642445),'physical_qualified':False},
            'uart':{'ordinary_input_absmax_relative_VCC':.5,'vcc_off_assumed':0,'adapter_high_example_V':5,'exceeds_absmax_example':True,'recommendation':'No powered UART on unpowered carrier; qualified Ioff buffer and interlock candidate, not implemented.'}}
if __name__=='__main__':print(json.dumps(screen(),indent=2))
