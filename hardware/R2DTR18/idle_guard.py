"""R18: reuse spare LV125 channel for fault-only idle assist; not production.
Run: python3 hardware/R2DTR18/idle_guard.py [--test]
"""
import copy, itertools, json, math, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'R2DTR17'))
import buffer_guard as r17
PIN='6ab2c8eedec09b084db398b5b882633ff8f575f6'
BIT_US=1e6/115200


def baseline():
    if r17.r16.git_blob(Path(r17.__file__).read_bytes())!=PIN:
        raise ValueError('R17 source mismatch')
    return r17.design(r17.baseline())


def design(old):
    from local_design import pair
    blocks=copy.deepcopy(old); logic=blocks[-1]; by={p['ref']:p for p in logic}
    for t,num,rail in [('A',101,'ADAPTER_5V'),('B',102,'+5V_L')]:
        n=lambda x:x+'_'+t
        p=by['UB'+str(num)]; ref='RIA'+str(num)
        if p['pins']['8'] is not None or p['pins']['9']!=p['pins']['7'] or p['pins']['10']!=rail or by['ROR'+str(num)]['value']!='4.7k 1%' or ref in by:
            raise ValueError('unexpected R17 baseline')
        # Spare channel 3: fixed high input, active low OE from complementary OR_INV.
        # 10k series limits overlap current; not an independent safety barrier.
        p['pins'].update({'8':n('IDLE_SRC'),'9':rail,'10':n('OR_INV')})
        logic.append(pair(ref,'10k 1%',n('IDLE_SRC'),n('TX_LOCAL')))
        by['ROR'+str(num)]['value']='2.2k 1%'
    return blocks


def settle(v,r,c,leak,assist=None):
    """One-node linear RC, initial 0V; optional (source voltage, series ohms)."""
    g=1/r; i=v/r-leak
    if assist is not None:
        a,s=assist; g+=1/s; i+=a/s
    eq=i/g; threshold=2.1
    return eq, None if eq<=threshold else -c/g*math.log1p(-threshold/eq)*1e6


def idle_screen():
    rows=[]
    for v,r,s,c,leak,voh in itertools.product((4.5,5.5),(148500,151500),(9900,10100),(10e-12,50e-12,100e-12,500e-12),(0,6e-6),(3.8,4.4)):
        # VOH 3.8 at 4.5V/16mA is a catalogue test point, extrapolation conditional.
        base,old=settle(v,r,c,leak)
        active,new=settle(v,r,c,leak,(voh,s))
        rows.append(dict(c_pF=round(c*1e12),old_us=old,new_us=new,old_idle_V=base,new_idle_V=active,normal_low_uA=(v/r+6e-6)*1e6,overlap_mA=(v/s+v/r+1e-6)*1000))
    return dict(cases=len(rows),by_cap={str(c):dict(cases=len(sub),old_max_us=max(x['old_us'] for x in sub),new_max_us=max(x['new_us'] for x in sub),old_halfbit_fail=sum(x['old_us']>BIT_US/2 for x in sub),new_halfbit_fail=sum(x['new_us']>BIT_US/2 for x in sub)) for c in (10,50,100,500) if (sub:=[x for x in rows if x['c_pF']==c])},normal_low_uA=max(x['normal_low_uA'] for x in rows),overlap_mA=max(x['overlap_mA'] for x in rows),new_idle_min_V=min(x['new_idle_V'] for x in rows),bit_us=BIT_US,physical=False)


def raw_screen():
    rows=[]
    for v,rwb,rwp,rb,rpd,ror,vbe,vsat,vol,vf in itertools.product((4.5,5.5),(2178,2222),(9900,10100),(4653,4747),(99000,101000),(2178,2222),(.55,.9),(.05,.3),(0,.7),(.2,.6)):
        sink=(v-vbe-vol)/rwb; ip=sink-vbe/rwp; drive=v-vsat
        load=2*(drive-vbe)/rb+drive/rpd+max(0,drive-vf)/ror+1e-6
        rows.append((sink,load/ip,drive-vf,(v-vf)/ror+1e-6))
    return dict(cases=len(rows),sink_max_mA=1000*max(x[0] for x in rows),pnp_beta_max=max(x[1] for x in rows),raw_high_min_V=min(x[2] for x in rows),delay_drive_max_mA=1000*max(x[3] for x in rows),low_max_V=2222*101e-6,low_margin_V=.5-2222*101e-6,physical=False)


def fault(raw,reset_ready,main='normal',assist='normal',capture=True,rated=True):
    """Logic contract only; no credit for a driven idle as physical isolation."""
    if main not in ('normal','stuck_on','open') or assist not in ('normal','open','stuck_high','stuck_low'):
        raise ValueError('invalid fault')
    if not rated:return 'UNKNOWN_RAIL'
    bad=(raw and capture) or not reset_ready
    primary=(not bad or main=='stuck_on') and main!='open'
    secondary=(bad and assist=='normal') or assist in ('stuck_high','stuck_low')
    if primary and secondary:return 'CONTENTION_LIMITED_NOT_QUALIFIED'
    if primary:return 'UNSAFE_DATA' if raw or not reset_ready else 'DATA'
    if secondary:return 'UNSAFE_IDLE_LOW' if assist=='stuck_low' else 'DRIVEN_IDLE_NOT_ISOLATION'
    return 'PASSIVE_IDLE_SETTLING'


def decision():
    # Production hard gates: never infer measured evidence from a calculation.
    criteria={'static_window':'CONDITIONAL','idle_settle':'CONDITIONAL','single_fault':'FAIL','partial_rail':'UNKNOWN','missed_capture':'FAIL','actual_adapter':'NOT_RUN','exact_stock_fit':'OPEN','physical':'NOT_RUN'}
    return dict(preferred_next_experiment='R18_IDLE_ASSIST',production='BLOCKED' if any(v!='PASS' for v in criteria.values()) else 'PASS',criteria=criteria,stop_new_variants_until='new component or measured evidence; G2 field work may progress independently')


def report():
    a=baseline();b=design(a)
    return dict(r17=r17.r16.topology(a),r18=r17.r16.topology(b),fields_equal=a[:8]==b[:8],idle=idle_screen(),raw=raw_screen(),fault_cases={str(k):fault(*k) for k in [(False,True),(True,True),(False,False),(True,True,'stuck_on'),(True,True,'normal','open'),(False,False,'normal','stuck_low'),(True,True,'normal','normal',False),(True,True,'normal','normal',True,False),(False,True,'normal','stuck_high')]},decision=decision())


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.a=baseline();cls.b=design(cls.a);cls.by={p['ref']:p for b in cls.b for p in b}
    def test_source_and_topology(self):
        self.assertEqual(r17.r16.topology(self.a)['refs'],222);t=r17.r16.topology(self.b);self.assertEqual(t['refs'],224);self.assertEqual(t['domains'],10);self.assertEqual(self.a[:8],self.b[:8])
    def test_no_mutation_and_delta(self):
        old=copy.deepcopy(self.a);design(self.a);self.assertEqual(old,self.a);before={p['ref']:p for b in old for p in b};self.assertEqual({k for k in before if before[k]!=self.by[k]},{'UB101','UB102','ROR101','ROR102'})
    def test_pin_mapping(self):
        for n,t,v in [(101,'A','ADAPTER_5V'),(102,'B','+5V_L')]:
            self.assertEqual({k:self.by[f'UB{n}']['pins'][k] for k in ('8','9','10')},{'8':'IDLE_SRC_'+t,'9':v,'10':'OR_INV_'+t});self.assertEqual(self.by[f'RIA{n}']['pins'],{'1':'IDLE_SRC_'+t,'2':'TX_LOCAL_'+t})
    def test_bad_base(self):
        b=copy.deepcopy(self.a);next(p for p in b[-1] if p['ref']=='UB101')['pins']['8']='WRONG'
        with self.assertRaises(ValueError):design(b)
    def test_idle_budget(self):
        s=idle_screen();self.assertEqual(s['cases'],128);self.assertLess(s['normal_low_uA'],50);self.assertLess(s['overlap_mA'],1);self.assertGreater(s['new_idle_min_V'],2.1);self.assertGreater(s['by_cap']['100']['old_halfbit_fail'],0);self.assertEqual(s['by_cap']['100']['new_halfbit_fail'],0);self.assertGreater(s['by_cap']['500']['new_max_us'],s['by_cap']['100']['new_max_us'])
    def test_rc_improves_all(self):
        for x in idle_screen()['by_cap'].values():self.assertLess(x['new_max_us'],x['old_max_us'])
    def test_raw_budget(self):
        s=raw_screen();self.assertEqual(s['cases'],1024);self.assertLess(s['sink_max_mA'],4);self.assertLess(s['pnp_beta_max'],10);self.assertLess(s['delay_drive_max_mA'],4);self.assertGreater(s['low_margin_V'],.25);self.assertGreater(s['raw_high_min_V'],2.1)
    def test_faults(self):
        self.assertEqual(fault(False,True),'DATA');self.assertEqual(fault(True,True),'DRIVEN_IDLE_NOT_ISOLATION');self.assertEqual(fault(True,True,'stuck_on'),'CONTENTION_LIMITED_NOT_QUALIFIED');self.assertEqual(fault(True,True,'normal','open'),'PASSIVE_IDLE_SETTLING');self.assertEqual(fault(False,False,'normal','stuck_low'),'UNSAFE_IDLE_LOW');self.assertEqual(fault(True,True,'normal','normal',False),'UNSAFE_DATA');self.assertEqual(fault(True,True,rated=False),'UNKNOWN_RAIL')
    def test_decision(self):self.assertEqual(decision()['production'],'BLOCKED')

if __name__=='__main__':
    if '--test' in sys.argv:unittest.main(argv=[sys.argv[0]],verbosity=2)
    else:print(json.dumps(report(),indent=2,sort_keys=True))
