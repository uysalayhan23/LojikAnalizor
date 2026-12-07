"""R14 simpler isolated manual-service candidate; not automatic protection or release."""
import itertools,json,math,re,sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]/'R2DTR10'))
from design_r10 import design as split_design
from dual_limit import design as simple_design
from local_design import pair,H

def design():
    # Keep the actual Run10 split-bias field circuit; discard only the experimental
    # UART window in this separate candidate. Previous revisions remain intact.
    blocks=split_design()[:8]+simple_design()[-1:]
    b=blocks[-1];by={p['ref']:p for p in b}
    for tag,rail,gnd,rx in [('A','ADAPTER_5V','GND_A','ADAPTER_RX'),('B','+5V_L','GND_L','MCU_RX')]:
        # Local receive side belongs to the opposite optical transmitter.
        other='B' if tag=='A' else 'A'
        raw='RX_OPT_'+tag;mid='RX_LINK_'+tag
        by['UX'+other]['pins']['6']=raw
        by['RPU'+other]['pins']['2']=raw
        b.extend([pair('JR'+tag,'RX link default open',raw,mid,H.format(2)),pair('RISO'+tag,'220R 1%',mid,rx),pair('RIDLE'+tag,'10k 1%',rail,rx),pair('RDIS'+tag,'2.2k 1% 0.25W',rail,gnd)])
    for p in b:
        ref=p['ref']
        if ref=='JUSB':p['ref']='J11'
        elif re.fullmatch('[A-Z]+[AB]',ref):p['ref']=ref[:-1]+('101' if ref[-1]=='A' else '102')
    return blocks

def screen():
    # Vishay 84732: recommended IF 5..15mA, VCC 4.5..5.5V,
    # VOL<=.6V at 13mA, IOH<=10uA under specified test conditions.
    # Extrapolation to our load/VF and worst temperature is a conditional screen.
    cases=[]
    for v,rl,ri,rs,vf,sat,leak,cap in itertools.product((4.75,5.25),(990,1010),(9900,10100),(217.8,222.2),(1.1,1.8),(.05,.3),(0,50e-6),(50e-12,500e-12)):
        imin=(v-vf-sat)/333.3;imax=(v-vf-sat)/326.7
        # Signed leakage from receiver (positive sink, negative source), independent worst low.
        low=.6+(v-.6)/ (ri+rs)*rs+leak*rs
        sink=v/rl+v/(ri+rs)+leak
        effective=1/(1/rl+1/(ri+rs))
        high=v-(10e-6+leak)*(rl+rs) # deliberately conservative series-drop bound
        # Lumped total capacitance at RX, Rth upper bound (ignore parallel idle resistor).
        rth=rl+rs;target=.7*v
        rise=-rth*cap*math.log((high-target)/high) if high>target>0 else None
        cases.append(dict(led_min_mA=imin*1000,led_max_mA=imax*1000,rx_low_V=low,sink_mA=sink*1000,rx_high_V=high,rc_rise_us=rise*1e6 if rise is not None else None,effective_pullup_ohm=effective))
    bleeder=[]
    for v,r,c in itertools.product((4.75,5.25),(2178,2222),(80e-6,121e-6)):
        bleeder.append(dict(seconds_to_0_3V=r*c*math.log(v/.3),energy_mJ=.5*c*v*v*1000,power_mW=v*v/r*1000))
    return dict(cases=len(cases),led_mA=[min(x['led_min_mA'] for x in cases),max(x['led_max_mA'] for x in cases)],max_rx_low_V=max(x['rx_low_V'] for x in cases),min_rx_high_V=min(x['rx_high_V'] for x in cases),max_sink_mA=max(x['sink_mA'] for x in cases),max_rc_rise_us=max(x['rc_rise_us'] for x in cases),pullup_range_ohm=[min(x['effective_pullup_ohm'] for x in cases),max(x['effective_pullup_ohm'] for x in cases)],bit_us=1e6/115200,bleeder_cases=len(bleeder),max_discharge_to_0_3_s=max(x['seconds_to_0_3V'] for x in bleeder),max_stored_energy_mJ=max(x['energy_mJ'] for x in bleeder),max_bleeder_mW=max(x['power_mW'] for x in bleeder),scope='rated stable rails; assumed LED VF, transistor saturation, receiver leakage/cap; RC only excludes optocoupler/driver propagation; discharge assumes no external source/backfeed',physical_acceptance=False)

def policy(a_v,b_v,a_tx,b_tx,a_rx,b_rx,source_transition=False):
    """Administrative service checklist, not executable hardware inhibition."""
    links=(a_tx,b_tx,a_rx,b_rx)
    if source_transition or not (4.75<=a_v<=5.25 and 4.75<=b_v<=5.25):
        return 'BLOCKED_LINKS_PRESENT' if any(links) else 'DISCONNECTED'
    return 'BENCH_CANDIDATE' if all(links) else 'INCOMPLETE_LINKS'

def fault_matrix():
    result=[]
    for a,b,links,transition in itertools.product((0,4.49,4.75,5,5.25,5.51), (0,4.49,4.75,5,5.25,5.51),itertools.product((False,True),repeat=4),(False,True)):
        result.append(dict(a_V=a,b_V=b,links=links,source_transition=transition,status=policy(a,b,*links,transition)))
    return result
if __name__=='__main__':print(json.dumps(screen(),indent=2))
