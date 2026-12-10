import copy, os, tempfile, unittest
from pathlib import Path
import rx_sink as r
BASE=Path(os.environ.get('LA08_P5_SOURCE',Path(__file__).resolve().parent/'base/candidate.py'))
class Tests(unittest.TestCase):
    def setUp(self):self.m=r.load_base(BASE)
    def test_real_candidate_preserved(self):
        before=self.m.rx_delta(self.m.rx_extract());saved=copy.deepcopy(before);new=r.design(self.m)
        self.assertEqual(before,saved);self.assertEqual(new['add'][:20],before['add']);self.assertEqual(len(new['add']),27)
        self.assertEqual([x['new_net'] for x in new['edits']],['RX_SINK5_A','RX_SINK5_B'])
    def test_target_owned_pullup(self):
        by={p['ref']:p for p in r.design(self.m)['add']}
        self.assertEqual(by['U97101']['pins'],{'1':None,'2':'RX_INHIBIT5_A','3':'GND_A','4':'RX_SINK5_A','5':'RX_VIO_A'})
        self.assertEqual(by['RP97101']['pins'],{'1':'RX_VIO_A','2':'ADAPTER_RX'})
        self.assertEqual(by['U97102']['pins']['5'],'+5V_L');self.assertEqual(by['RP97102']['pins']['2'],'MCU_RX')
        self.assertEqual(by['J906']['pins'],{'1':'RX_VIO_A','2':'GND_A'})
    def test_truth_and_unqualified_faults(self):
        d=r.design(self.m);self.assertEqual([x['open_drain'] for x in d['truth']],['Z','Z','LOW','Z'])
        self.assertEqual(d['faults']['destination_partial_rail'],'UNKNOWN');self.assertEqual(d['faults']['A VIO missing'],'BLOCKED');self.assertFalse(d['physical'])
    def test_electrical_screen(self):
        a=r.screen();self.assertEqual(len(a['rows']),128);self.assertTrue(all(x['conditional'] for x in a['rows']))
        self.assertLess(max(x['low_V'] for x in a['rows'] if x['domain']=='A'),.8)
        self.assertLess(max(x['rise_us'] for x in a['rows']),a['bit_us']/2);self.assertFalse(a['physical'])
    def test_tampered_source(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'bad.py';p.write_bytes(BASE.read_bytes()+b'\n')
            with self.assertRaises(ValueError):r.load_base(p)
    def test_generate(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'new';r.generate(BASE,p);self.assertEqual({x.name for x in p.iterdir()},{'RX_DELTA.json','RX_CALCULATIONS.json','RX_PIN_MAP.csv'})
if __name__=='__main__':unittest.main()
