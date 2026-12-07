import unittest,tempfile
from pathlib import Path
from spice_matrix import scenarios,deck,parse,summary,VECTORS,MODELS
from pullup_screen import evaluate

class R9Tests(unittest.TestCase):
    def test_matrix_unique(self):self.assertEqual(len(set(scenarios())),54)
    def test_faults(self):
        for m,f,t,d in scenarios():
            s=deck(m,f,t,d);self.assertEqual('RFAULT_H' in s,f=='high_short');self.assertEqual('RFAULT_L' in s,f=='low_short');self.assertIn(f'.temp {t}',s)
    def test_topology(self):
        for m in MODELS:
            s=deck(m,'normal',25,'forward');self.assertIn('QHP leda hb he QP',s);self.assertIn('QHF hb he rect QP',s);self.assertIn('QLP ledk low_base low_em QN',s);self.assertIn('QLF low_base low_em 0 QN',s);self.assertIn('Vled leda ledp 0',s);self.assertIn('Dopto ledp ledk DLED',s)
    def test_directions(self):
        self.assertIn('dc Vindex 0 960 1',deck('vf_nominal','normal',25,'forward'));self.assertIn('dc Vindex 0 -960 -1',deck('vf_nominal','normal',25,'reverse'))
    def test_parser_rejects(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'sweep.tsv';p.write_text('v-sweep '+' '.join(VECTORS)+'\n0 0 0 0 0 0 0 0 0 0 0\n')
            with self.assertRaises(ValueError):parse(p,'forward')
            p.write_text('v-sweep '+' '.join(VECTORS)+'\n0 0 0 nan 0 0 0 0 0 0 0\n')
            with self.assertRaises(ValueError):parse(p,'forward')
    def test_parser_full_synthetic_not_spice(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'sweep.tsv';p.write_text('v-sweep '+' '.join(VECTORS)+'\n'+'\n'.join(f'{i} {i*.03:.6f} 0 0 0 0 0 0 0 0 0' for i in range(961)))
            r=parse(p,'forward');self.assertEqual(summary(r,'vf_nominal')['points'],961)
    def test_pullup_tradeoff(self):
        r=evaluate();self.assertEqual(r['cases'],540);self.assertFalse(r['physical_acceptance']);a=[x for x in r['rows'] if x['led_mA']==2 and x['assumed_effective_ctr']==.2 and x['cap_pF']==1000 and x['leak_uA']==50];self.assertGreater(a[0]['sink_required_mA'],a[2]['sink_required_mA']);self.assertLess(a[0]['rc_rise_us'],a[2]['rc_rise_us']);self.assertFalse(a[0]['low_current_screen']);self.assertTrue(a[2]['low_current_screen'])
    def test_output_vector_names(self):
        s=deck('vf_nominal','low_short',25,'reverse');self.assertIn('Edrive drive 0 idx 0 .03',s);self.assertIn('Vin field_in drive 0',s);self.assertIn('RFAULT_L ledk low_em .01',s);self.assertIn('wrdata sweep.tsv '+' '.join(VECTORS),s);self.assertNotIn('v(le)',s)
    def test_reverse_synthetic_and_missing_endpoint(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'sweep.tsv';head='v-sweep '+' '.join(VECTORS)+'\n';data=[f'{-i} {-i*.03:.6f} 0 0 0 0 0 0 0 0 0' for i in range(961)]
            p.write_text(head+'\n'.join(data));self.assertEqual(len(parse(p,'reverse')),961)
            p.write_text(head+'\n'.join(data[:-1]));self.assertRaises(ValueError,parse,p,'reverse')
if __name__=='__main__':unittest.main(verbosity=2)
