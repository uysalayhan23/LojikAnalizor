"""Local-market THT R3-TR alternative. No physical approval."""
from itertools import product
import json
R='Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal'
C='Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm'
D='Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal'
T='TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal'
Q='Package_TO_SOT_THT:TO-92_Inline'
H='Connector_PinHeader_2.54mm:PinHeader_1x{:02d}_P2.54mm_Vertical'
def dip(n):return f'Package_DIP:DIP-{n}_W7.62mm'
def part(ref,value,pins,foot=R,roles=None,names=None):
    return dict(ref=ref,value=value,pins=pins,foot=foot,roles=roles or {},names=names or {})
def pair(ref,val,a,b,foot=R):return part(ref,val,{'1':a,'2':b},foot)
def design():
    blocks=[]
    for ch in range(1,9):
        tag=str(ch);f='F'+tag+'_';p=[]
        def n(s):return s if s in ('GND_L','+5V_L') else 'SIG'+tag if s=='SIG' else f+s
        def add(ref,val,a,b,foot=R):p.append(pair(ref+tag,val,n(a),n(b),foot))
        for ref,val,a,b,foot in [('JIN','5.08mm terminal','IN','RET',T),('JP','5.08mm terminal','P5','RET',T),('RA','47k','IN','MID',R),('RB','47k','MID','SENSE',R),('RC','4.7k','SENSE','RET',R),('DN','BAT85','RET','SENSE',D),('DP','BAT85','SENSE','P5',D),('RZ','1k','P5','VREF',R),('RT','130k','VREF','REF',R),('RF','4.7k','REF','RET',R),('RH','1M','OUT','REF',R),('RU','10k','P5','OUT',R),('RBASE','2.2k','OUT','BASE',R),('RBE','100k','P5','BASE',R),('RL','560R','LED_SRC','LED_A',R),('RP','4.7k','+5V_L','SIG',R),('CB','100nF','P5','RET',C),('RD','1k','P5','RET',R),('RV1','8.2k','P5','VS',R),('RV2','10k','VS','RET',R),('RG','1k','P5','PG_A',R),('LG','LED green','PG_A','PG_OUT','LED_THT:LED_D3.0mm')]:add(ref,val,a,b,foot)
        # KiCad diode/LED footprint pad 1 cathode, pad 2 anode.
        for x in p:
            if x['ref'] in ('DN'+tag,'DP'+tag,'LG'+tag):x['pins']={'1':x['pins']['2'],'2':x['pins']['1']}
        p += [part('UZ'+tag,'UTC TL431G-T92-B',{'1':n('VREF'),'2':n('RET'),'3':n('VREF')},Q,names={'1':'REF','2':'A','3':'K'}),part('UC'+tag,'LM393P',dict(zip('12345678',map(n,('OUT','SENSE','REF','RET','VREF','VS','PG_OUT','P5')))),dip(8),dict(zip('12345678',('open_collector','input','input','power_in','input','input','open_collector','power_in')))),part('Q'+tag,'onsemi 2N3906',dict(zip('123',map(n,('P5','BASE','LED_SRC')))),Q,names={'1':'E','2':'B','3':'C'}),part('UO'+tag,'PC817',dict(zip('1234',map(n,('LED_A','RET','GND_L','SIG')))),dip(4))]
        blocks.append(p)
    p=[]
    for tag,rail,gnd,tx,rr,other_rail,other_gnd in [('A','ADAPTER_5V','GND_A','ADAPTER_TX','MCU_RX','+5V_L','GND_L'),('B','+5V_L','GND_L','MCU_TX','ADAPTER_RX','ADAPTER_5V','GND_A')]:
        # TX low -> inverter high -> NPN on -> optical output low. No DC signal cross-path.
        pins=dict(zip(map(str,range(1,15)),[tx,'INV_'+tag,gnd,None,gnd,None,gnd,None,gnd,None,gnd,None,gnd,rail]))
        p.append(part('UI'+tag,'74HCT14N',pins,dip(14),{str(i):'input' for i in (1,3,5,9,11,13)}|{str(i):'output' for i in (2,4,6,8,10,12)}|{'7':'power_in','14':'power_in'}))
        p.extend([pair('RI'+tag,'2.2k','INV_'+tag,'BASE_'+tag),pair('RPD'+tag,'100k','BASE_'+tag,gnd),part('QN'+tag,'BC547',{'1':'K_'+tag,'2':'BASE_'+tag,'3':gnd},Q),pair('JE'+tag,'Enable jumper default open',rail,'ARM_'+tag,H.format(2)),pair('RLED'+tag,'330R','ARM_'+tag,'A_'+tag),part('UX'+tag,'6N137',{'1':None,'2':'A_'+tag,'3':'K_'+tag,'4':None,'5':other_gnd,'6':rr,'7':other_rail,'8':other_rail},dip(8),{'5':'power_in','6':'open_collector','7':'input','8':'power_in'}),pair('RPU'+tag,'1k',other_rail,rr),pair('CI'+tag,'100nF',rail,gnd,C),pair('CX'+tag,'100nF',other_rail,other_gnd,C),pair('RID'+tag,'47k',rail,tx)])
    # Separate adapter ground; USB source selection uses a separate two-wire power input.
    p.extend([part('J9','UART adapter regulated 5V / 5V-tolerant RX',dict(zip('1234',('ADAPTER_5V','GND_A','ADAPTER_TX','ADAPTER_RX'))),H.format(4)),pair('JUSB','USB regulated isolated 5V','USB_5V','GND_L',T),pair('J10','External regulated 5V','EXT_5V','GND_L',T),part('SW9','External centre-off BBM harness',dict(zip('123',('USB_5V','+5V_L','EXT_5V'))),H.format(3)),pair('C1','100nF','+5V_L','GND_L',C),pair('C2','100uF 10V','+5V_L','GND_L','Capacitor_THT:CP_Radial_D5.0mm_P2.00mm')])
    pins={str(i):None for i in range(1,25)};pins.update({'1':'MCU_TX','2':'MCU_RX','4':'GND_L','16':'+5V_L',**{str(i+4):'SIG'+str(i) for i in range(1,9)}})
    p.append(part('U9','Pro Mini 5V 16MHz',pins,'LA08:ProMini_DEV11113_SideSockets',{'1':'output','2':'input','4':'power_in','16':'power_in',**{str(i+4):'input' for i in range(1,9)}}))
    blocks.append(p);return blocks

def screen():
    rise=[];fall=[];cm=[];ika=[];uv=[]
    for v,z,mask,off,leak,bias,low,loss in product((4.75,5.25),(2.40,2.59),range(64),(-.009,.009),(-2.4e-6,2.4e-6),(-.4e-6,.4e-6),(0,.4),(0,.05)):
        ra,rb,rc,rt,rf,rh=[r*(1.01 if mask>>i&1 else .99) for i,r in enumerate((47000,47000,4700,130000,4700,1000000))]
        def threshold(o):return (ra+rb)*(((z/rt+o/rh+bias)/(1/rt+1/rf+1/rh)+off)*(1/(ra+rb)+1/rc)-leak)
        rise.append(threshold(v-loss));fall.append(threshold(low));cm.append(v-2-(28.8/(ra+rb)+leak)/(1/(ra+rb)+1/rc))
        ika.append((v-z)/1010-z/(rt+rf)-.000002)
    for z,a,b,off in product((2.40,2.59),(8118,8282),(9900,10100),(-.009,.009)):uv.append((z+off)*(1+a/b))
    led=[(v-vf-sat)/r for v,vf,sat,r in product((4.75,5.25),(1.2,1.8),(.05,.3),(326.7,333.3))]
    return dict(corners=len(rise),rise_V=[min(rise),max(rise)],fall_V=[min(fall),max(fall)],hysteresis_min_V=min(a-b for a,b in zip(rise,fall)),common_mode_margin_min_V=min(cm),reference_current_min_mA=1000*min(ika),local_indicator_threshold_V=[min(uv),max(uv)],uart_led_mA=[1000*min(led),1000*max(led)],physical_acceptance=False)
if __name__=='__main__':print(json.dumps(screen(),indent=2))
