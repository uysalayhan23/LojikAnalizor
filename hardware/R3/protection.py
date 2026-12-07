"""R3 candidate: independent field supplies; analytical screening only."""
import json
from itertools import product

# Physical pin numbers; NC explicitly represented. Never join field returns.
FIELD=[
 ('JIN','Phoenix 1715721',{'1':'IN','2':'RET'}),
 ('JP','Phoenix 1715721',{'1':'P5','2':'RET'}),
 ('RA','47k 1% 0.25W',{'1':'IN','2':'MID'}),
 ('RB','47k 1% 0.25W',{'1':'MID','2':'SENSE'}),
 ('RC','10k 1%',{'1':'SENSE','2':'RET'}),
 ('DN','Nexperia BAS70',{'1':'RET','2':None,'3':'SENSE'}),
 ('DP','Nexperia BAS70',{'1':'SENSE','2':None,'3':'P5'}),
 ('RT','270k 1%',{'1':'P5','2':'REF'}),
 ('RF','10k 1%',{'1':'REF','2':'RET'}),
 ('RH','1M 1%',{'1':'OUT','2':'REF'}),
 ('UC','TI TLV1701AIDBVR',{'1':'REF','2':'RET','3':'SENSE','4':'OUT','5':'P5'}),
 ('RU','10k 1%',{'1':'P5','2':'OUT'}),
 ('RBASE','2.2k 1%',{'1':'OUT','2':'BASE'}),
 ('RBE','100k 1%',{'1':'P5','2':'BASE'}),
 ('Q','onsemi 2N3906',{'1':'P5','2':'BASE','3':'LED_SRC'}),
 ('RL','560R 1% 0.25W',{'1':'LED_SRC','2':'LED_A'}),
 ('UO','Sharp PC817',{'1':'LED_A','2':'RET','3':'GND_L','4':'SIG'}),
 ('RP','4.7k 1%',{'1':'+5V_L','2':'SIG'}),
 ('CB','100nF 50V',{'1':'P5','2':'RET'}),
 ('RD','1k 1% 0.25W',{'1':'P5','2':'RET'})]
UART=[('UX','TI TXU0202DCUR',{'1':'MCU_TX','2':'GND_L','3':'ADAPTER_VIO','4':'ADAPTER_RX','5':'ADAPTER_TX','6':'OE','7':'+5V_L','8':'MCU_RX'}),('RE','10k',{'1':'OE','2':'GND_L'}),('SE','manual enable SPST default open',{'1':'+5V_L','2':'OE'}),('CA','100nF',{'1':'ADAPTER_VIO','2':'GND_L'}),('CC','100nF',{'1':'+5V_L','2':'GND_L'}),('RIDA','47k',{'1':'ADAPTER_VIO','2':'ADAPTER_RX'}),('RIDB','47k',{'1':'+5V_L','2':'MCU_RX'})]

def topology():
    rows=[]
    for ch in range(1,9):
        for ref,mpn,pins in FIELD:
            for pin,n in pins.items():
                net=None if n is None else n if n in ('GND_L','+5V_L') else f'SIG{ch}' if n=='SIG' else f'F{ch}_{n}'
                rows.append(dict(ref=f'{ref}{ch}',mpn=mpn,pin=pin,net=net))
    for ref,mpn,pins in UART:
        rows.extend(dict(ref=ref,mpn=mpn,pin=p,net=n) for p,n in pins.items())
    return rows

def threshold(vcc,vo,ra,rb,rc,rt,rf,rh,offset,leak,refbias):
    # Positive leak injects into SENSE; positive refbias injects into REF.
    ref=(vcc/rt+vo/rh+refbias)/(1/rt+1/rf+1/rh)+offset
    return (ra+rb)*(ref*(1/(ra+rb)+1/rc)-leak)

def corners():
    # Independent 1% resistor endpoints; +/-5.5mV offset, +/-20nA reference bias.
    # Net input leakage +/-2.02uA is a stress assumption, not a guaranteed diode bound.
    for vcc,mask,offset,leak,refbias,low,highloss in product((4.75,5.25),range(64),(-.0055,.0055),(-2.02e-6,2.02e-6),(-20e-9,20e-9),(0,.9),(0,.05)):
        r=[v*(1.01 if mask>>i&1 else .99) for i,v in enumerate((47000,47000,10000,270000,10000,1000000))]
        yield threshold(vcc,vcc-highloss,*r,offset,leak,refbias),threshold(vcc,low,*r,offset,leak,refbias)

def screen():
    c=list(corners());rise,fall=zip(*c)
    # LED branch has its own field supply; no signal-powered pass transistor.
    led=[(v-vf-sat)/r for v,vf,sat,r in product((4.75,5.25),(1.,1.4),(.05,.25),(554.4,565.6))]
    fault_i=5.25/554.4 # LED AND switching transistor short; resistor intact.
    base_min=(4.75-.85-.9)/2222-.85/99000 # conditional on assumed VOL
    sink_max=(5.25-.65)/2178+5.25/9900+5.25/990000
    # Conservative magnitude bound ignoring clamp voltages, at least one input resistor intact.
    normal_fault=28.8/(2*46530);single_fault=28.8/46530
    return dict(scope='analytical candidate; all physical gates open',corner_count=len(c),rise_V=[min(rise),max(rise)],fall_V=[min(fall),max(fall)],min_hysteresis_V=min(a-b for a,b in c),led_mA=[min(led)*1000,max(led)*1000],led_branch_short_mA=fault_i*1000,led_resistor_W_when_led_and_Q_short=5.25**2/554.4,input_clamp_bound_mA=normal_fault*1000,single_input_resistor_short_bound_mA=single_fault*1000,intact_resistor_max_W=28.8**2/46530,off_rail_bleed_bound_V=single_fault*1010,base_drive_min_mA=base_min*1000,comparator_sink_bound_mA=sink_max*1000,field_supply_required=True,physical_acceptance=False)

def uart_state(a,b,enable):
    # Policy, not a TXU analog or timing model. 0.1..1.1V is undefined region.
    if not (0<=a<=5.5 and 0<=b<=5.5):return 'INHIBIT_UNQUALIFIED'
    if not enable or min(a,b)<.1:return 'HIGH_Z_EXPECTED'
    if not (1.1<=a<=5.5 and 4.5<=b<=5.5):return 'INHIBIT_UNQUALIFIED'
    return 'ENABLED_CANDIDATE'

def switch_state(usb,ext):
    return 'FORBIDDEN_OVERLAP' if usb and ext else 'USB' if usb else 'EXT' if ext else 'OFF'

if __name__=='__main__':print(json.dumps(screen(),indent=2))
