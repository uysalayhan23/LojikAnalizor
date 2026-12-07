import unittest
from risk_screen import open_corners,short_fault,collector_requirement

class RiskScreen(unittest.TestCase):
    def test_pull_improves_open_margin(self):
        for j in (-2e-6,0,2e-6,10e-6):
            a,_,n=open_corners(None,j);b,_,_=open_corners(330000,j)
            self.assertEqual(n,512);self.assertGreater(b,a)
    def test_injection_reduces_margin(self):
        self.assertLess(open_corners(330000,10e-6)[0],open_corners(330000,0)[0])
        self.assertLess(open_corners(330000,10e-6)[0],0)
    def test_short_risk(self):
        i,p=short_fault(28.8)
        self.assertGreater(i,.05);self.assertGreater(p,.25)
    def test_collector_requirement(self):
        self.assertAlmostEqual(collector_requirement(),.00082205,places=8)

if __name__=='__main__':unittest.main()
