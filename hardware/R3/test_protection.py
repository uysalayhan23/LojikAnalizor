import unittest
from protection import *
class TestProtection(unittest.TestCase):
    def test_threshold_corners(self):
        r=screen();self.assertEqual(r['corner_count'],4096);self.assertGreater(r['fall_V'][0],.8);self.assertLess(r['rise_V'][1],3.3);self.assertGreater(r['min_hysteresis_V'],.25)
    def test_led_branch(self):
        r=screen();self.assertGreater(r['led_mA'][0],5);self.assertLess(r['led_branch_short_mA'],10);self.assertLess(r['led_resistor_W_when_led_and_Q_short'],.1)
    def test_conditional_base_drive(self):
        r=screen();self.assertGreater(r['base_drive_min_mA'],1);self.assertLess(r['comparator_sink_bound_mA'],4)
    def test_input_fault(self):
        r=screen();self.assertLess(r['single_input_resistor_short_bound_mA'],.7);self.assertLess(r['intact_resistor_max_W'],.02);self.assertLess(r['off_rail_bleed_bound_V'],.7)
    def test_domains(self):
        rows=topology();self.assertEqual(len({(x['ref'],x['pin']) for x in rows}),len(rows));self.assertEqual(len({x['ref'] for x in rows}),167)
        for ch in range(1,9):
            for x in rows:
                if x['ref'] in {f'{r}{ch}' for r,_,_ in FIELD} and x['net'] is not None:
                    self.assertTrue(x['net'].startswith(f'F{ch}_') or x['net'] in ('GND_L','+5V_L',f'SIG{ch}'))
    def test_uart_policy(self):
        for a,b,e in product((0,.05,.5,1.1,3.3,5,6),(0,.05,.5,4.49,4.5,5,6),(False,True)):
            result=uart_state(a,b,e)
            self.assertEqual(result=='ENABLED_CANDIDATE',e and 1.1<=a<=5.5 and 4.5<=b<=5.5)
    def test_invalid_uart_supply(self):
        self.assertEqual(uart_state(6,0,True),'INHIBIT_UNQUALIFIED');self.assertEqual(uart_state(-1,5,False),'INHIBIT_UNQUALIFIED')
    def test_switch(self):
        self.assertEqual([switch_state(a,b) for a,b in product((False,True),repeat=2)],['OFF','EXT','USB','FORBIDDEN_OVERLAP'])
    def test_not_qualification(self):self.assertFalse(screen()['physical_acceptance'])
if __name__=='__main__':unittest.main(verbosity=2)
