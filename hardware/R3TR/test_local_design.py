import unittest,tempfile,re,json
from pathlib import Path
from local_design import design,screen
from generate_cad import generate
def parse(s):
    stack=[];root=None
    for t in re.findall(r'"(?:\\.|[^"\\])*"|[^\s()"]+|[()]',s):
        if t=='(':
            n=[]
            if stack:stack[-1].append(n)
            elif root is None:root=n
            else:raise ValueError('multiple roots')
            stack.append(n)
        elif t==')':stack.pop()
        else:stack[-1].append(json.loads(t) if t.startswith('"') else t)
    if stack or not root:raise ValueError('bad expression')
    return root

def fields(n,k):return [v for v in n if isinstance(v,list) and v and v[0]==k]
def f(n,k):return fields(n,k)[0]
def xy(n):return tuple(round(float(x)*10000) for x in f(n,'at')[1:3])

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts={p['ref']:p for b in design() for p in b};cls.temp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.temp.cleanup);cls.path=Path(cls.temp.name);cls.summary=generate(cls.path);cls.root=parse((cls.path/'R3TR.kicad_sch').read_text())
    def test_threshold(self):
        r=screen();self.assertEqual(r['corners'],8192);self.assertGreater(r['fall_V'][0],.8);self.assertLess(r['rise_V'][1],3.3);self.assertGreater(r['hysteresis_min_V'],.25)
    def test_headroom(self):
        r=screen();self.assertGreater(r['common_mode_margin_min_V'],1);self.assertGreater(r['reference_current_min_mA'],1)
    def test_indicator_not_interlock(self):
        self.assertGreater(screen()['local_indicator_threshold_V'][1],4.75);self.assertFalse(screen()['physical_acceptance'])
    def test_uart_current(self):
        a,b=screen()['uart_led_mA'];self.assertGreater(a,5);self.assertLess(b,15)
    def test_domains(self):
        for ch,b in enumerate(design()[:8],1):
            for p in b:
                for n in p['pins'].values():
                    self.assertTrue(n is None or n.startswith(f'F{ch}_') or n in ('+5V_L','GND_L',f'SIG{ch}'))
                    if n in ('+5V_L','GND_L',f'SIG{ch}'):self.assertIn(p['ref'],(f'UO{ch}',f'RP{ch}'))
    def test_uart_domains(self):
        self.assertEqual(self.parts['UXA']['pins']['5'],'GND_L');self.assertEqual(self.parts['UXB']['pins']['5'],'GND_A')
        self.assertEqual(self.parts['UXA']['pins']['6'],'MCU_RX');self.assertEqual(self.parts['UXB']['pins']['6'],'ADAPTER_RX')
        self.assertNotEqual(self.parts['J9']['pins']['1'],self.parts['JUSB']['pins']['1'])
        for p in ('UIA','UIB'):self.assertTrue(all(self.parts[p]['pins'][str(i)] is None for i in (4,6,8,10,12)))
    def test_no_rare_parts(self):
        self.assertTrue(all('SMD' not in p['foot'] for p in self.parts.values()));self.assertFalse(any(x in str(self.parts) for x in ('TPS3700','TXU0202','TLV1701','BAS70')))
    def test_diode_polarity(self):
        self.assertEqual(self.parts['DN1']['pins'],{'1':'F1_SENSE','2':'F1_RET'});self.assertEqual(self.parts['DP1']['pins'],{'1':'F1_P5','2':'F1_SENSE'})
    def test_actual_serialized_connections(self):
        root=self.root;lib={x[1]:x for x in fields(f(root,'lib_symbols'),'symbol')};labels={xy(x):x[1] for x in fields(root,'label')};nc={xy(x) for x in fields(root,'no_connect')};wires={}
        for x in fields(root,'wire'):
            a,b=[tuple(round(float(v)*10000) for v in t[1:3]) for t in f(x,'pts')[1:]];self.assertNotIn(a,wires);wires[a]=b
        actual={}
        for s in fields(root,'symbol'):
            ref=next(v[2] for v in fields(s,'property') if v[1]=='Reference');x,y=xy(s);pins={}
            for sub in fields(lib[f(s,'lib_id')[1]],'symbol'):
                for p in fields(sub,'pin'):
                    px,py=xy(p);ep=x+px,y-py;pin=f(p,'number')[1];pins[pin]=None if ep in nc else labels[wires[ep]]
            self.assertNotIn(ref,actual);actual[ref]=pins
        self.assertEqual(actual,{ref:p['pins'] for ref,p in self.parts.items()});self.assertEqual(len(wires),self.summary["pins"]-self.summary["nc"]);self.assertEqual(len(nc),self.summary["nc"])

if __name__=='__main__':unittest.main(verbosity=2)
