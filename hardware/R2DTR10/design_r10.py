"""Separate THT candidate: split bias resistors and local UART window. Not production."""
from pathlib import Path
from itertools import product
import sys,json,re
sys.path.append(str(Path(__file__).resolve().parents[1]/'R2DTR'))
from dual_limit import design as prior
from local_design import pair,part,R,Q,C,dip
HALF=2400
POWER_R='Resistor_THT:R_Axial_DIN0411_L9.9mm_D3.6mm_P12.70mm_Horizontal'

def design():
    blocks=prior()
    for ch,b in enumerate(blocks[:8],1):
        for side in ('H','L'):
            p=next(x for x in b if x['ref']==f'RB{side}{ch}')
            a,z=p['pins']['1'],p['pins']['2'];mid=f'F{ch}_BIAS_{side}_MID'
            p.update(value='2.4k 1% 0.5W',pins={'1':a,'2':mid})
            b.append(pair(f'RB{side}X{ch}','2.4k 1% 0.5W',mid,z,POWER_R))
    logic=blocks[-1];by={p['ref']:p for p in logic}
    for tag,rail,gnd,receiver in [('A','ADAPTER_5V','GND_A','UXB'),('B','+5V_L','GND_L','UXA')]:
        n=lambda x:f'{x}_{tag}'
        # Comparator low and high windows have open-collector outputs wired AND.
        # Manual enable retained downstream; comparator startup not qualified.
        by[receiver]['pins']['7']=n('PG')
        by['UI'+tag]['pins'].update({'3':n('PG'),'4':n('PG_INV')})
        by['JE'+tag]['pins']['1']=n('QUAL_5V')
        logic.extend([
            pair('RZ'+tag,'1k',rail,n('REF25')),
            part('UZ'+tag,'UTC TL431G-T92-B',{'1':n('REF25'),'2':gnd,'3':n('REF25')},Q,names={'1':'REF','2':'A','3':'K'}),
            pair('RRT'+tag,'10k',n('REF25'),n('REF125')),pair('RRB'+tag,'10k',n('REF125'),gnd),
            pair('RLT'+tag,'27k',rail,n('LOW_SENSE')),pair('RLB'+tag,'10k',n('LOW_SENSE'),gnd),
            pair('RHT'+tag,'33k',rail,n('HIGH_SENSE')),pair('RHB'+tag,'10k',n('HIGH_SENSE'),gnd),
            part('UPG'+tag,'LM393P',dict(zip('12345678',(n('PG'),n('REF125'),n('LOW_SENSE'),gnd,n('REF125'),n('HIGH_SENSE'),n('PG'),rail))),dip(8),dict(zip('12345678',('open_collector','input','input','power_in','input','input','open_collector','power_in')))),
            pair('RPG'+tag,'10k',rail,n('PG')),pair('RPGD'+tag,'100k',n('PG'),gnd),
            pair('RQB'+tag,'2.2k',n('PG_INV'),n('QUAL_BASE')),pair('RQR'+tag,'100k',rail,n('QUAL_BASE')),
            part('QG'+tag,'onsemi 2N3906',{'1':rail,'2':n('QUAL_BASE'),'3':n('QUAL_5V')},Q,names={'1':'E','2':'B','3':'C'}),
            pair('CG'+tag,'100nF',rail,gnd,C)])
    # Numeric references are required by KiCad. Stable mapping of existing UART names.
    for p in logic:
        ref=p['ref']
        if ref=='JUSB':p['ref']='J11'
        elif re.fullmatch('[A-Z]+[AB]',ref):p['ref']=ref[:-1]+('101' if ref[-1]=='A' else '102')
    return blocks

def screen():
    # Conservative voltage-across-resistor stress, not circuit regulation or SOA.
    bias=[]
    for v,a,b in product((2.97,3.3,4.5,5,12,24,28.8),(2376,2424),(2376,2424)):
        bias.append(dict(v=v,current_mA=1000*v/(a+b),max_each_W=max(a,b)*(v/(a+b))**2,one_short_max_W=v*v/min(a,b)))
    # Reference/offset/bias are stress assumptions. Separate voltage windows, no startup/hysteresis proof.
    windows=[]
    for z,ra,rb,lt,lb,ht,hb,lo,hi,il,ih in product((2.40,2.59),(9900,10100),(9900,10100),(26730,27270),(9900,10100),(32670,33330),(9900,10100),(-.009,.009),(-.009,.009),(-.4e-6,.4e-6),(-.4e-6,.4e-6)):
        ref=z*rb/(ra+rb)
        low=(ref+lo)*(1+lt/lb)-il*lt;high=(ref+hi)*(1+ht/hb)-ih*ht
        windows.append((low,high))
    lo,hi=zip(*windows)
    return dict(bias_cases=len(bias),max_normal_each_W=max(x['max_each_W'] for x in bias),max_one_bias_short_W=max(x['one_short_max_W'] for x in bias),max_bias_mA=max(x['current_mA'] for x in bias),window_cases=len(windows),low_threshold_V=[min(lo),max(lo)],high_threshold_V=[min(hi),max(hi)],guaranteed_overlap_V=[max(lo),min(hi)],full_4_75_to_5_25_window=bool(max(lo)<=4.75 and min(hi)>=5.25 and min(lo)>=4.5 and max(hi)<=5.5),physical_acceptance=False)
if __name__=='__main__':print(json.dumps(screen(),indent=2))
