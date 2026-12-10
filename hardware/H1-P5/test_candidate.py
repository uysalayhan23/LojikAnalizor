import unittest,tempfile,copy
from pathlib import Path
import candidate as c
class Test(unittest.TestCase):
    def test_field(self):
        b=c.field([3.3,5,12,24]*2);self.assertEqual(sum(map(len,b)),112)
        for i,parts in enumerate(b,1):
            d={p['ref']:p for p in parts};self.assertEqual(d[f'DL{i}']['pins'],d[f'DLX{i}']['pins']);self.assertEqual(d[f'UO{i}']['pins']['5'],f'SIG{i}')
        with self.assertRaises(ValueError):c.field([3.3]*7)
    def test_bounds(self):
        x=c.field_screen();self.assertEqual(len(x['rows']),32);self.assertTrue(all(r['conditional_2_6'] for r in x['rows']));self.assertTrue(any(not r['zero_VF_6mA'] for r in x['rows'] if r['range_V']==3.3));self.assertGreater(x['wrong_range_24_on_3_3_zero_VF_mA'],10)
    def test_rx(self):
        b=c.rx_extract();old=copy.deepcopy(b);d=c.rx_delta(b);self.assertEqual(b,old);self.assertEqual(len(d['add']),20);self.assertEqual([x['Y'] for x in d['truth']],[1,1,0,1]);self.assertEqual(d['edits'][1]['new_net'],'RX_INHIBIT5_B')
        b[0]['pins']['6']='wrong'
        with self.assertRaises(ValueError):c.rx_delta(b)
    def test_power(self):
        d=c.supply();self.assertEqual(len(d['rows']),18);self.assertTrue(all(r['rail_min_V']>=4.75 and r['rail_max_V']<=5.25 for r in d['rows']));self.assertTrue(all(r['converter_load_A']<.333 for r in d['rows']));self.assertEqual(d['parts'][4]['pins']['6'],'GND_L');self.assertEqual(d['parts'][4]['pins']['10'],'GND_L')
    def test_no_fake_full(self):
        with self.assertRaises(ValueError):c.verify_full(c.field([24]*8))
    def test_generate(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'new';d=c.generate(p);self.assertEqual(d['full_R19A'],'NOT_RUN');self.assertFalse(d['physical']);self.assertEqual(len(list(p.iterdir())),2)
if __name__=='__main__':unittest.main()
