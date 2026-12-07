import unittest,tempfile,re,sys
from pathlib import Path
from design_r10 import design,screen,prior
from generate_cad import generate
from spice_r10 import deck,scenarios
sys.path.append(str(Path(__file__).resolve().parents[2]/'tools'))
from audit_run9 import parse,fields,field

def xy(n):return tuple(round(float(x)*10000) for x in field(n,'at')[1:3])
class TestR10(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blocks=design();cls.parts={p['ref']:p for b in cls.blocks for p in b}
    def test_split_only_field(self):
        for ch,(a,b) in enumerate(zip(prior()[:8],self.blocks[:8]),1):
            orig={p['ref']:p for p in a};new={p['ref']:p for p in b}
            self.assertEqual(len(b),len(a)+2)
            for side in ('H','L'):
                k=f'RB{side}{ch}';x=f'RB{side}X{ch}';mid=f'F{ch}_BIAS_{side}_MID'
                self.assertEqual(new[k]['pins'],{'1':orig[k]['pins']['1'],'2':mid});self.assertEqual(new[x]['pins'],{'1':mid,'2':orig[k]['pins']['2']});self.assertEqual(new[k]['value'],new[x]['value']);self.assertEqual(new[k]['value'],'2.4k 1% 0.5W');del orig[k];del new[k];del new[x]
            self.assertEqual(orig,new)
    def test_numeric_refs(self):
        self.assertEqual(len(self.parts),179);self.assertTrue(all(re.fullmatch('[A-Z]+[0-9]+',x) for x in self.parts))
    def test_interlock_wiring(self):
        for tag,num,receiver,rail,gnd in [('A',101,102,'ADAPTER_5V','GND_A'),('B',102,101,'+5V_L','GND_L')]:
            p=lambda k:self.parts[k+str(num)]['pins'];n=lambda x:x+'_'+tag
            self.assertEqual(p('UPG'),dict(zip('12345678',(n('PG'),n('REF125'),n('LOW_SENSE'),gnd,n('REF125'),n('HIGH_SENSE'),n('PG'),rail))))
            self.assertEqual(self.parts['UX'+str(receiver)]['pins']['7'],n('PG'));self.assertEqual(p('UI')['3'],n('PG'));self.assertEqual(p('UI')['4'],n('PG_INV'));self.assertEqual(p('JE')['1'],n('QUAL_5V'));self.assertEqual(p('QG'),{'1':rail,'2':n('QUAL_BASE'),'3':n('QUAL_5V')})
    def test_domain_isolation(self):
        for p in self.blocks[-1]:
            ns=set(p['pins'].values())
            if p['ref'] not in ('UX101','UX102'):
                self.assertFalse('GND_A' in ns and 'GND_L' in ns);self.assertFalse('ADAPTER_5V' in ns and '+5V_L' in ns)
        for ch,b in enumerate(self.blocks[:8],1):
            for p in b:
                self.assertTrue(all(n.startswith(f'F{ch}_') or n in ('+5V_L','GND_L',f'SIG{ch}') for n in p['pins'].values()))
    def test_screen(self):
        r=screen();self.assertEqual(r['bias_cases'],28);self.assertLess(r['max_normal_each_W'],.09);self.assertLess(r['max_one_bias_short_W'],.35);self.assertEqual(r['window_cases'],2048);self.assertFalse(r['full_4_75_to_5_25_window']);self.assertFalse(r['physical_acceptance'])
    def test_decks(self):
        self.assertEqual(len(set(scenarios())),30)
        for f,t,d in scenarios():
            s=deck(f,t,d);self.assertIn('RBH1 hb bh_mid 2400\nRBH2 bh_mid 0 2400',s);self.assertIn('RBL1 rect bl_mid 2400\nRBL2 bl_mid low_base 2400',s);self.assertEqual('RSHORT_BH' in s,f=='high_bias_short');self.assertEqual('RSHORT_BL' in s,f=='low_bias_short');self.assertEqual('RFAULT_H' in s,f=='high_short');self.assertEqual('RFAULT_L' in s,f=='low_short')
    def test_serialized_connections(self):
        with tempfile.TemporaryDirectory() as td:
            r=generate(td);root=parse((Path(td)/'R2DTR10.kicad_sch').read_text())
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
        self.assertEqual(actual,{ref:p['pins'] for ref,p in self.parts.items()});self.assertEqual((r['refs'],r['pins'],r['nc'],r['nets']),(179,485,24,132));self.assertEqual(len(wires),461);self.assertEqual(len(nc),24)
if __name__=='__main__':unittest.main(verbosity=2)
