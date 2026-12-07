import json,unittest,sys,csv,math
from pathlib import Path
from dc_independent import diode,bjt,MODELS,FAULTS
class TestDC(unittest.TestCase):
    def test_device_signs(self):
        self.assertAlmostEqual(diode(0,1e-6,1.1,.5),0,places=12)
        self.assertGreater(diode(.2,1e-6,1.1,.5),0)
        self.assertLess(diode(-.2,1e-6,1.1,.5),0)
        n=bjt(2,.7,0,1);p=bjt(-2,-.7,0,-1)
        self.assertAlmostEqual(sum(n),0,places=12);self.assertEqual(tuple(-x for x in n),p)
    def test_actual_grid_and_kcl(self):
        d=Path(sys.argv[1]);n=0
        for m in MODELS:
            for fault in FAULTS:
                rows=list(csv.DictReader((d/f'{m}_{fault}.csv').read_text().splitlines()));self.assertEqual(len(rows),961)
                for i,row in enumerate(rows):
                    self.assertAlmostEqual(float(row['v']),i*.03,places=10)
                    self.assertTrue(all(math.isfinite(float(x)) for x in row.values()))
                    self.assertLessEqual(float(row['max_kcl_A']),1e-8);self.assertLessEqual(abs(float(row['power_balance_W'])),1e-6)
                    n+=1
        self.assertEqual(n,8649)
    def test_report_is_not_qualification(self):
        d=Path(sys.argv[1]);r=json.loads((d.parent/'dc_independent.json').read_text());self.assertFalse(r['production_release']);self.assertEqual(r['validated_points'],8649)
        for x in r['results']:self.assertLess(x['max_led_mA'],10)
if __name__=='__main__':unittest.main(argv=[sys.argv[0]],verbosity=2)
