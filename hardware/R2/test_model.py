import unittest
from model import corners,evaluate,open_r1

class Screening(unittest.TestCase):
    def test_forward_corners(self):
        for v in (3.0,3.3,5,12,19.2,24,28.8):
            with self.subTest(v=v):
                data=corners(v)
                self.assertEqual(len(data),256)
                for r in data:
                    self.assertTrue(r['compliance'])
                    self.assertTrue(0<r['led_A']<.010)
                    self.assertLess(r['q1_W'],.325)
                    self.assertLess(r['rb_W'],.25)
    def test_reverse_excluded(self):
        for v in (0,-3.3,-28.8):
            with self.assertRaises(ValueError):evaluate(v)
    def test_open_pull_down(self):
        a,_=open_r1(None,5,4.95)
        b,vin=open_r1(330000,5,4.95)
        self.assertLess(b,a)
        self.assertAlmostEqual(vin,b/2)
    def test_low_voltage_ctr_gap(self):
        self.assertLess(min(x['led_A'] for x in corners(3.3)),.005)

if __name__=='__main__':unittest.main()
