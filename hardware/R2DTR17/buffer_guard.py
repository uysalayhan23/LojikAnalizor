"""R17 experimental Ioff UART isolation, not physical acceptance.
Run python3 hardware/R2DTR17/buffer_guard.py [--test].
"""
import copy, itertools, json, math, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'R2DTR16'))
import window_guard as r16
PIN='119c4c71d90a6b685844981a4c9d3cefd874838e'


def baseline():
    if r16.git_blob(Path(r16.__file__).read_bytes())!=PIN:
        raise ValueError('R16 source mismatch')
    b,p=r16.baseline()
    return r16.design(p)


def design(old):
    from local_design import part,pair,R,C,D,dip
    b=copy.deepcopy(old); logic=b[-1]; by={p['ref']:p for p in logic}
    def add(p):
        if p['ref'] in by: raise ValueError('duplicate ref')
        logic.append(p); by[p['ref']]=p
    for tag,num,other,rail,gnd,tx,rx in [('A',101,102,'ADAPTER_5V','GND_A','ADAPTER_TX','ADAPTER_RX'),('B',102,101,'+5V_L','GND_L','MCU_TX','MCU_RX')]:
        n=lambda x:x+'_'+tag
        ref=lambda x:x+str(num)
        def p(x):return by[ref(x)]
        def res(x,v,a,z):add(pair(ref(x),v,a,z))
        ui=p('UI'); ux=by['UX'+str(other)]
        if ui['pins']['1']!=tx or ux['pins']['7']!=n('RX_ENABLE') or p('RISO')['pins']!={'1':n('RX_LINK'),'2':rx}:
            raise ValueError('wrong R16 interface')
        for x in ('RCB','RCP','QCL','RBRE','RPRE','QRE','REB','REP','QEN','RED'):
            logic.remove(by.pop(ref(x)))
        # Raw and reset-bad diode OR, then two Schmitt gates. Independent raw TX clamp retained.
        ui['pins'].update({'1':n('TX_LOCAL'),'5':n('OR_BAD'),'6':n('OR_INV'),'13':n('OR_INV'),'12':n('OE_N')})
        for x,source in [('DOR',n('RAW_BAD')),('DOD',n('UV_BAD'))]:
            add(part(ref(x),'BAT85',{'1':n('OR_BAD'),'2':source},D,names={'1':'K','2':'A'}))
        res('ROR','4.7k 1%',n('OR_BAD'),gnd);res('ROE','10k 1%',rail,n('OE_N'))
        # Local idle resistors only; weak TX input pullup is explicitly included in backfeed budget.
        p('RID')['value']='1M 1%';res('RITX','150k 1%',rail,n('TX_LOCAL'))
        p('RIDLE')['pins']['2']=n('RX_LINK'); p('RISO')['pins']['1']=n('RX_BUF')
        by['RPU'+str(other)]['value']='470R 1%'
        ux['pins']['7']=rail # do not rely on the optocoupler enable pin for isolation
        # DIP14: 1OE,1A,1Y,2OE,2A,2Y,GND,3Y,3A,3OE,4Y,4A,4OE,VCC.
        pins=dict(zip(map(str,range(1,15)),(n('OE_N'),tx,n('TX_LOCAL'),n('OE_N'),n('RX_LINK'),n('RX_BUF'),gnd,None,gnd,rail,None,gnd,rail,rail)))
        roles={str(i):'input' for i in (1,2,4,5,9,10,12,13)}|{str(i):'output' for i in (3,6,8,11)}|{'7':'power_in','14':'power_in'}
        add(part(ref('UB'),'SN74LV125AN',pins,dip(14),roles))
        add(pair(ref('CBF'),'100nF',rail,gnd,C))
        if tag=='B':res('RIMCU','10k 1%',rail,rx) # MCU shares this rail; no independent programming supply
    return b


def screen():
    # Assumptions beyond datasheet points are not guarantees; 0.6V opto low at specified 13mA.
    rows=[]
    for v,rpu,ridle,cap,leak in itertools.product((4.5,5.5),(465.3,474.7),(9900,10100),(5e-12,50e-12,100e-12),(0,11e-6)):
        r=1/(1/rpu+1/ridle); high=v-leak*r
        rows.append((v/r+leak, (r*cap)/(high-.7*v)*1e9,cap))
    # Input slew limit 20ns/V applies also to TX and OE; external edge and falling edge still need measurement.
    edge=[x for x in rows if x[2]<=50e-12]
    tx=[]
    for v,r,ioz,ii in itertools.product((4.5,5.5),(148500,151500),(0,5e-6),(0,1e-6)):
        tx.append((v/r+ii,v-(ioz+ii)*r))
    # R16 raw PNP drives two original clamp bases + diode OR, not the third clamp.
    raw=[]
    for v,rwb,rwp,rb,rpd,ror,vbe,vsat,vol,vf in itertools.product((4.5,5.5),(2178,2222),(9900,10100),(4653,4747),(99000,101000),(4653,4747),(.55,.9),(.05,.3),(0,.7),(.2,.6)):
        sink=(v-vbe-vol)/rwb; ip=sink-vbe/rwp
        drive=v-vsat; load=2*(drive-vbe)/rb+drive/rpd+max(0,drive-vf)/ror+1e-6
        raw.append((sink,load/ip,drive-vf))
    # Conditional total current budget, not Ioff extrapolated as guaranteed at residual rail voltage.
    off=[]
    for v,r,b,extra in itertools.product((4.75,5.5),(990000,1010000),(2178,2222),(0,10e-6)):
        i=2*5e-6+v/r+extra;off.append((i,b*i))
    return dict(rx_cases=len(rows),rx_sink_upper_mA=1000*max(x[0] for x in rows),rx_rise_slope_50pF_max_ns_per_V=max(x[1] for x in edge),rx_100pF_fail=sum(x[1]>20 for x in rows if x[2]==100e-12),rx_50pF_fail=sum(x[1]>20 for x in edge),tx_cases=len(tx),tx_low_load_max_uA=1e6*max(x[0] for x in tx),tx_idle_min_V=min(x[1] for x in tx),raw_cases=len(raw),raw_sink_max_mA=1000*max(x[0] for x in raw),raw_forced_beta_max=max(x[1] for x in raw),raw_or_high_min_V=min(x[2] for x in raw),delay_or_high_min_V=3.84-.6,or_low_assumed_max_V=4747*101e-6,off_cases=len(off),off_current_budget_uA=1e6*max(x[0] for x in off),off_rail_conditional_max_V=max(x[1] for x in off),bit_us=1e6/115200,physical_acceptance=False)


def classify(v,raw,reset_ready,oe_fault='none',raw_diode=True,delay_diode=True):
    """Steady-state logic contract. No inference about pulse capture or undefined rail."""
    if not math.isfinite(v) or not isinstance(raw,bool) or not isinstance(reset_ready,bool):raise ValueError('invalid input')
    if oe_fault not in ('none','open_driver','stuck_low','pin_open'):raise ValueError('invalid fault')
    if v==0:return {'buffer':'IOFF_TEST_POINT_ONLY','tx':'UNKNOWN','rx':'UNKNOWN'}
    if not 4.5<=v<=5.5:return {'buffer':'UNKNOWN','tx':'UNKNOWN','rx':'UNKNOWN'}
    bad=(raw and raw_diode) or (not reset_ready and delay_diode)
    if oe_fault=='pin_open':return {'buffer':'UNKNOWN','tx':'RAW_CLAMP' if raw else 'UNKNOWN','rx':'UNKNOWN'}
    disabled=(bad or oe_fault=='open_driver') and oe_fault!='stuck_low'
    return {'buffer':'Z' if disabled else 'DRIVE','tx':'RAW_CLAMP' if raw else ('IDLE_SETTLING' if disabled else 'DATA'),'rx':'Z' if disabled else 'DATA'}


def report():
    old=baseline();new=design(old)
    return dict(r16=r16.topology(old),r17=r16.topology(new),fields_equal=old[:8]==new[:8],screen=screen(),faults={str(k):classify(*k) for k in [(5,True,True),(5,False,False),(5,False,True),(5,True,True,'stuck_low'),(5,True,True,'none',False),(5,False,False,'none',True,False),(5,False,True,'open_driver'),(5,False,True,'pin_open'),(0,True,False),(3,True,False)]})


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.old=baseline();cls.new=design(cls.old);cls.by={p['ref']:p for b in cls.new for p in b}
    def test_counts(self):
        self.assertEqual(r16.topology(self.old)['refs'],227);self.assertEqual(r16.topology(self.new)['refs'],222);self.assertEqual(r16.topology(self.new)['domains'],10)
    def test_fields_and_no_mutation(self):
        self.assertEqual(self.old[:8],self.new[:8]);before=copy.deepcopy(self.old);design(self.old);self.assertEqual(before,self.old)
    def test_pins(self):
        for n,t,other,rail in [(101,'A',102,'ADAPTER_5V'),(102,'B',101,'+5V_L')]:
            p=self.by[f'UB{n}']['pins'];self.assertEqual(p['1'],p['4']);self.assertEqual(p['1'],'OE_N_'+t);self.assertEqual(p['14'],rail);self.assertEqual(p['10'],rail);self.assertEqual(p['13'],rail);self.assertEqual(self.by[f'UX{other}']['pins']['7'],rail)
            self.assertEqual(self.by[f'DOR{n}']['pins'],{'1':'OR_BAD_'+t,'2':'RAW_BAD_'+t});self.assertEqual(self.by[f'QRAW{n}']['pins']['1'],'BASE_'+t)
    def test_external_passive_paths(self):
        self.assertEqual({p['ref'] for p in self.by.values() if 'ADAPTER_RX' in p['pins'].values()},{'RISO101','JRX101'})
        self.assertEqual({p['ref'] for p in self.by.values() if 'ADAPTER_TX' in p['pins'].values()},{'RID101','UB101','JTX101'})
    def test_rc_and_negative(self):
        s=screen();self.assertLess(s['rx_sink_upper_mA'],13);self.assertEqual(s['rx_50pF_fail'],0);self.assertGreater(s['rx_100pF_fail'],0)
    def test_tx_and_raw(self):
        s=screen();self.assertLess(s['tx_low_load_max_uA'],50);self.assertGreater(s['tx_idle_min_V'],2.1);self.assertLess(s['raw_sink_max_mA'],4);self.assertLess(s['raw_forced_beta_max'],10);self.assertGreater(s['raw_or_high_min_V'],2.1);self.assertGreater(s['delay_or_high_min_V'],2.1);self.assertLess(s['or_low_assumed_max_V'],.5)
    def test_off_budget(self):self.assertLess(screen()['off_rail_conditional_max_V'],.3);self.assertEqual(classify(0,True,False)['buffer'],'IOFF_TEST_POINT_ONLY');self.assertEqual(classify(3,True,False)['buffer'],'UNKNOWN')
    def test_logic_and_faults(self):
        self.assertEqual(classify(5,True,True)['rx'],'Z');self.assertEqual(classify(5,False,False)['rx'],'Z');self.assertEqual(classify(5,False,True)['rx'],'DATA');self.assertEqual(classify(5,True,True,'stuck_low')['tx'],'RAW_CLAMP');self.assertEqual(classify(5,True,True,'stuck_low')['rx'],'DATA');self.assertEqual(classify(5,True,True,'none',False)['rx'],'DATA');self.assertEqual(classify(5,False,False,'none',True,False)['rx'],'DATA');self.assertEqual(classify(5,False,True,'pin_open')['rx'],'UNKNOWN');self.assertEqual(classify(5,False,True,'open_driver')['rx'],'Z')
    def test_wrong_baseline(self):
        b=copy.deepcopy(self.old);next(p for p in b[-1] if p['ref']=='UX102')['pins']['7']='WRONG'
        with self.assertRaises(ValueError):design(b)
    def test_cross_domain(self):
        b=copy.deepcopy(self.new);next(p for p in b[-1] if p['ref']=='ROE101')['pins']['1']='GND_L'
        with self.assertRaises(ValueError):r16.topology(b)

if __name__=='__main__':
    if '--test' in sys.argv:unittest.main(argv=[sys.argv[0]],verbosity=2)
    else:print(json.dumps(report(),indent=2,sort_keys=True))
