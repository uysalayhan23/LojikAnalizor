import copy,json,os,tempfile,unittest
from pathlib import Path
import disconnect_review as p
ROOT=Path(os.environ.get('LA08_OV5_BASE',Path(__file__).resolve().parent/'base'))
class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.ov,cls.v,cls.a,cls.m,cls.rx=p.load(ROOT)
    def test_series_switch_boundary(self):
        old=self.ov.power(self.v,self.a,self.m);d=p.power(self.ov,self.v,self.a,self.m)
        self.assertEqual(old,self.ov.power(self.v,self.a,self.m));self.assertEqual(len(d['parts']),46)
        b={x['ref']:x for x in d['parts']};self.assertEqual(b['UE906']['pins']['6'],'OV5_BETWEEN')
        self.assertEqual(b['US950']['pins'],{'1':'OV5_BETWEEN','2':'GND_L','3':'ARM_Q','4':'CT_OV5','5':None,'6':'USB_5V_RAW'})
        self.assertEqual(b['UL940']['pins']['5'],'ARM_Q');self.assertFalse(d['physical'])
    def test_switch_fault_truth(self):
        rows=p.fault_screen();self.assertEqual(len(rows),16)
        for x in rows:
            if not x['arm']:self.assertEqual(x['conducting'],x['efuse_short'] and x['switch_short'])
            if x['arm'] and not x['coarse_ok'] and not x['efuse_short']:self.assertFalse(x['conducting'])
    def test_rail_negative(self):
        rows=p.rail(self.ov);self.assertEqual(len(rows),36);self.assertEqual(sum(x['conditional'] for x in rows),32)
        self.assertAlmostEqual(min(x['rail_after_second_V'] for x in rows),4.74603);self.assertAlmostEqual(max(x['switch_loss_W'] for x in rows),.0042)
    def test_dynamic_negative(self):
        r=p.transient(self.ov);self.assertEqual(len(r['step']),24);self.assertEqual(len(r['ramp']),16)
        self.assertEqual(sum(x['conditional'] for x in r['step']),1);self.assertEqual(sum(x['conditional'] for x in r['ramp']),4);self.assertFalse(r['physical'])
        for x in r['step']:self.assertEqual(x['conditional'],x['delay_us']<=x['deadline_us'])
    def test_field_delta_domain(self):
        old=self.ov.field(self.m);f=p.field(self.ov,self.m);self.assertEqual(sum(map(len,f)),208);self.assertEqual(sum(map(len,old)),216)
        self.assertEqual(self.ov.verify_domains(self.v,ROOT,f),list(range(1,9)))
        for n,b in enumerate(f,1):
            by={x['ref']:x for x in b};self.assertNotIn(f'RF948{n}',by);self.assertEqual(by[f'RF947{n}']['pins']['2'],f'F{n}_LED_A');self.assertEqual(by[f'RL94{n}']['value'],'2k 1% 1W candidate')
        broken=copy.deepcopy(f);broken[0][1]['pins']['2']='GND_L'
        with self.assertRaises(ValueError):self.ov.verify_domains(self.v,ROOT,broken)
    def test_off_and_current(self):
        s=p.field_screen(self.ov);self.assertTrue(all(x['conditional'] for x in s['led']));self.assertTrue(all(x['conditional'] for x in s['off']));self.assertGreater(s['single_burden_short_W'],.4)
        self.assertLess(min(x['IF_min_mA'] for x in s['led'])-2,.003);self.assertFalse(s['physical'])
    def test_harness(self):
        h=p.harness(ROOT,p.power(self.ov,self.v,self.a,self.m),self.m,self.rx)
        self.assertEqual([(x['port'],x['destination_raw'],x['rcb']) for x in h['power_routes']],[('J11','USB_5V_RAW','U951'),('J10','EXT_5V_RAW','U952')]);self.assertEqual(h['adapter'][4]['net'],'RX_VIO_A')
        self.assertTrue(all(x['net']!='GND_L' for x in h['adapter']));self.assertFalse(h['physical'])
    def test_generate(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'new';d=p.generate(ROOT,out);self.assertEqual(d['full_R19A'],'NOT_RUN');self.assertEqual(len(list(out.iterdir())),2)
if __name__=='__main__':unittest.main()
