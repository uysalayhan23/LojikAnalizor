"""R12 separate UART delayed qualification candidate; conditional RC model, not hardware acceptance."""
import itertools,json,math,sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]/'R2DTR11'))
from calibrated_window import design as prior,ref,threshold,calibrate
from local_design import pair,part,Q

def design():
    blocks=prior();by={p['ref']:p for p in blocks[-1]}
    for tag,num in [('A',101),('B',102)]:
        n=lambda s:s+'_'+tag
        p=lambda s:by[s+str(num)]
        rail=p('RPG')['pins']['1'];gnd=p('RPGD')['pins']['2']
        # PG_RAW from the unchanged calibrated window; buffer output PG drives receiver.
        for k in ('1','7'):p('UPG')['pins'][k]=n('PG_RAW')
        p('RPG')['pins']['2']=n('PG_RAW');p('RPGD')['pins']['1']=n('PG_RAW')
        p('UI')['pins'].update({'3':n('PG_RAW'),'4':n('RAW_BAD'),'5':n('TIMER_IN'),'6':n('TIMER_BAD'),'9':n('PG_WIRED'),'8':n('PG_INV'),'11':n('PG_INV'),'10':n('PG')})
        b=blocks[-1]
        def add(k,v,a,z,foot=None):b.append(pair(k+str(num),v,a,z,foot) if foot else pair(k+str(num),v,a,z))
        def npn(k,collector,base):b.append(part(k+str(num),'BC547',{'1':collector,'2':base,'3':gnd},Q,names={'1':'C','2':'B','3':'E'}))
        add('RTC','100k',rail,n('TIMER'));add('RTBLEED','1M',n('TIMER'),gnd)
        add('CT','1uF 63V film',n('TIMER'),gnd,'Capacitor_THT:C_Rect_L7.2mm_W4.5mm_P5.00mm')
        add('RTI','10k',n('TIMER'),n('TIMER_IN'));add('RTD','1k',n('TIMER'),n('DIS_C'))
        add('RDB','4.7k',n('RAW_BAD'),n('DIS_B'));add('RDE','100k',n('DIS_B'),gnd);npn('QD',n('DIS_C'),n('DIS_B'))
        add('RWP','4.7k',rail,n('PG_WIRED'))
        for k,signal in [('F','RAW_BAD'),('T','TIMER_BAD')]:
            add('R'+k+'B','4.7k',n(signal),n(k+'_BASE'));add('R'+k+'E','100k',n(k+'_BASE'),gnd);npn('Q'+k,n('PG_WIRED'),n(k+'_BASE'))
    return blocks

def evolve(v,dt,rail,rc,rb,c,inj,rd=None,vsat=0):
    g=1/rc+1/rb;src=rail/rc+inj
    if rd is not None:g+=1/rd;src+=vsat/rd
    end=src/g
    return end+(v-end)*math.exp(-dt*g/c)

def crossing(v0,target,rail,rc,rb,c,inj,rd=None,vsat=0):
    g=1/rc+1/rb;src=rail/rc+inj
    if rd is not None:g+=1/rd;src+=vsat/rd
    end=src/g
    if (v0-target)*(end-target)>=0:return None
    return -c/g*math.log((target-end)/(v0-end))

def screen():
    # Stable, rated 4.5..5.5V only. Threshold envelope from TI HCT14, other bounds assumed.
    on=[];reset=[];retained=[]
    for v,rc,rb,c,inj,ri,rd,sat,vtp,vtm in itertools.product((4.5,5.5),(99000,101000),(990000,1010000),(.9e-6,1.1e-6),(-1e-6,1e-6),(9900,10100),(990,1010),(.05,.25),(1.2,2.1),(.5,1.4)):
        if vtp-vtm<.4:continue
        # Sign convention: positive input leakage injects into cap through RTI.
        # At the Schmitt input Vpin=Vcap+inj*RTI.
        off=(v/rc+inj+sat/rd)/(1/rc+1/rb+1/rd)
        steady=(v/rc+inj)/(1/rc+1/rb)
        rise=crossing(off,vtp-inj*ri,v,rc,rb,c,inj)
        fall=crossing(steady,vtm-inj*ri,v,rc,rb,c,inj,rd,sat)
        if rise is None or fall is None:raise ValueError('non-crossing corner')
        on.append(rise);reset.append(fall)
        retained.append(evolve(steady,.0001,v,rc,rb,c,inj,rd,sat)>vtm-inj*ri)
    # Separate trim fault investigation: nominal calibrated example only, not all component faults.
    vr=ref(2.495,3900,10000,0,0)
    low=calibrate('low',4.625,vr,0,0,12000,10000);high=calibrate('high',5.375,vr,0,0,22000,8200)
    faults=[]
    for name,l,h in [('normal',low,high),('low_track_short',0,high),('high_track_short',low,0),('low_wiper_open_full_track',10000,high),('high_wiper_open_full_track',low,5000)]:
        a=threshold(vr,0,0,12000+l,10000);z=threshold(vr,0,0,22000,8200+h)
        faults.append(dict(fault=name,low_V=a,high_V=z,unsafe_threshold=a<4.5 or z>5.5))
    return dict(corners=len(on),enable_delay_ms=[1000*min(on),1000*max(on)],timer_reset_ms=[1000*min(reset),1000*max(reset)],retained_after_100us_dip=sum(retained),trim_faults=faults,stored_cap_input_clamp_upper_mA=5.5/9900*1000,physical_acceptance=False,scope='stable rated rail; ideal comparator and saturated discharge; no rail-collapse or propagation qualification')

def permit(raw_good,timer_good,rail):
    if not 4.5<=rail<=5.5:return 'UNQUALIFIED'
    return 'ENABLE_CANDIDATE' if raw_good and timer_good else 'INHIBIT_MODEL'

if __name__=='__main__':print(json.dumps(screen(),indent=2))
