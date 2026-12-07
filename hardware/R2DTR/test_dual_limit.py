import unittest,tempfile
from pathlib import Path
from dual_limit import design,screen,prior
from generate_cad import generate
from test_local_design import parse,fields,f,xy
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=screen();cls.parts={p['ref']:p for b in design() for p in b}
    def test_voltage_range(self):
        self.assertEqual(self.r['corners'],4608)
        self.assertEqual(self.r['voltage_cases']['3.3']['negative_headroom_count'],192)
        self.assertFalse(self.r['3V3_universal_accepted'])
        for v,r in self.r['voltage_cases'].items():
            if float(v)>=4.5:self.assertGreater(r['min_headroom_V'],0)
    def test_conditional_fault_bound(self):
        r=self.r['voltage_cases']['28.8'];self.assertLess(r['conditional_one_pass_short_LED_max_mA'],10);self.assertLess(r['sense_resistor_upper_W'],.01);self.assertLess(r['bias_resistor_upper_W'],.5);self.assertFalse(self.r['physical_acceptance'])
    def test_mirrored_feedback(self):
        for i in range(1,9):
            n=lambda x:'F'+str(i)+'_'+x
            self.assertEqual(self.parts['QHF'+str(i)]['pins'],dict(zip('123',map(n,('RECT','HE','HB')))))
            self.assertEqual(self.parts['QLF'+str(i)]['pins'],dict(zip('123',map(n,('RET','LE','LB')))))
            self.assertEqual(self.parts['QHP'+str(i)]['pins'],dict(zip('123',map(n,('HE','HB','LED_A')))))
            self.assertEqual(self.parts['QLP'+str(i)]['pins'],dict(zip('123',map(n,('LE','LB','LED_K')))))
    def test_reverse_diodes(self):
        for i in range(1,9):
            n=lambda x:f'F{i}_{x}'
            self.assertEqual(self.parts['DR'+str(i)]['pins'],{'1':n('RECT'),'2':n('IN')})
            self.assertEqual(self.parts['DL'+str(i)]['pins'],{'1':n('LED_A'),'2':n('LED_K')})
    def test_domains(self):
        for i,b in enumerate(design()[:8],1):
            for p in b:
                for n in p['pins'].values():
                    self.assertTrue(n.startswith(f'F{i}_') or n in ('+5V_L','GND_L',f'SIG{i}'))
                    if not n.startswith(f'F{i}_'):self.assertIn(p['ref'],(f'UO{i}',f'RP{i}'))
        self.assertEqual(design()[-1],prior()[-1]);self.assertEqual(len(self.parts),133)
    def test_pin_readback(self):
        with tempfile.TemporaryDirectory() as td:
            r=generate(td);root=parse((Path(td)/'R2DTR.kicad_sch').read_text())
        lib={x[1]:x for x in fields(f(root,'lib_symbols'),'symbol')};labels={xy(x):x[1] for x in fields(root,'label')};nc={xy(x) for x in fields(root,'no_connect')};wires={}
        for w in fields(root,'wire'):
            a,b=[tuple(round(float(v)*10000) for v in t[1:3]) for t in f(w,'pts')[1:]];self.assertNotIn(a,wires);wires[a]=b
        actual={}
        for s in fields(root,'symbol'):
            ref=next(v[2] for v in fields(s,'property') if v[1]=='Reference');x,y=xy(s);pins={}
            for sub in fields(lib[f(s,'lib_id')[1]],'symbol'):
                for p in fields(sub,'pin'):
                    px,py=xy(p);ep=x+px,y-py;pins[f(p,'number')[1]]=None if ep in nc else labels[wires[ep]]
            self.assertNotIn(ref,actual);actual[ref]=pins
        self.assertEqual(actual,{ref:p['pins'] for ref,p in self.parts.items()});self.assertEqual(len(wires),351);self.assertEqual(len(nc),26);self.assertEqual(r['nets'],100)
if __name__=='__main__':unittest.main(verbosity=2)
