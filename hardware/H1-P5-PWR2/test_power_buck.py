import copy,json,tempfile,unittest
from pathlib import Path
import power_buck as p
ROOT=Path(__file__).resolve().parent
BASE=ROOT/'base/candidate.py' if (ROOT/'base/candidate.py').exists() else ROOT.parent/'H1-P5/candidate.py'
P3=ROOT/'base' if (ROOT/'base/protection.py').exists() else ROOT.parent/'H1-P3'
class Test(unittest.TestCase):
    def test_original_and_boundary(self):
        m=p.load(BASE);old=m.supply(); d=p.design(m);self.assertEqual(old,m.supply())
        self.assertEqual(len(d['parts']),10); self.assertTrue(p.check_p3(p.p3_delta(P3)))
        by={x['ref']:x for x in d['parts']};self.assertNotIn('UL905',by); self.assertEqual(by['UB905']['pins'],{'1':'GND_L','2':'GND_L','3':'ISO9','4':'ISO9','5':'BUCK_PGOOD','6':'USB_5V_RAW','7':'USB_5V_RAW','8':None,'9':None,'10':None,'EP':'GND_L'})
    def test_invalid_boundary(self):
        d=p.p3_delta(P3);d['reverse_supply']['edits'][0]['new_net']='WRONG'
        with self.assertRaises(ValueError):p.check_p3(d)
    def test_rail_and_thermal(self):
        s=p.screen(p.load(BASE));r=s['rows'];self.assertEqual(len(r),72);self.assertTrue(all(x['conditional_rail'] for x in r));self.assertTrue(all(x['conditional_converter'] for x in r if x['ambient_C']==70));self.assertTrue(any(not x['conditional_converter'] for x in r if x['ambient_C']==85));self.assertLess(max(x['buck_loss_W'] for x in r),.35);self.assertGreater(max(x['old_LDO_loss_W'] for x in r),1.0);self.assertFalse(s['physical'])
    def test_preload_and_faults(self):
        s=p.screen(p.load(BASE));self.assertGreater(s['minimum_preload_A'],.0333);self.assertLess(s['max_preload_W'],.5);self.assertIn('BLOCKED',s['faults']['buck_high_side_short']);self.assertIn('OPEN',s['faults']['no_load'])
    def test_outputs(self):
        with tempfile.TemporaryDirectory() as t:
            o=Path(t)/'new';p.generate(BASE,P3,o);self.assertEqual(len(list(o.iterdir())),3)
if __name__=='__main__':unittest.main()
