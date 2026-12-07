import unittest,tempfile,sys,csv
from pathlib import Path
from fixed_rearm import design,prior,screen,selected_screen,fixed_drift,measured_pair,ref,threshold,timing_screen
from rearm_trace import trace,run
from generate_cad import generate
from procurement_r13 import write
sys.path.append(str(Path(__file__).resolve().parents[2]/'tools'))
from audit_run9 import parse,fields,field

def xy(n):return tuple(round(float(x)*10000) for x in field(n,'at')[1:3])
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=prior();cls.new=design();cls.parts={p['ref']:p for b in cls.new for p in b}
    def test_preserved_field(self):self.assertEqual(self.new[:8],self.old[:8])
    def test_scope(self):
        a={p['ref']:p for p in self.old[-1]};b={p['ref']:p for p in self.new[-1]}
        self.assertEqual(len(self.parts),233);self.assertEqual(len(set(b)-set(a)),24);self.assertEqual(set(a)-set(b),{'RVL101','RVH101','RVL102','RVH102'})
        self.assertEqual({k for k in a.keys()&b.keys() if a[k]!=b[k]},{p+str(i) for p in ('RLT','RHB','UI') for i in (101,102)})
    def test_pinout(self):
        for tag,num,rail,gnd in [('A',101,'ADAPTER_5V','GND_A'),('B',102,'+5V_L','GND_L')]:
            n=lambda x:x+'_'+tag;p=lambda x:self.parts[x+str(num)]['pins']
            self.assertEqual(p('UMO'),dict(zip(map(str,range(1,17)),(gnd,n('RECOVERY'),rail,None,None,None,None,gnd,gnd,gnd,gnd,None,n('HOLD'),n('MONO_C'),n('MONO_RC'),rail))))
            self.assertEqual(p('UI')['13'],n('RAW_BAD'));self.assertEqual(p('UI')['12'],n('RECOVERY'));self.assertEqual(p('CMO'),{'1':n('MONO_C'),'2':n('MONO_RC')});self.assertEqual(p('RMO'),{'1':rail,'2':n('MONO_RC')})
            self.assertEqual(p('QMD')['1'],p('QD')['1']);self.assertEqual(p('QMF')['1'],p('QF')['1']);self.assertEqual(p('RMDB')['1'],n('HOLD'))
            self.assertEqual(p('RLS')['2'],n('LOW_SENSE'));self.assertEqual(p('RHS')['2'],gnd);self.assertEqual(p('JE')['1'],n('QUAL_5V'))
    def test_isolation(self):
        for p in self.new[-1]:
            ns=set(p['pins'].values())
            if p['ref'] not in ('UX101','UX102'):self.assertFalse('GND_A' in ns and 'GND_L' in ns)
    def test_selection_limits(self):
        s=selected_screen();self.assertEqual(s['nominal_pairs'],{'low':(750,15000),'high':(1000,10000)});self.assertEqual([s['result'][k]['nominal_within_5mV'] for k in ('low','high')],[186,208]);self.assertGreater(s['result']['high']['unmeasured_max_error_V'],.04);self.assertEqual(sum(x['unsafe'] for x in s['faults']),4)
    def test_measured_selection(self):
        vr=ref(2.495,3900,10000,0,0);a=measured_pair('high',5.375,vr,0,0,22000,[1000,10030.4,8200]);self.assertTrue(a['within_budget']);self.assertEqual(a['indices'],[0,1]);self.assertTrue(a['installed_threshold_recheck_required']);self.assertFalse(measured_pair('high',5.375,vr,0,0,22000,[1000,10000])['within_budget'])
        with self.assertRaises(ValueError):measured_pair('high',5.375,vr,0,0,22000,[1000])
    def test_drift(self):
        a=fixed_drift(.034,.01);b=fixed_drift(.025,.005);self.assertFalse(a['static_pass']);self.assertTrue(b['static_pass']);self.assertFalse(b['physical_acceptance']);self.assertEqual(sum(x['corners'] for x in a['results'].values()),524288)
    def test_timing_margin(self):
        s=timing_screen();self.assertEqual(s['corners'],8);self.assertGreater(s['conditional_margin_ms'],2);self.assertFalse(s['physical_acceptance'])
    def test_sequences(self):
        with tempfile.TemporaryDirectory() as td:
            r=run(td);p=r['results'];self.assertEqual(r['samples'],24948);self.assertEqual(p['short_dip']['enable_transitions_ms'],[44.45,164.4]);self.assertEqual(p['missed_trigger']['enable_transitions_ms'][-1],120.1);self.assertEqual(p['repeated_dips']['enable_transitions_ms'][-1],166.65);self.assertEqual(p['chatter']['enabled_samples'],0);self.assertFalse(r['physical_acceptance'])
    def test_bom(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'bom.csv';write(p)
            with p.open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
            self.assertEqual(sum(int(r['quantity']) for r in rows),233);self.assertEqual({ref for row in rows for ref in row['references'].split()},set(self.parts));self.assertTrue(all(row['Turkey_listing'].startswith('https://') for row in rows));self.assertFalse(any('trim' in row['value'] for row in rows))
    def test_actual_serialized_connections(self):
        with tempfile.TemporaryDirectory() as td:
            r=generate(td);root=parse((Path(td)/'R2DTR13.kicad_sch').read_text())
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
        self.assertEqual(actual,{ref:p['pins'] for ref,p in self.parts.items()});self.assertEqual((r['refs'],r['pins'],r['nc'],r['nets']),(233,631,26,168));self.assertEqual(len(wires),605);self.assertEqual(len(nc),26)
if __name__=='__main__':unittest.main(verbosity=2)
