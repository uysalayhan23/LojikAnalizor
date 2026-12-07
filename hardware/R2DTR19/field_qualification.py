"""R19 G2 field-only resistor and qualification candidate; no physical acceptance.
Run python hardware/R2DTR19/field_qualification.py [--test | --records path].
"""
import copy, itertools, json, math, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'R2DTR18'))
import idle_guard as r18
PIN='f84aa8be8ad979171ffc34b44d4d622a0a923fdc'
MPN='FMP100FRF52-2K4'
VOLTAGES=(4.5,5.5,10.8,13.2,19.2,28.8)
TEMPS=(-20,25,85)


def baseline():
    if r18.r17.r16.git_blob(Path(r18.__file__).read_bytes())!=PIN:
        raise ValueError('R18 source mismatch')
    return r18.design(r18.baseline())


def design(old):
    b=copy.deepcopy(old)
    for ch,block in enumerate(b[:8],1):
        by={p['ref']:p for p in block}; f=f'F{ch}_'
        for prefix,a,z in [('RBH','HB','RET'),('RBL','RECT','LB')]:
            mid=f+'BIAS_'+prefix[-1]+'_MID'
            for ref,pins in [(prefix+str(ch),{'1':f+a,'2':mid}),(prefix+'X'+str(ch),{'1':mid,'2':f+z})]:
                p=by[ref]
                if p['value']!='2.4k 1% 0.5W' or p['pins']!=pins:raise ValueError('unexpected split bias '+ref)
                p['value']='2.4k 1% 1W Yageo '+MPN
                # Retain existing generous pad pitch; actual body/lead fit unqualified.
        if by['UO'+str(ch)]['value']!='PC817' or by['RP'+str(ch)]['value']!='4.7k':raise ValueError('unexpected input topology')
    return b


def power_screen():
    # Worst voltage across a branch; TCR 100ppm/K conservative allowance.
    # 0.5W comparator assumes same hypothetical derating, not original MPN evidence.
    out=[]
    for t,v,a,b,fault in itertools.product((-20,25,70,85,100),VOLTAGES,(-1,1),(-1,1),('normal','first_short','second_short')):
        tol=.01+abs(t-25)*100e-6
        ra=2400*(1+a*tol);rb=2400*(1+b*tol)
        if fault=='first_short':ra=0
        if fault=='second_short':rb=0
        i=v/(ra+rb);p=max(ra,rb)*i*i
        rating=max(0,min(1,(155-t)/85))
        out.append(dict(t=t,v=v,fault=fault,p=p,old_limit=.5*rating,new_limit=rating,current=i))
    return dict(cases=len(out),normal_max_W=max(x['p'] for x in out if x['fault']=='normal'),single_short_max_W=max(x['p'] for x in out if x['fault']!='normal'),by_temp={str(t):dict(single_short_max_W=max(x['p'] for x in out if x['t']==t and x['fault']!='normal'),old_80pct_fail=sum(x['p']>.8*x['old_limit'] for x in out if x['t']==t),new_80pct_fail=sum(x['p']>.8*x['new_limit'] for x in out if x['t']==t)) for t in (-20,25,70,85,100)},physical=False)


def ctr_screen():
    # Historical generic SPICE minimum IF values from R12; no new SPICE replay.
    mins={3.3:5.604212,5:5.839376,12:6.232579,24:6.469590}
    rows=[]
    for v,r,leak in itertools.product((4.75,5.25),(4653,4747),(0,1e-6)):
        # Design target 0.2*VCC, stricter than AVR 0.3*VCC low limit.
        sink=(.8*v/r+leak)*1000
        rows.append(sink)
    req=max(rows)
    return dict(cases=len(rows),sink_target_max_mA=req,required_effective_CTR_percent={str(k):100*req/i for k,i in mins.items()},headroom_3V3='FAIL_HISTORICAL',physical=False)


def thermal_screen():
    # Conditional intact feedback with assumed sense voltage / beta; not DC SOA.
    rows=[]
    for t,v,vs,r,beta,short in itertools.product(TEMPS,VOLTAGES,(.5,.8),(90.09,91.91),(40,200),(False,True)):
        bias=v/(2376 if short else 4752)
        led=vs/r+bias/beta
        # pessimistic single pass V*I, including estimated base current; no shared heat model
        p=v*(led+bias/beta);limit=.625-.005*max(t-25,0)
        rows.append(dict(t=t,v=v,p=p,limit=limit,source=v*(led+2*bias)))
    return dict(cases=len(rows),max_pass_W=max(x['p'] for x in rows),max_eight_source_W=8*max(x['source'] for x in rows),over_80pct_rating=sum(x['p']>.8*x['limit'] for x in rows),over_rating=sum(x['p']>x['limit'] for x in rows),SOA='UNKNOWN',reverse='UNKNOWN_HOT_LEAKAGE',physical=False)


def expected_keys():return set(itertools.product(range(1,9),TEMPS,VOLTAGES,('on','off')))


def evaluate(records):
    """Validate a complete measurement dataset; never certify physical provenance.
    Endpoint grid, actual local supply and stated expanded uncertainties required.
    The caller must verify trace provenance separately. Synthetic records never pass.
    """
    seen=set();fail=[]
    for row in records:
        k=tuple(row[x] for x in ('channel','temp_C','nominal_input_V','state'))
        if k not in expected_keys() or k in seen:raise ValueError('unexpected or duplicate point')
        seen.add(k)
        fields=('vcc_V','vcc_u_V','sig_V','sig_u_V','if_mA','if_u_mA','delay_us','delay_u_us','actual_input_V','input_u_V')
        if any(type(row[x]) not in (int,float) or not math.isfinite(row[x]) for x in fields):raise ValueError('invalid numeric value')
        if any(row[x]<0 for x in fields):raise ValueError('negative value')
        if row.get('origin')!='MEASURED' or not isinstance(row.get('trace_id'),str) or not row['trace_id'].strip() or not isinstance(row.get('lot'),str) or not row['lot'].strip():fail.append((k,'provenance'))
        vlo=row['vcc_V']-row['vcc_u_V'];vhi=row['vcc_V']+row['vcc_u_V']
        if not 4.75<=vlo<=vhi<=5.25:fail.append((k,'supply'))
        # Require actual input setting within 1% of named endpoint; off denotes zero input.
        target=k[2] if k[3]=='on' else 0
        if abs(row['actual_input_V']-target)+row['input_u_V']>max(.02,.01*target):fail.append((k,'input'))
        if row['delay_us']+row['delay_u_us']>25:fail.append((k,'delay'))
        if k[3]=='on':
            if row['sig_V']+row['sig_u_V']>.2*vlo:fail.append((k,'low_margin'))
            if row['if_mA']-row['if_u_mA']<=0:fail.append((k,'IF'))
        else:
            if row['sig_V']-row['sig_u_V']<.7*vhi:fail.append((k,'high_margin'))
            if row['if_mA']+row['if_u_mA']>.1:fail.append((k,'off_IF'))
    missing=expected_keys()-seen
    return dict(points=len(seen),required=len(expected_keys()),missing=len(missing),failures=fail,status='INCOMPLETE' if missing else 'FAIL' if fail else 'RECORD_SCREEN_PASS',physical_acceptance=False)


def report():
    a=baseline();b=design(a);return dict(r18=r18.r17.r16.topology(a),r19=r18.r17.r16.topology(b),logic_equal=a[-1]==b[-1],power=power_screen(),ctr=ctr_screen(),thermal=thermal_screen(),calibration=evaluate([]))


class Tests(unittest.TestCase):
    def test_overlay(self):
        a=baseline();b=design(a);self.assertEqual(a[-1],b[-1]);self.assertEqual(r18.r17.r16.topology(a),r18.r17.r16.topology(b));self.assertEqual(sum(p!=q for x,y in zip(a,b) for p,q in zip(x,y)),32);self.assertNotEqual(a,b)
    def test_wrong_baseline(self):
        a=baseline();a[0][3]['value']='wrong'
        with self.assertRaises(ValueError):design(a)
    def test_power(self):
        s=power_screen();self.assertEqual(s['cases'],360);self.assertGreater(s['by_temp']['100']['old_80pct_fail'],0);self.assertTrue(all(x['new_80pct_fail']==0 for x in s['by_temp'].values()));self.assertGreater(s['single_short_max_W'],s['normal_max_W'])
    def test_ctr(self):self.assertGreater(ctr_screen()['required_effective_CTR_percent']['5'],10);self.assertEqual(ctr_screen()['headroom_3V3'],'FAIL_HISTORICAL')
    def test_thermal(self):self.assertEqual(thermal_screen()['cases'],288);self.assertEqual(thermal_screen()['SOA'],'UNKNOWN');self.assertGreater(thermal_screen()['over_80pct_rating'],0)
    def test_missing(self):self.assertEqual(evaluate([])['missing'],288)
    def test_synthetic_and_uncertainty(self):
        row=dict(channel=1,temp_C=25,nominal_input_V=5.5,state='on',vcc_V=5,vcc_u_V=.01,sig_V=.99,sig_u_V=.02,if_mA=6,if_u_mA=.1,delay_us=24,delay_u_us=2,actual_input_V=5.5,input_u_V=.01,origin='SYNTHETIC',trace_id='fixture',lot='fixture')
        self.assertEqual({x[1] for x in evaluate([row])['failures']},{'provenance','low_margin','delay'})
        with self.assertRaises(ValueError):evaluate([row,row])
        row['sig_V']=float('nan')
        with self.assertRaises(ValueError):evaluate([row])

if __name__=='__main__':
    if '--test' in sys.argv:unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif '--records' in sys.argv:print(json.dumps(evaluate(json.loads(Path(sys.argv[2]).read_text())),indent=2))
    else:print(json.dumps(report(),indent=2,sort_keys=True))
