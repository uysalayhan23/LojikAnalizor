"""OV4: separate design candidates, not production or physical safety acceptance."""
import copy,csv,hashlib,importlib.util,json,sys
from itertools import product
from pathlib import Path
PIN='310d229467f7ae7c9047c28ab934cc5719c42f86'
def load(root):
    root=Path(root).resolve(); p=root/'ov_review.py'; b=p.read_bytes()
    if hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()!=PIN:raise ValueError('OV3 source mismatch')
    spec=importlib.util.spec_from_file_location('ov3',p);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
    a,m=v.load(root);return v,a,m

def power(v,a,m):
    old=v.design(a,m)['hot_source_alternative']; d=copy.deepcopy(old); by={x['ref']:x for x in d}; g='GND_L'; h='HK5'; pre='BUCK5_UNPROTECTED'; clear='OV4_WIRED_N'
    if by['PS905']['pins']['2']!='VIN_RET' or by['UE906']['pins']['1']!='OV3_EN' or by['RE906']['pins']!={'1':pre,'2':'OV3_EN'}:raise ValueError('OV3 interface mismatch')
    # Switch only the EN divider, not the load path. Coarse OVLO retained.
    by['RE906'].update(value='36k 1%',pins={'1':'EN_SUPPLY4','2':'OV3_EN'});by['RE907']['value']='15k 1%'
    def r(ref,val,n,z):return m.pair(ref,val,n,z)
    d += [m.part('UH940','TPS7A1650DGNR',{1:h,2:None,3:clear,4:g,5:'ISO12',6:None,7:'HK_DELAY',8:'ISO12','EP':g}),r('CH941','10uF 25V effective >=0.1uF','ISO12',g),r('CH942','10uF effective >=2.2uF',h,g),r('CH943','100nF delay candidate','HK_DELAY',g),
          m.part('UR940','REF5025AQDRQ1',{1:None,2:h,3:None,4:g,5:None,6:'REF25',7:None,8:None}),r('CR941','2.2uF effective >=1uF',h,g),r('CR942','2.2uF effective >=1uF ESR<=1.5ohm','REF25',g),
          m.part('UC940','TLV1701AIDBVR',{1:'REF25',2:g,3:'OV4_SENSE',4:clear,5:'ISO12'}),r('CC941','100nF','ISO12',g),r('RT941','10.8k 0.05% 10ppm/K',pre,'OV4_SENSE'),r('RB941','10k 0.05% 10ppm/K','OV4_SENSE',g),r('RP941','10k 1%',h,clear),r('RP942','100k 1%',clear,g),m.part('US941','SN74LVC1G17DBVR',{1:None,2:clear,3:g,4:'OV4_CLEAR_N',5:h}),r('CS943','100nF',h,g),
          m.part('UL940','SN74LVC1G74DCUR',{1:'ARM_CLK',2:h,3:None,4:g,5:'ARM_Q',6:'OV4_CLEAR_N',7:h,8:h}),r('CL941','100nF',h,g),
          m.part('US940','SN74LVC1G17DBVR',{1:None,2:'ARM_RC',3:g,4:'ARM_CLK',5:h}),r('CS941','100nF',h,g),r('RS941','1k 1%','ARM_SWITCH','ARM_RC'),r('RS942','100k 1%','ARM_RC',g),r('CS942','100nF','ARM_RC',g),r('SW940','momentary NO local service arm',h,'ARM_SWITCH'),
          m.part('QN940','2N7002 named leads; exact pad/fit OPEN',{'G':'ARM_Q','S':g,'D':'EN_PGATE4'}),r('RG941','100k 1%','ARM_Q',g),m.part('QP940','BSS84 named leads; exact pad/fit OPEN',{'G':'EN_PGATE4','S':pre,'D':'EN_SUPPLY4'}),r('RG942','47k 1%',pre,'EN_PGATE4')]
    if len({x['ref'] for x in d})!=len(d):raise ValueError('reference collision')
    return dict(parts=d,scope='TDK branch only; shared eFuse switch; independent sensing not independent interruption',physical=False)

def threshold():
    # Ref +/-0.30% allocation (initial, temperature, line, aging allowance), offset +/-5.5mV, extra +/-1mV.
    rows=[]
    for ref,vos,noise,rt,rb,ib in product((2.5*.997,2.5*1.003),(-.0055,.0055),(-.001,.001),(10800*.9985,10800*1.0015),(10000*.9985,10000*1.0015),(-20e-9,20e-9)):
        trip=(ref+vos+noise)*(1+rt/rb)+ib*rt
        rows.append(dict(trip_V=trip,normal_margin_V=trip-5.145,static_OV_margin_V=5.25-trip,conditional=5.145<trip<5.25))
    return rows

def latch_step(q,previous_clock,clock,pg,ov):
    if not pg or ov:return 0
    return 1 if clock and not previous_clock else q

def rail():
    rows=[]
    # .10ohm is a NEW allocation, not an achieved harness measurement.
    for vin,i,r,eta in product((11.5,12.5),(.05,.1,.2),(.05,.075,.10),(.75,.90)):
        lo=5*.985-.04-.03-.03-.02-i*(r+.04485+.045);hi=5*1.015+.04+.03
        w=hi*(i+.002)/eta+vin*.010
        rows.append(dict(V12=vin,I_A=i,path_ohm=r,eta_assumed=eta,rail_min_V=lo,rail_max_V=hi,source_W=w,conditional=lo>=4.75 and hi<=5.25 and w<=3.84))
    return rows

def field(m):
    # Independently powered, eight floating field domains. Supply MPN and power budget OPEN.
    out=[]
    for ch in range(1,9):
        f=f'F{ch}_';n=lambda x:f+x;g=n('RET');v=n('ISO12');sense=n('SENSE4');ref=n('REF25');th=n('TH4');led=n('LED_A');sink=n('LED_K');b=[]
        def pair(k,val,a,z):b.append(m.pair(k+str(ch),val,a,z))
        pair('JIN','5.08mm terminal',n('IN'),g);pair('JF94','floating 10.8..13.2V supply OPEN',v,g)
        pair('RA94','10k 1% 0.5W',n('IN'),n('MID4'));pair('RB94','10k 1% 0.5W',n('MID4'),sense);pair('RC94','4.02k 1% 0.25W',sense,g)
        pair('RL94','4.99k 1% 0.5W',n('IN'),n('BURDEN4'));pair('RM94','4.99k 1% 0.5W',n('BURDEN4'),g)
        # Schottky clamps: leakage and unpowered-rail injection OPEN; named lead polarity.
        b.extend([m.part('DA94'+str(ch),'BAT46 candidate named leads',{'A':g,'K':sense}),m.part('DB94'+str(ch),'BAT46 candidate named leads',{'A':sense,'K':v}),m.part('UR94'+str(ch),'REF5025AQDRQ1',{1:None,2:v,3:None,4:g,5:None,6:ref,7:None,8:None}),m.part('UC94'+str(ch),'TLV1701AIDBVR',{1:th,2:g,3:sense,4:sink,5:v})])
        pair('CR94','2.2uF effective >=1uF ESR<=1.5ohm',ref,g);pair('CV94','2.2uF effective >=1uF',v,g);pair('CC94','100nF',v,g);pair('RT94','61.9k 0.1%',ref,th);pair('RU94','10k 0.1%',th,g)
        chain=[v]+[n('L'+str(k)) for k in range(1,8)]+[led]
        for k in range(8):pair('RF94'+str(k+1),'487R 1% 0.25W',chain[k],chain[k+1])
        pair('ROFF','100k 1%',led,sink);b.append(m.part('UO'+str(ch),'TLP2361(TPL,E)',{1:led,3:sink,4:'GND_L',5:'SIG'+str(ch),6:'+5V_L'}));pair('CUO','100nF','+5V_L','GND_L');out.append(b)
    return out

def verify_domains(v,root,blocks):
    checks=v.verify_field_boundary(root,blocks)
    for ch,b in enumerate(blocks,1):
        f=f'F{ch}_';by={x['ref']:x for x in b}
        if len(by)!=len(b) or by['JF94'+str(ch)]['pins']!={'1':f+'ISO12','2':f+'RET'}:raise ValueError('field supply domain')
        for x in b:
            for net in x['pins'].values():
                if net is None or net.startswith(f):continue
                if x['ref'] not in (f'UO{ch}',f'CUO{ch}') or net not in ('GND_L','+5V_L',f'SIG{ch}'):raise ValueError('unexpected domain bridge')
    return checks


def field_screen():
    thresholds=[]
    for vr,rt,rb,top,bot,vos,il in product((2.5*.997,2.5*1.003),(61900*.9965,61900*1.0035),(10000*.9965,10000*1.0035),(20000*.984,20000*1.016),(4020*.984,4020*1.016),(-.0055,.0055),(-5e-6,5e-6)):
        th=vr*rb/(rt+rb);trip=(th+vos)*(1+top/bot)+top*il
        thresholds.append(trip)
    led=[]
    for v,scale,short in product((10.8,13.2),(.984,1.016),(False,True)):
        r=487*scale*(7 if short else 8);lo=(v-1.85-.9)/r-1.85/98400;hi=v/r
        led.append(dict(V12=v,one_R_short=short,IF_min_mA=lo*1000,IF_max_mA=hi*1000,conditional=lo>=.002 and hi<=.004))
    # OFF load assumes external current source, no supply injection, zero input leakage.
    req=1/(1/(9980*1.016)+1/(24020*1.016));off=[dict(leak_uA=u,terminal_V=u*1e-6*req,below_trip=u*1e-6*req<min(thresholds)) for u in (50,100,200,500)]
    return dict(trip_min_V=min(thresholds),trip_max_V=max(thresholds),threshold_count=len(thresholds),led=led,off=off,max_input_divider_V=28.8*4020*1.016/(20000*.984+4020*1.016),max_input_burden_W=28.8**2/(9980*.984),one_burden_short_W=28.8**2/(4990*.984),max_total_field_supply_W=8*13.2*.010,physical=False,limitations='Independent floating supplies not selected; clamp leakage +/-5uA assumption; output leakage/OFF VF, reverse clamp at cold, unpowered injection, divider shorts, propagation and eight-channel supply/fit OPEN')

def generate(root,out):
    v,a,m=load(root);d=power(v,a,m);f=field(m);checks=verify_domains(v,root,f);data=dict(power=d,threshold=threshold(),latch_truth=[dict(q=q,previous_clock=prev,clock=clk,pg=pg,ov=ov,next_q=latch_step(q,prev,clk,pg,ov)) for q,prev,clk,pg,ov in product((0,1),repeat=5)],rail=rail(),field=f,field_screen=field_screen(),field_boundary=checks,full_R19A='NOT_RUN',physical=False);out=Path(out);out.mkdir()
    (out/'REVIEW.json').write_text(json.dumps(data,indent=2)+'\n')
    with (out/'PIN_MAP.csv').open('w',newline='') as h:
        w=csv.writer(h);w.writerow(['scope','ref','value','pin','net']);w.writerows((k,p['ref'],p['value'],pin,net) for k,ps in [('power',d['parts']),('field',[p for b in f for p in b])] for p in ps for pin,net in p['pins'].items())
    return data
if __name__=='__main__':generate(*sys.argv[1:])
