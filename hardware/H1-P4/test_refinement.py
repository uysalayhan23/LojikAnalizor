import copy,json,os,tempfile,unittest
from pathlib import Path
import refinement as p
P3=Path(os.environ.get('LA08_H1_P3',p.HERE.parent/'H1-P3'))
class Tests(unittest.TestCase):
    def test_field_extract(self):
        self.assertEqual(sum(map(len,p.inherited_fields())),120)
        self.assertEqual(p.blob(P3/'inherited_interface.json'),p.EXTRACT)
    def test_variants(self):
        for n,r in ((12,820),(24,1800)):
            v=p.field_variant(n);self.assertEqual(sum(map(len,v)),88)
            for ch,b in enumerate(v,1):
                d={x['ref']:x for x in b};f=f'F{ch}_';o=d['UO'+str(ch)]['pins']
                self.assertEqual(o,{'1':f+'LED_A','3':f+'RET','4':'GND_L','5':'SIG'+str(ch),'6':'+5V_L'})
                self.assertEqual(d['DR'+str(ch)]['pins']['1'],d['DRX'+str(ch)]['pins']['2'])
                for i in range(1,5):self.assertEqual(d['RL'+str(i)+str(ch)]['value'],f'{r}R 1% 0.5W candidate')
                self.assertFalse(any(x['ref'].startswith('Q') for x in b))
        with self.assertRaises(ValueError):p.field_variant(5)
    def test_field_bounds(self):
        a=p.field_screen();self.assertEqual(len(a['rows']),56)
        self.assertTrue(all(x['conditional_2_6_mA'] for x in a['rows']))
        self.assertAlmostEqual(max(x['resistor_each_W'] for x in a['rows']), (28.8/(3*1800*.984))**2*1800*1.016)
        self.assertFalse(a['physical']);self.assertIn('BLOCKED',a['faults']['RREV_short'])
    def test_supervisor(self):
        a=p.supervisor_screen();self.assertEqual(len(a['rows']),32)
        self.assertGreaterEqual(a['fall_V'][0],4.5);self.assertLess(a['rise_V'][1],4.75)
        self.assertFalse(a['physical'])
    def test_supply(self):
        a=p.supply_contract();self.assertEqual(len(a['rows']),18);self.assertGreaterEqual(a['min_V'],4.75);self.assertLessEqual(a['max_V'],5.25);self.assertIn('OPEN',a['actual_PS901'])
    def test_generate(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'new';p.generate(P3,out);tx=json.loads((out/'TX_DELTA.json').read_text());by={x['ref']:x for x in tx['add']}
            self.assertEqual(len(tx['add']),18);self.assertEqual(by['U93101']['pins'],{'1':'UV_SENSE4_A','2':'GND_A','3':'ADAPTER_5V','4':'ADAPTER_5V','5':'CT2_A','6':'UV_OK2_A'})
            self.assertNotIn('R95101',by);self.assertEqual(by['C971101']['pins'],{'1':'CT2_A','2':'GND_A'});self.assertEqual(len(tx['edits']),2)
            self.assertEqual(len(list(out.iterdir())),5)
if __name__=='__main__':unittest.main()
