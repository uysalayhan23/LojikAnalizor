import unittest
from physical_screen import sink_required,fault_short,series_tradeoff,supply_margin,screen
class ScreenTests(unittest.TestCase):
    def test_sink(self):self.assertAlmostEqual(sink_required(5.25,4653),.000789813023855577)
    def test_fault(self):
        i,p,_=fault_short(28.8,.15,1.,99);self.assertAlmostEqual(i,27.65/99);self.assertAlmostEqual(p,27.65**2/99)
    def test_series_tradeoff(self):
        r=series_tradeoff();self.assertFalse(r['compatible']);self.assertAlmostEqual(r['min_added_R_ohm_fault'],2666);self.assertEqual(r['optimistic_max_added_R_ohm_3V3'],660)
    def test_margin(self):self.assertAlmostEqual(supply_margin(4.75,4.5,.07197496696650911),.1780250330334909)
    def test_guards(self):
        with self.assertRaises(ValueError):fault_short(24,.2,1.,0)
        with self.assertRaises(ValueError):sink_required(5,0)
    def test_not_qualification(self):
        r=screen();self.assertEqual(len(r['fault']['cases']),16);self.assertFalse(r['fault']['fault_qualified']);self.assertFalse(r['supply']['physical_qualified']);self.assertFalse(r['pc817']['guaranteed_ctr_at_low_VCE_temperature_aging'])
if __name__=='__main__':unittest.main(verbosity=2)
