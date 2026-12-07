"""R20 separate reverse candidate and evidence gates; no physical acceptance."""
import copy, hashlib, itertools, json, math, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'R2DTR19'))
import field_qualification as r19
PIN='4afbbae6ff7f412f67ff2765857ba72e1b158ed7'


def baseline():
    if r19.r18.r17.r16.git_blob(Path(r19.__file__).read_bytes())!=PIN:
        raise ValueError('R19 mismatch')
    return r19.design(r19.baseline())


def design(old):
    from local_design import D
    b=copy.deepcopy(old)
    for n,block in enumerate(b[:8],1):
        p=next(x for x in block if x['ref']==f'DR{n}')
        if p['value']!='1N5819' or p['pins']!={'1':f'F{n}_RECT','2':f'F{n}_IN'}:
            raise ValueError('wrong reverse diode')
        p.update(value='Vishay BAV21-TAP',foot=D)
    return b


def headroom():
    out={}
    # Forward drop envelopes are assumed, especially at cold temperature.
    for name,vd in [('1N5819',(.15,.45)),('BAV21',(.55,1.1))]:
        for v in (2.97,3.3,4.5,5.5,10.8,13.2,19.2,28.8):
            h=[v-d-f-s-t-2*c for d,f,s,t,c in itertools.product(vd,(1,1.4),(.5,.8),(.5,.8),(.1,.25))]
            out[f'{name}:{v}']=dict(cases=len(h),min_V=min(h),negative=sum(x<0 for x in h),below_0p2=sum(x<.2 for x in h))
    return out


def faults(blocks):
    """FMEA keyed to real component references. Not an electrical solver."""
    rows=[]
    rules={'DR':('NO_INPUT','REVERSE_BLOCK_LOST'), 'RSH':('NO_INPUT','HIGH_LIMIT_LOST'), 'RSL':('NO_INPUT','LOW_LIMIT_LOST'), 'QHP':('NO_INPUT','HIGH_LIMIT_LOST'), 'QLP':('NO_INPUT','LOW_LIMIT_LOST'), 'QHF':('HIGH_LIMIT_LOST','HIGH_PASS_OFF_EXPECTED'), 'QLF':('LOW_LIMIT_LOST','LOW_PASS_OFF_EXPECTED'), 'RBH':('HIGH_DRIVE_LOST','HIGH_BIAS_STRESS'), 'RBHX':('HIGH_DRIVE_LOST','HIGH_BIAS_STRESS'), 'RBL':('LOW_DRIVE_LOST','LOW_BIAS_STRESS'), 'RBLX':('LOW_DRIVE_LOST','LOW_BIAS_STRESS'), 'DL':('LED_REVERSE_CLAMP_LOST','LED_BYPASSED'), 'RP':('OUTPUT_UNDEFINED','OUTPUT_OVERCURRENT')}
    for ch,b in enumerate(blocks[:8],1):
        by={p['ref']:p for p in b}
        for prefix,states in rules.items():
            p=by[prefix+str(ch)]
            if len(p['pins']) not in (2,3):raise ValueError('bad pin count')
            for mode,state in zip(('open','short'),states):
                # BJT short = C-E only, open = C path only. Other pin faults unqualified.
                pins=['1','3'] if len(p['pins'])==3 else ['1','2']
                rows.append(dict(channel=ch,ref=p['ref'],mode=mode,nets=[p['pins'][k] for k in pins],effect=state,physical=False))
        p=by['UO'+str(ch)]; pins=p['pins']
        for pair,effect in [(('1','2'),'LED_BYPASSED'),(('3','4'),'FALSE_ACTIVE'),(('1','3'),'BARRIER_BREACH')]:
            rows.append(dict(channel=ch,ref=p['ref'],mode='short',nets=[pins[k] for k in pair],effect=effect,physical=False))
    return rows


def bbm_screen(blocks):
    p=next(p for p in blocks[-1] if p['ref']=='SW9')
    if p['pins']!={'1':'USB_5V','2':'+5V_L','3':'EXT_5V'}:raise ValueError('SW9 mismatch')
    # Illustrative source resistance and overlap; no actual switch specification.
    currents=[abs(a-b)/(r+s) for a,b,r,s in itertools.product((4.75,5.25),(4.75,5.25),(.05,.5),(.05,.5))]
    # Capacitor discharge with constant load, only until voltage reaches zero.
    gaps=[max(0,v-i*t/c) for v,i,t,c in itertools.product((4.75,5.25),(.01,.05,.1),(.0001,.001,.01),(80e-6,120e-6))]
    return dict(overlap_cases=len(currents),overlap_max_A=max(currents),gap_cases=len(gaps),gap_below_4p5=sum(v<4.5 for v in gaps),gap_min_V=min(gaps),physical=False)


def bbm_trace(events):
    """Contact-state event contract, not sampled waveform proof of BBM."""
    if len(events)<3:raise ValueError('incomplete transition')
    last=-1; prev=None; gap_start=None; gaps=[]; overlap=False
    for t,a,b in events:
        if type(t) is not int or t<=last or type(a) is not bool or type(b) is not bool:raise ValueError('bad event')
        state=(a,b); overlap|=a and b
        if state==(False,False) and prev!=state:gap_start=t
        if state!=(False,False) and prev==(False,False):gaps.append(t-gap_start)
        last=t;prev=state
    ends=(tuple(events[0][1:]),tuple(events[-1][1:]))
    return dict(overlap=overlap,gaps_us=gaps,conditional_bbm=not overlap and bool(gaps) and ends in (((True,False),(False,True)),((False,True),(True,False))),physical=False)


def evaluate(records,root):
    """Extend R19 with hash-verified trace bytes, temperature, paired order and lot.
    Hash and metadata do not establish measurement authenticity; never release hardware.
    """
    base=r19.evaluate(records); problems=[]; pairs={}; lots={}; digests=set(); root=Path(root).resolve()
    for r in records:
        k=tuple(r[x] for x in ('channel','temp_C','nominal_input_V','state'))
        for key in ('actual_temp_C','temp_u_C','timestamp_us'):
            if type(r.get(key)) not in (int,float) or not math.isfinite(r[key]):raise ValueError('bad metadata '+key)
        if r['temp_u_C']<0 or abs(r['actual_temp_C']-k[1])+r['temp_u_C']>2:problems.append((k,'temperature'))
        if type(r['timestamp_us']) is not int or r['timestamp_us']<0:raise ValueError('bad timestamp')
        lots.setdefault(k[0],set()).add(r.get('lot',''))
        pairs.setdefault(k[:3],{})[k[3]]=r['timestamp_us']
        name=r.get('waveform_file'); digest=r.get('waveform_sha256')
        if not isinstance(name,str) or not name or not isinstance(digest,str):problems.append((k,'trace_missing'));continue
        p=(root/name).resolve()
        if not p.is_relative_to(root) or not p.is_file():problems.append((k,'trace_missing'));continue
        if p.stat().st_size==0 or p.stat().st_size>16*1024*1024:problems.append((k,'trace_size'));continue
        actual=hashlib.sha256(p.read_bytes()).hexdigest()
        if actual!=digest or actual in digests:problems.append((k,'trace_hash_or_reuse'))
        digests.add(actual)
    for k,p in pairs.items():
        if len(p)==2 and p['off']<=p['on']:problems.append((k,'order'))
    for ch,ls in lots.items():
        if len(ls)!=1:problems.append((ch,'lot_inconsistent'))
    base['extended_failures']=problems
    base['status']='INCOMPLETE' if base['missing'] else 'FAIL' if problems or base['failures'] else 'RECORD_SCREEN_PASS'
    return base


def report():
    a=baseline();b=design(a);f=faults(b)
    return dict(topology=r19.r18.r17.r16.topology(b),logic_equal=a[-1]==b[-1],headroom=headroom(),fault_count=len(f),fault_effects={k:sum(x['effect']==k for x in f) for k in sorted({x['effect'] for x in f})},bbm=bbm_screen(b),records=evaluate([],'.'),production='BLOCKED')


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.a=baseline();cls.b=design(cls.a)
    def test_overlay(self):
        self.assertEqual(self.a[-1],self.b[-1]);self.assertEqual(r19.r18.r17.r16.topology(self.a),r19.r18.r17.r16.topology(self.b));self.assertEqual(sum(p!=q for x,y in zip(self.a,self.b) for p,q in zip(x,y)),8)
    def test_headroom(self):
        h=headroom();self.assertGreater(h['BAV21:4.5']['negative'],0);self.assertGreater(h['BAV21:2.97']['negative'],0);self.assertEqual(h['BAV21:10.8']['negative'],0)
    def test_faults(self):
        f=faults(self.b);self.assertEqual(len(f),232);self.assertEqual(sum(x['effect']=='BARRIER_BREACH' for x in f),8);self.assertEqual(sum(x['effect']=='HIGH_LIMIT_LOST' for x in f),24)
    def test_bbm(self):
        s=bbm_screen(self.b);self.assertEqual(s['overlap_max_A'],5);self.assertGreater(s['gap_below_4p5'],0);self.assertTrue(bbm_trace([(0,True,False),(10,False,False),(30,False,True)])['conditional_bbm']);self.assertFalse(bbm_trace([(0,True,False),(10,True,True),(30,False,True)])['conditional_bbm'])
    def test_missing(self):self.assertEqual(evaluate([],'.')['missing'],288)
    def test_records(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'trace';p.write_bytes(b'synthetic fixture');h=hashlib.sha256(p.read_bytes()).hexdigest()
            a=dict(channel=1,temp_C=25,nominal_input_V=5.5,state='on',vcc_V=5,vcc_u_V=.01,sig_V=.5,sig_u_V=.01,if_mA=6,if_u_mA=.1,delay_us=10,delay_u_us=1,actual_input_V=5.5,input_u_V=.01,origin='SYNTHETIC',trace_id='fixture',lot='A',actual_temp_C=26,temp_u_C=2,timestamp_us=20,waveform_file='trace',waveform_sha256=h)
            b=dict(a,state='off',actual_input_V=0,sig_V=5,if_mA=0,if_u_mA=.01,timestamp_us=10,lot='B')
            result=evaluate([a,b],d);self.assertEqual({x[1] for x in result['extended_failures']},{'temperature','trace_hash_or_reuse','order','lot_inconsistent'});self.assertFalse(result['physical_acceptance'])
            self.assertIn('trace_missing',{x[1] for x in evaluate([dict(a,waveform_file='../outside')],d)['extended_failures']})

if __name__=='__main__':
    if '--test' in sys.argv:unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif '--records' in sys.argv:print(json.dumps(evaluate(json.loads(Path(sys.argv[2]).read_text()),sys.argv[3]),indent=2))
    else:print(json.dumps(report(),indent=2,sort_keys=True))
