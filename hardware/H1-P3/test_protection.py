import copy,json,unittest,os,tempfile
from pathlib import Path
import protection as p
BASE=Path(__file__).with_name('inherited_interface.json')
P2=Path(os.environ.get('LA08_P2_CALCULATIONS',Path(__file__).with_name('P2_CALCULATIONS.json')))
class Review(unittest.TestCase):
    def setUp(self):self.b=json.loads(BASE.read_text());self.d=p.overlay(self.b)
    def test_overlay(self):
        old=copy.deepcopy(self.b);self.assertEqual([(len(x['edits']),len(x['add'])) for x in self.d.values()],[(2,14),(2,16),(8,16)])
        for k,d in self.d.items():
            a=p.apply(self.b,k,d);self.assertEqual(sum(map(len,a)),31+len(d['add']))
        self.assertEqual(old,self.b)
    def test_bad_baseline(self):
        self.b[0][0]['pins']['2']='WRONG'
        with self.assertRaises(ValueError):p.overlay(self.b)
    def test_gate_pins_truth(self):
        for t in ('A','B'):
            k=101 if t=='A' else 102;r='ADAPTER_5V' if t=='A' else '+5V_L';a={x['ref']:x for x in self.d['tx_inhibit']['add']};g=a['U94'+str(k)]['pins'];self.assertEqual((g['1'],g['3'],g['6'],g['4']),(r,'TX_LOCAL_'+t,'UV_OK2_'+t,'TX_INHIBIT_'+t))
        self.assertEqual([p.tx_logic(c,a) for c,a in [(0,0),(0,1),(1,0),(1,1)]],[1,1,0,1]);self.assertGreater(p.inhibit()['max_rearm_V'],4.75)
    def test_supply(self):
        d=self.d['reverse_supply'];a=p.apply(self.b,'reverse_supply',d);self.assertEqual(a[-1][6],self.b[-1][6]);ic=[x for x in d['add'] if x['value']=='LM73100RPWR'];self.assertEqual([x['pins']['6'] for x in ic],['USB_5V','EXT_5V']);self.assertTrue(all(x['pins']['10'] is None for x in ic));z=p.rcb(json.loads(P2.read_text()));self.assertEqual(z['below_4_75'],6);self.assertAlmostEqual(z['min_V'],4.72103)
    def test_field(self):
        a=p.apply(self.b,'field_12_24_only',self.d['field_12_24_only']);
        for i,block in enumerate(a[:8],1):
            by={x['ref']:x for x in block};self.assertEqual(by['DR'+str(i)]['pins']['2'],by['DRX'+str(i)]['pins']['1']);self.assertEqual(by['RREV'+str(i)]['pins']['2'],f'F{i}_RET')
        f=p.field();self.assertAlmostEqual(f['reverse_RECT_abs_V_at_15uA'],.152625);self.assertEqual(sum(x['negative'] for x in f['headroom'] if x['V']>=10.8),0);self.assertGreater(sum(x['negative'] for x in f['headroom'] if x['V']==4.5),0)
    def test_ctr_soa(self):
        d=p.ctr_soa();self.assertEqual((len(d['ctr']),len(d['soa'])),(80,24));self.assertEqual(sum(not x['thermal_screen'] for x in d['soa']),2);self.assertTrue(all(x['DC_SOA']=='UNKNOWN' for x in d['soa']));self.assertFalse(d['physical'])
    def test_generate(self):
        with tempfile.TemporaryDirectory() as d:
            dst=Path(d)/'out';p.generate(BASE,P2,dst);self.assertEqual({x.name for x in dst.iterdir()},{'DELTA.json','CALCULATIONS.json','NEW_PIN_MAP.csv','CANDIDATES.json'})
if __name__=='__main__':unittest.main()
