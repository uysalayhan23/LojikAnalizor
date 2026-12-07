import tempfile,unittest,sys
from pathlib import Path
from field_margin import evaluate
class Tests(unittest.TestCase):
    def test_actual_archive(self):
        r=evaluate(sys.argv[1]);self.assertEqual(r['raw_points'],2883);self.assertFalse(r['physical_acceptance'])
        self.assertEqual([x['grid_points'] for x in r['results']],[69,102,243,963]);self.assertAlmostEqual(r['results'][0]['min_LED_mA'],5.60421159);self.assertAlmostEqual(r['results'][-1]['max_eight_channels_source_W'],4.530799296)
    def test_wrong_archive_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'fake.zip';p.write_bytes(b'not evidence');self.assertRaises(ValueError,evaluate,p)
if __name__=='__main__':unittest.main(argv=[sys.argv[0]],verbosity=2)
