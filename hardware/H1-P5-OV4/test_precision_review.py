import copy,json,os,tempfile,unittest
from itertools import product
from pathlib import Path
import precision_review as p
BASE=Path(os.environ.get('LA08_OV4_BASE',Path(__file__).resolve().parent/'base'))
class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.v,cls.a,cls.m=p.load(BASE)
    def test_power_delta(self):
        before=self.v.design(self.a,self.m);d=p.power(self.v,self.a,self.m);self.assertEqual(before,self.v.design(self.a,self.m));self.assertEqual(len(d['parts']),43);b={x['ref']:x for x in d['parts']};self.assertEqual(b['PS905']['pins']['2'],'VIN_RET');self.assertEqual(b['UE906']['pins'],{str(k):v for k,v in {1:'OV3_EN',2:'OV3_SENSE',3:None,4:None,5:'BUCK5_UNPROTECTED',6:'USB_5V_RAW',7:'OV3_DVDT',8:'GND_L',9:'OV3_ILM',10:None}.items()});self.assertEqual(b['RE906']['pins']['1'],'EN_SUPPLY4');self.assertEqual(b['UC940']['pins']['4'],b['UH940']['pins']['3']);self.assertEqual(b['UL940']['pins']['6'],b['US941']['pins']['4']);self.assertFalse(d['physical'])
    def test_threshold(self):
        r=p.threshold();self.assertEqual(len(r),64);self.assertTrue(all(x['conditional'] for x in r));self.assertGreater(min(x['normal_margin_V'] for x in r),.017);self.assertGreater(min(x['static_OV_margin_V'] for x in r),.012)
    def test_latch(self):
        for q,prev,clk,pg,ov in product((0,1),repeat=5):
            want=0 if not pg or ov else 1 if clk and not prev else q
            self.assertEqual(p.latch_step(q,prev,clk,pg,ov),want)
        q=0
        for prev,clk,pg,ov,want in [(0,0,0,0,0),(0,1,0,0,0),(1,1,1,0,0),(1,0,1,0,0),(0,1,1,0,1),(1,1,1,1,0),(1,1,1,0,0),(1,0,1,0,0),(0,1,1,0,1),(1,0,0,0,0)]:
            q=p.latch_step(q,prev,clk,pg,ov);self.assertEqual(q,want)
    def test_rail(self):
        r=p.rail();self.assertEqual(len(r),36);self.assertTrue(all(x['conditional'] for x in r));self.assertAlmostEqual(min(x['rail_min_V'] for x in r),4.76703);self.assertLess(max(x['source_W'] for x in r),1.52)
    def test_field_boundary(self):
        f=p.field(self.m);self.assertEqual(sum(map(len,f)),216);self.assertEqual(p.verify_domains(self.v,BASE,f),list(range(1,9)));self.assertEqual(len({x['ref'] for b in f for x in b}),216)
        b=copy.deepcopy(f);b[0][1]['pins']['2']='GND_L'
        with self.assertRaises(ValueError):p.verify_domains(self.v,BASE,b)
        for ch,block in enumerate(f,1):
            by={x['ref']:x for x in block};self.assertEqual(by['JF94'+str(ch)]['pins'],{'1':f'F{ch}_ISO12','2':f'F{ch}_RET'});self.assertEqual([x['ref'] for x in block if 'GND_L' in x['pins'].values()],[f'UO{ch}',f'CUO{ch}'])
    def test_field_screen(self):
        f=p.field_screen();self.assertEqual(f['threshold_count'],128);self.assertGreater(f['trip_min_V'],.8);self.assertLess(f['trip_max_V'],2.97);self.assertTrue(all(x['conditional'] for x in f['led']));self.assertEqual([x['below_trip'] for x in f['off']],[True,True,True,False]);self.assertLess(f['max_input_divider_V'],10.8);self.assertFalse(f['physical'])
    def test_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            o=Path(d)/'new';x=p.generate(BASE,o);self.assertEqual(x['full_R19A'],'NOT_RUN');self.assertEqual(len(list(o.iterdir())),2)
if __name__=='__main__':unittest.main()
