import copy,json,unittest,tempfile
from pathlib import Path
import interface_candidate as p

class Tests(unittest.TestCase):
    def setUp(self):self.base=json.loads(Path(__file__).with_name('inherited_interface.json').read_text())
    def test_delta(self):
        old=copy.deepcopy(self.base);b,e=p.design(self.base);self.assertEqual(old,self.base)
        a={x['ref']:x for block in b for x in block};o={x['ref']:x for block in old for x in block}
        self.assertEqual({k for k in o if o[k]!=a[k]},{'J9','UB101'});self.assertEqual(set(a)-set(o),{'U901','C901'})
        self.assertEqual(a['J9']['pins'],o['J9']['pins']);self.assertEqual(a['UB101']['pins']['2'],'TX_TTL_A');self.assertEqual(a['U901']['pins']['4'],'TX_TTL_A')
        self.assertEqual(a['U901']['pins']['5'],'ADAPTER_5V');self.assertEqual(a['U901']['pins']['3'],'GND_A')
        self.assertEqual(e[0]['pins']['6'],'USB_5V');self.assertEqual(e[0]['pins']['7'],'GND_L');self.assertIsNone(e[0]['pins']['8'])
        self.assertFalse({'GND_A','ADAPTER_5V'} & {n for x in e for n in x['pins'].values()})
    def test_bad_base(self):
        for ref,pin in [('U9','16'),('J9','2'),('UB101','2'),('SW9','2')]:
            b=copy.deepcopy(self.base);next(x for x in b[0] if x['ref']==ref)['pins'][pin]='WRONG'
            with self.assertRaises(ValueError):p.design(b)
    def test_pin_map(self):
        self.assertEqual(len(p.U9_NAMES),24);self.assertEqual(p.U9_NAMES[12],'RAW');self.assertIsNone(p.U9_NETS['13']);self.assertEqual(p.U9_NETS['16'],'+5V_L')
        self.assertEqual([p.U9_NETS[str(i)] for i in range(5,13)],['SIG'+str(i) for i in range(1,9)])
    def test_uart(self):
        v=p.uart();self.assertEqual(v['corners'][-1]['original_high_margin_V'],-.475);self.assertEqual(v['corners'][-1]['buffer_conditional_high_margin_V'],.725);self.assertLess(v['ftdi_min_supply_V'],v['rail_min_target_V']);self.assertFalse(v['physical_acceptance'])
    def test_rail(self):
        r=p.rail();self.assertEqual(len(r['rows']),36);self.assertAlmostEqual(min(x['lower_V'] for x in r['rows']),4.76);self.assertAlmostEqual(min(x['rcb_110mohm_lower_V'] for x in r['rows']),4.738);self.assertFalse(r['physical_acceptance'])
    def test_faults(self):
        f=p.faults();self.assertEqual(sum(x['bridge'] for x in f),8);self.assertTrue(all(x['status']=='BLOCKED' for x in f if x['bridge']));self.assertIn(['USB_5V','EXT_5V'],f[-1]['paths']);self.assertFalse(f[0]['paths'])
    def test_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            q=Path(d)/'new';p.generate(Path(__file__).with_name('inherited_interface.json'),q);self.assertEqual(len(list(q.iterdir())),4);self.assertFalse(json.loads((q/'CANDIDATE.json').read_text())['physical_acceptance'])
if __name__=='__main__':unittest.main()
