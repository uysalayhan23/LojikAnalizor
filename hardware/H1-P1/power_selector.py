"""H1-P1 SW9 external harness design and bounded voltage-drop allocation.
Not a production release; no active product net or PCB is changed.
Usage: python power_selector.py <R19A DESIGN.json> <new output directory>.
"""
import csv
import json
import sys
from pathlib import Path
from itertools import product

MPN = '7103SYZQE'
EXPECTED = {'J11': {'1':'USB_5V','2':'GND_L'},
            'J10': {'1':'EXT_5V','2':'GND_L'},
            'SW9': {'1':'USB_5V','2':'+5V_L','3':'EXT_5V'},
            'C2': {'1':'+5V_L','2':'GND_L'}}


def bind(blocks):
    """Require exact existing interface; return separate wiring, no mutation."""
    parts = [p for b in blocks for p in b]
    refs = {p['ref']:p for p in parts}
    if len(parts) != len(refs):
        raise ValueError('Duplicate reference')
    for ref,pins in EXPECTED.items():
        if refs.get(ref,{}).get('pins') != pins:
            raise ValueError('Unexpected power interface: '+ref)
    if refs.get('J9',{}).get('pins') != {'1':'ADAPTER_5V','2':'GND_A','3':'ADAPTER_TX','4':'ADAPTER_RX'}:
        raise ValueError('Unexpected UART isolation boundary')
    if refs.get('U9',{}).get('pins',{}).get('16') != '+5V_L' or refs['U9']['pins'].get('4') != 'GND_L':
        raise ValueError('Unexpected MCU supply boundary')
    return [{'wire':f'W{i}','board_header':f'SW9.{i}', 'switch_lug':str(i),
             'net':net,'role':role,'color':color}
            for i,net,role,color in [(1,'USB_5V','USB source','red'),(2,'+5V_L','common to load','orange'),(3,'EXT_5V','external source','yellow')]]


def contacts(position):
    # Manufacturer drawing position 1: 2-3, 2: open, 3: 2-1.
    return {1:('EXT_5V','+5V_L'),2:(),3:('USB_5V','+5V_L')}[position]


def screen():
    """Explicit assumptions, not guaranteed actual harness or LM66100 behavior."""
    rows=[]
    for supply,load,rpath in product((4.75,4.80,4.85,5.0,5.25),(.05,.10,.20),(.05,.10,.20)):
        # Rpath assumed total of source cable, lug, header and switch. Not typical contact only.
        rail=supply-load*rpath
        rows.append(dict(supply_V=supply,load_A=load,path_ohm=rpath,rail_V=round(rail,6),
                         required_source_V=round(4.75+load*rpath,6),
                         loss_W=round(load*load*rpath,6),
                         screen='WITHIN_ASSUMED_RAIL' if 4.75<=rail<=5.25 else 'OUTSIDE_ASSUMED_RAIL'))
    return {'cases':rows,'physical_acceptance':False,
            'SW9_MPN':MPN,'contact_rating_DC_A':5,'contact_rating_DC_V':28,
            'contact_resistance_typ_initial_ohm':.01,
            'contact_resistance_max':None,'dynamic_BBM_gap_us':None,
            'overlap_fault':'BLOCKED: no single-fault or reverse-current isolation credit',
            'candidate_not_selected':'LM66100DCKR: 5V/200mA RON max 110mohm through 85C; 22mV drop at stated condition. Reverse activation current max 1A; 2us turn-off typical only. No direct drop-in guarantee for 4.75V source minimum; not fitted.',
            'limits':'Rail/drop screen only. No capacitor inrush, weld, bounce, supply current limit, thermal or actual load guarantee.'}


def export(blocks,dest):
    rows=bind(blocks);dest=Path(dest);dest.mkdir(parents=True,exist_ok=False)
    with (dest/'SW9_HARNESS.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    (dest/'SW9_CONTACTS.json').write_text(json.dumps({str(i):contacts(i) for i in (1,2,3)},indent=2)+'\n')
    (dest/'SW9_RAIL_SCREEN.json').write_text(json.dumps(screen(),indent=2)+'\n')
    return rows


if __name__=='__main__':
    export(json.loads(Path(sys.argv[1]).read_text()),sys.argv[2])
