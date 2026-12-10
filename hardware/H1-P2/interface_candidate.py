"""H1-P2 review-only U9/J9 and external isolated power candidate; not for build.
Use: python interface_candidate.py BASE.json NEW_OUTPUT_DIR
BASE can be full R19A blocks or the explicitly limited source extract.
"""
import copy, csv, json, sys
from itertools import product
from pathlib import Path

U9_NAMES = 'TXO RXI RST GND D2 D3 D4 D5 D6 D7 D8 D9 RAW GND RST VCC A3 A2 A1 A0 D13 D12 D11 D10'.split()
U9_NETS = {str(i): None for i in range(1,25)}
U9_NETS.update({'1':'MCU_TX','2':'MCU_RX','4':'GND_L','16':'+5V_L',**{str(i+4):'SIG'+str(i) for i in range(1,9)}})
J9 = dict(zip('1234',('ADAPTER_5V','GND_A','ADAPTER_TX','ADAPTER_RX')))
EXPECTED = {'U9':U9_NETS,'J9':J9,'J11':{'1':'USB_5V','2':'GND_L'},'J10':{'1':'EXT_5V','2':'GND_L'},'SW9':{'1':'USB_5V','2':'+5V_L','3':'EXT_5V'}}
UB = {'1':'OE_N_A','2':'ADAPTER_TX','3':'TX_LOCAL_A','7':'GND_A','14':'ADAPTER_5V'}

def design(blocks):
    """Separate overlay: only connector housing and A-side buffer input change."""
    out=copy.deepcopy(blocks); allparts=[p for b in out for p in b]
    by={p['ref']:p for p in allparts}
    if len(by)!=len(allparts): raise ValueError('duplicate ref')
    for ref,pins in EXPECTED.items():
        if by[ref]['pins']!=pins: raise ValueError('wrong interface '+ref)
    if by['J9']['foot']!='Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical': raise ValueError('wrong J9 footprint')
    if by['UB101']['value']!='SN74LV125AN' or any(by['UB101']['pins'].get(k)!=v for k,v in UB.items()): raise ValueError('wrong guard input')
    if any(x in by for x in ('U901','C901')) or any('TX_TTL_A' in p['pins'].values() for p in allparts): raise ValueError('candidate collision')
    by['J9']['foot']='Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical'
    by['J9']['value']='JST B4B-XH-A (candidate)'
    by['UB101']['pins']['2']='TX_TTL_A'
    logic=next(b for b in out if by['UB101'] in b)
    logic.extend([{'ref':'U901','value':'SN74AHCT1G125DCKR','pins':dict(zip('12345',('GND_A','ADAPTER_TX','GND_A','TX_TTL_A','ADAPTER_5V'))),'foot':'Package_TO_SOT_SMD:SOT-353_SC-70-5','names':dict(zip('12345',('OE_N','A','GND','Y','VCC'))),'roles':{'1':'input','2':'input','4':'output','5':'power_in','3':'power_in'}}, {'ref':'C901','value':'100nF (candidate)','pins':{'1':'ADAPTER_5V','2':'GND_A'},'foot':'OPEN','names':{},'roles':{}}])
    # Isolated external module only. No direct USB-port power budget asserted.
    external=[{'ref':'PS901','value':'TMR 3-0511','pins':{'1':'VIN_RET','2':'VIN_FUSED','3':None,'5':None,'6':'USB_5V','7':'GND_L','8':None}}, {'ref':'F901','value':'2A slow-blow candidate; MPN/coordination OPEN','pins':{'1':'VIN_DC','2':'VIN_FUSED'}}, {'ref':'J901','value':'4.5-9V DC input; source and connector OPEN','pins':{'1':'VIN_DC','2':'VIN_RET'}}]
    return out,external


def uart():
    rows=[]
    for rail in (4.75,5.,5.25):
        rows.append(dict(rail_V=rail,original_high_margin_V=round(3.2-.7*rail,6),original_low_margin_V=round(.3*rail-.6,6),ttl_input_high_margin_V=1.2,ttl_input_low_margin_V=.2,buffer_conditional_high_margin_V=round(4.4-.7*rail,6)))
    return {'corners':rows,'ftdi_min_supply_V':4.25,'ftdi_max_load_mA':75,'suspend_max_load_mA':2.5,'rail_min_target_V':4.75,'adapter_release':'BLOCKED: rail, suspend current, timing, partial rail and fit','ahct_high_basis':'4.4V at 4.5V VCC and -50uA; conditional cross-point screen, not guaranteed across supply','physical_acceptance':False}


def rail():
    rows=[]
    # Add full 50mV p-p as conservative amplitude; additive datasheet screen, not dynamic guarantee.
    for temp,i,r in product((-40,25,70,85),(.05,.1,.2),(.05,.1,.2)):
        delta=5*(.01+.002+.005+abs(temp-25)*.0002)+.05
        lower=5-delta-i*r; upper=5+delta
        max_i=.6*max(0,1-.033*max(0,temp-70))
        rows.append(dict(temp_C=temp,load_A=i,path_ohm=r,lower_V=round(lower,6),upper_V=round(upper,6),max_thermal_A=round(max_i,6),within_model=lower>=4.75-1e-9 and upper<=5.25+1e-9 and i<=max_i,rcb_110mohm_lower_V=round(lower-i*.11,6)))
    return {'rows':rows,'input_range_V':[4.5,9.0],'output_nominal_A':.6,'input_full_load_max_A_at_nominal':.81,'functional_isolation_test_Vdc_60s':1600,'physical_acceptance':False,'rcb_option':'NOT_APPLIED: 110mohm is at 5V/200mA only; not a guarantee over all corners'}


def faults():
    # Direct-wire/short graph, NOT a complete semiconductor conduction model.
    # Worst-case converter input return shares PC ground; isolated output does not.
    base=[('PC_GND','GND_A'),('PC_GND','VIN_RET'),('USB_5V','+5V_L')]
    cases={'separated_candidate':[],
           'direct_pro_mini_programming_header':[('GND_A','GND_L'),('ADAPTER_5V','+5V_L'),('ADAPTER_TX','MCU_RX')],
           'J11_nonisolated_PC_USB_return':[('PC_GND','GND_L')],
           'J10_unselected_common_PC_return':[('PC_GND','GND_L')],
           'external_ground_clip':[('GND_A','GND_L')],
           'PS901_barrier_short':[('VIN_RET','GND_L')],
           'J9_miswire_to_local_rail':[('ADAPTER_5V','+5V_L')],
           'J9_signal_bypass':[('ADAPTER_TX','MCU_RX')],
           'SW9_weld_overlap':[('EXT_5V','+5V_L')]}
    targets=[('GND_A','GND_L'),('ADAPTER_5V','+5V_L'),('ADAPTER_TX','MCU_RX'),('USB_5V','EXT_5V')]
    def connected(edges,a,b):
        seen={a};todo=[a]
        while todo:
            n=todo.pop()
            for x,y in edges:
                if y==n:x,y=y,x
                if x==n and y not in seen:seen.add(y);todo.append(y)
        return b in seen
    rows=[]
    for case,edges in cases.items():
        paths=[list(pair) for pair in targets if connected(base+edges,*pair)]
        rows.append(dict(case=case,bridge=bool(paths),paths=paths,status='BLOCKED' if paths else 'NO_REPRESENTED_BYPASS'))
    return rows


def generate(base,dest):
    blocks=json.loads(Path(base).read_text()); modified,external=design(blocks)
    dest=Path(dest);dest.mkdir(exist_ok=False)
    def dump(name,obj):(dest/name).write_text(json.dumps(obj,indent=2)+'\n')
    dump('CANDIDATE.json',{'scope':'source extract or full input; not an accepted design','carrier':modified,'external':external,'physical_acceptance':False})
    dump('CALCULATIONS.json',{'uart':uart(),'rail':rail(),'faults':faults()})
    with (dest/'U9_PIN_MAP.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['carrier_pad','reference_DEV11113_label','net','x_mm','y_mm'])
        for i,name in enumerate(U9_NAMES,1):w.writerow([i,name,U9_NETS[str(i)] or 'NC',-7.62 if i<=12 else 7.62,round(-13.97+2.54*((i-1)%12),2)])
    with (dest/'J9_HARNESS.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['FTDI_WE_color','signal','J9_pad','net'])
        for row in [('red','VCC',1,J9['1']),('black','GND',2,J9['2']),('orange','TXD',3,J9['3']),('yellow','RXD',4,J9['4']),('brown','CTS#','NC','insulate'),('green','RTS#','NC','insulate')]:w.writerow(row)
    return modified,external

if __name__=='__main__': generate(*sys.argv[1:])
