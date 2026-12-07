import unittest,tempfile,sys,csv
from pathlib import Path
from dynamic_guard import design,prior,screen,evolve,crossing,permit
from guard_sequences import trace,run
from generate_cad import generate
from procurement_r12 import write
sys.path.append(str(Path(__file__).resolve().parents[2]/'tools'))
from audit_run9 import parse,fields,field

def xy(n):return tuple(round(float(x)*10000) for x in field(n,'at')[1:3])
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=prior();cls.new=design();cls.parts={p['ref']:p for b in cls.new for p in b}
    def test_preserved_field(self):self.assertEqual(self.new[:8],self.old[:8])
    def test_reference_uniqueness_and_scope(self):
        self.assertEqual(len(self.parts),213)
        a={p['ref']:p for p in self.old[-1]};b={p['ref']:p for p in self.new[-1]}
        self.assertEqual(len(set(b)-set(a)),30);self.assertEqual(set(a)-set(b),set())
        self.assertEqual({k for k in a if a[k]!=b[k]},{p+str(i) for p in ('UPG','RPG','RPGD','UI') for i in (101,102)})
    def test_wiring(self):
        for tag,num,gnd,receiver in [('A',101,'GND_A',102),('B',102,'GND_L',101)]:
            n=lambda s:s+'_'+tag;p=lambda s:self.parts[s+str(num)]['pins']
            self.assertEqual(p('UI')['3'],n('PG_RAW'));self.assertEqual(p('UI')['4'],n('RAW_BAD'));self.assertEqual(p('UI')['5'],n('TIMER_IN'));self.assertEqual(p('UI')['6'],n('TIMER_BAD'));self.assertEqual(p('UI')['9'],n('PG_WIRED'));self.assertEqual(p('UI')['8'],n('PG_INV'));self.assertEqual(p('UI')['11'],n('PG_INV'));self.assertEqual(p('UI')['10'],n('PG'))
            self.assertEqual(p('QD'),{'1':n('DIS_C'),'2':n('DIS_B'),'3':gnd});self.assertEqual(p('QF')['1'],n('PG_WIRED'));self.assertEqual(p('QT')['1'],n('PG_WIRED'));self.assertEqual(p('RTD'),{'1':n('TIMER'),'2':n('DIS_C')});self.assertEqual(self.parts['UX'+str(receiver)]['pins']['7'],n('PG'))
            self.assertEqual(p('JE')['1'],n('QUAL_5V'));self.assertEqual(p('UPG')['1'],n('PG_RAW'));self.assertEqual(p('UPG')['7'],n('PG_RAW'))
    def test_domains(self):
        for p in self.new[-1]:
            ns=set(p['pins'].values())
            if p['ref'] not in ('UX101','UX102'):self.assertFalse('GND_A' in ns and 'GND_L' in ns)
    def test_corners_and_trim_faults(self):
        r=screen();self.assertEqual(r['corners'],768);self.assertGreater(r['enable_delay_ms'][0],15);self.assertLess(r['enable_delay_ms'][1],80);self.assertLess(r['timer_reset_ms'][1],4);self.assertEqual(r['retained_after_100us_dip'],768);self.assertEqual(sum(x['unsafe_threshold'] for x in r['trim_faults']),2);self.assertFalse(r['physical_acceptance'])
    def test_rc_solution(self):
        t=crossing(.1,1.7,5,100000,1000000,1e-6,0);self.assertAlmostEqual(evolve(.1,t,5,100000,1000000,1e-6,0),1.7,places=12)
        self.assertIsNone(crossing(.1,6,5,100000,1000000,1e-6,0))
    def test_permit(self):
        for a in (False,True):
            for b in (False,True):
                self.assertEqual(permit(a,b,5)=='ENABLE_CANDIDATE',a and b);self.assertEqual(permit(a,b,4.49),'UNQUALIFIED');self.assertEqual(permit(a,b,5.51),'UNQUALIFIED')
    def test_sequences(self):
        with tempfile.TemporaryDirectory() as td:
            r=run(td);p=r['patterns'];self.assertEqual(p['short_dip']['enable_transitions'][-1],100.1);self.assertGreater(p['long_dip']['enable_transitions'][-1],120);self.assertEqual(p['chatter']['enabled_samples'],0);self.assertFalse(r['physical_acceptance'])
    def test_bom(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'bom.csv';write(p)
            with p.open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
            self.assertEqual(sum(int(r['quantity']) for r in rows),213);self.assertEqual({ref for row in rows for ref in row['references'].split()},set(self.parts));self.assertTrue(all(row['Turkey_listing'].startswith('https://') for row in rows))
    def test_actual_serialized_connections(self):
        with tempfile.TemporaryDirectory() as td:
            r=generate(td);root=parse((Path(td)/'R2DTR12.kicad_sch').read_text())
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
        self.assertEqual(actual,{ref:p['pins'] for ref,p in self.parts.items()});self.assertEqual((r['refs'],r['pins'],r['nc'],r['nets']),(213,563,18,156));self.assertEqual(len(wires),545);self.assertEqual(len(nc),18)
if __name__=='__main__':unittest.main(verbosity=2)
