import unittest,tempfile,copy,os
from pathlib import Path
import ov_review as p
BASE=Path(os.environ.get('LA08_OV_BASE',Path(__file__).parent/'base'))
class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.p,cls.m=p.load(BASE)
    def test_boundary(self):
        before=self.p.design(self.m);d=p.design(self.p,self.m);self.assertEqual(before,self.p.design(self.m))
        a={x['ref']:x for x in d['series_ov']};self.assertEqual(a['UB905']['pins']['7'],'BUCK5_UNPROTECTED');self.assertEqual(a['UE906']['pins']['6'],'USB_5V_RAW');self.assertEqual(a['UE906']['pins']['5'],'BUCK5_UNPROTECTED');self.assertEqual(len(a),17)
    def test_hot(self):
        a={x['ref']:x for x in p.design(self.p,self.m)['hot_source_alternative']};self.assertNotIn('RP905',a);self.assertEqual(a['PS905']['pins']['2'],'VIN_RET');self.assertEqual(a['PS905']['pins']['7'],'ISO12');self.assertEqual(a['UB905']['pins']['3'],'ISO12');self.assertFalse(any('ISO9' in x['pins'].values() for x in a.values()))
    def test_ov(self):
        s=p.screen();self.assertEqual(len(s['ov']),32);self.assertGreater(min(x['trip_V'] for x in s['ov']),5.145);self.assertLess(max(x['trip_V'] for x in s['ov']),5.5);self.assertLess(max(x['release_V'] for x in s['ov']),5.0);self.assertIn('NOT_LATCHED',s['faults']['OV auto recovery'])
    def test_negative_power(self):
        s=p.screen();self.assertEqual(len(s['power']),36);self.assertTrue(any(not x['series_in_target'] for x in s['power']));self.assertTrue(all(x['under_conditional_40pct_budget'] for x in s['power']));self.assertGreater(max(x['upstream_at_cut_V'] for x in s['dynamic']),5.5)
    def test_field(self):
        f=p.field(self.m,[12,24]*4);self.assertEqual(len(f),8);self.assertEqual(sum(map(len,f)),96)
        for ch,b in enumerate(f,1):
            a={x['ref']:x for x in b};self.assertEqual(a[f'UC61{ch}']['pins']['V-'],a[f'UC62{ch}']['pins']['V+']);self.assertEqual(a[f'UO{ch}']['pins']['5'],f'SIG{ch}');self.assertFalse(any(x['ref'].startswith('RF') for x in b))
        with self.assertRaises(ValueError):p.field(self.m,[3.3]*8)
        s=p.field_screen();self.assertTrue(any(x['Tj_at_85C_440K_W']>125 for x in s['rows']));self.assertTrue(all(not x['conditional_current'] for x in s['rows'] if x['vin_V']==2.97))
    def test_original_field_boundary(self):
        f=p.field(self.m,[12,24]*4);self.assertEqual(p.verify_field_boundary(BASE,f),list(range(1,9)))
        f[0][0]['pins']['1']='F2_IN'
        with self.assertRaises(ValueError):p.verify_field_boundary(BASE,f)
    def test_direct_and_wrong_range(self):
        d=p.design(self.p,self.m);a={x['ref']:x for x in d['direct_source_alternative']};self.assertEqual(a['PS915']['pins']['14'],'BUCK5_UNPROTECTED');self.assertNotIn('UB905',a);self.assertEqual(len(a),13)
        e=p.extra_screen();self.assertEqual(len(e['direct']),27);self.assertTrue(all(x['capacity_conditional'] for x in e['direct']));self.assertTrue(any(not x['voltage_conditional'] for x in e['direct']));self.assertGreaterEqual(min(x['regulation_load_min_A'] for x in e['direct']),.06)
        self.assertEqual(len(e['wrong_range']),64);self.assertGreater(max(x['zero_VF_mA'] for x in e['wrong_range']),62);self.assertEqual(len(e['single_source_electrothermal']),60);self.assertTrue(any(x['junction_model_C']>125 for x in e['single_source_electrothermal']))
    def test_output(self):
        with tempfile.TemporaryDirectory() as td:
            o=Path(td)/'out';p.generate(BASE,o);self.assertEqual(len(list(o.iterdir())),2)
if __name__=='__main__':unittest.main()
