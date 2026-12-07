import unittest,tempfile,sys,csv
from pathlib import Path
from calibrated_window import design,prior,screen,threshold,calibrate,ref
from generate_cad import generate
from procurement_r11 import write
sys.path.append(str(Path(__file__).resolve().parents[2]/'tools'))
from audit_run9 import parse,fields,field

def xy(n):return tuple(round(float(x)*10000) for x in field(n,'at')[1:3])
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=prior();cls.new=design();cls.parts={p['ref']:p for b in cls.new for p in b};cls.wide=screen();cls.qualified=screen(.025,.005)
    def test_preserved_field(self):self.assertEqual(self.new[:8],self.old[:8])
    def test_exact_scope(self):
        a={p['ref']:p for p in self.old[-1]};b={p['ref']:p for p in self.new[-1]};self.assertEqual(len(self.parts),183)
        change={k for k in a if a[k]!=b[k]};self.assertEqual(change,{p+str(i) for p in ('RRT','RZ','RLT','RHT','RHB') for i in (101,102)})
        self.assertEqual(set(b)-set(a),{p+str(i) for p in ('RVL','RVH') for i in (101,102)})
    def test_trim_wiring(self):
        for tag,num,gnd in [('A',101,'GND_A'),('B',102,'GND_L')]:
            p=lambda n:self.parts[n+str(num)];n=lambda s:s+'_'+tag
            self.assertEqual(p('RVL')['pins'],{'1':n('LOW_TRIM'),'2':n('LOW_SENSE'),'3':n('LOW_SENSE')})
            self.assertEqual(p('RVH')['pins'],{'1':n('HIGH_TRIM'),'2':gnd,'3':gnd})
            self.assertEqual(p('RLT')['pins']['2'],n('LOW_TRIM'));self.assertEqual(p('RHB')['pins']['2'],n('HIGH_TRIM'))
    def test_calibration_equations(self):
        vr=ref(2.495,3900,10000,-.2e-6,.1e-6)
        for side,t,b,target in [('low',12000,10000,4.625),('high',22000,8200,5.375)]:
            r=calibrate(side,target,vr,.004,.2e-6,t,b)
            self.assertAlmostEqual(threshold(vr,.004,.2e-6,t+(r if side=='low' else 0),b+(r if side=='high' else 0)),target,places=11)
    def test_wide_fails(self):
        self.assertEqual(self.wide['initial_cases'],4096);self.assertEqual(self.wide['drift_cases'],2097152);self.assertEqual(self.wide['unreachable'],0);self.assertFalse(self.wide['static_window_pass'])
    def test_conditional_budget(self):
        r=self.qualified;self.assertEqual(r['drift_cases'],2097152);self.assertTrue(r['static_window_pass']);self.assertFalse(r['physical_acceptance']);self.assertGreater(r['common_mode_margin_at_4_5V'],.5);self.assertGreater(r['reference_feed_min_mA'],1)
        self.assertLess(r['thresholds_V']['low'][1],4.75);self.assertGreater(r['thresholds_V']['high'][0],5.25)
    def test_invalid_budget(self):
        with self.assertRaises(ValueError):screen(-.1,.005)
        with self.assertRaises(ValueError):screen(.025,.1)
    def test_bom(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'bom.csv';write(p);rows=list(csv.DictReader(p.open(encoding='utf-8-sig')))
            self.assertEqual(sum(int(r['quantity']) for r in rows),183);self.assertEqual({ref for row in rows for ref in row['references'].split()},set(self.parts));self.assertTrue(all(row['Turkey_listing'].startswith('https://') for row in rows))
    def test_actual_serialized_connections(self):
        with tempfile.TemporaryDirectory() as td:
            r=generate(td);root=parse((Path(td)/'R2DTR11.kicad_sch').read_text())
        lib={x[1]:x for x in fields(field(root,'lib_symbols'),'symbol')};labels={xy(x):x[1] for x in fields(root,'label')};nc={xy(x) for x in fields(root,'no_connect')};wires={}
        for x in fields(root,'wire'):
            a,b=[tuple(round(float(v)*10000) for v in t[1:3]) for t in field(x,'pts')[1:]];self.assertNotIn(a,wires);wires[a]=b
        actual={}
        for s in fields(root,'symbol'):
            ref=next(v[2] for v in fields(s,'property') if v[1]=='Reference');x,y=xy(s);pins={}
            for sub in fields(lib[field(s,'lib_id')[1]],'symbol'):
                for p in fields(sub,'pin'):
                    px,py=xy(p);ep=x+px,y-py;pins[field(p,'number')[1]]=None if ep in nc else labels[wires[ep]]
            self.assertNotIn(ref,actual);actual[ref]=pins
        self.assertEqual(actual,{ref:p['pins'] for ref,p in self.parts.items()});self.assertEqual((r['refs'],r['pins'],r['nc'],r['nets']),(183,497,24,136));self.assertEqual(len(wires),473);self.assertEqual(len(nc),24)
if __name__=='__main__':unittest.main(verbosity=2)
