import unittest,sys
from pathlib import Path
from power_optimize import optimize,parse,fields,field

class PowerWidthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src=Path(sys.argv[1]).read_text();cls.dst,cls.report=optimize(cls.src)
    def test_only_width_changes(self):
        a,b=parse(self.src),parse(self.dst)
        na={n[1]:n[2] for n in fields(a,'net')}
        sa,sb=fields(a,'segment'),fields(b,'segment');self.assertEqual(len(sa),884);self.assertEqual(len(sb),884)
        changed=0
        for x,y in zip(sa,sb):
            w,v=field(x,'width'),field(y,'width')
            if w!=v:
                self.assertIn(na[field(x,'net')[1]],{'USB_5V','EXT_5V','+5V_L','GND_L'});self.assertGreater(float(v[1]),float(w[1]));changed+=1
                v[1]=w[1]
        self.assertEqual(changed,130);self.assertEqual(a,b)
    def test_exact_width_distribution(self):
        self.assertEqual(self.report['width_counts'],{'0.5':44,'0.75':24,'1.0':62})
        self.assertGreaterEqual(self.report['min_screen_clearance_mm']['logic'],.3)
        self.assertGreaterEqual(self.report['min_screen_clearance_mm']['field'],2)
    def test_resistance_reduced(self):
        for n,v in self.report['net_results'].items():self.assertLess(v['new_ohm_85C'],v['old_ohm_85C'],n)
        for n,v in self.report['drop_100mA_85C_V'].items():self.assertLess(v['new'],v['old']*.4,n)
    def test_nonbaseline_width_rejected(self):
        with self.assertRaises(AssertionError):optimize(self.dst)
    def test_missing_segment_rejected(self):
        import re
        incomplete=re.sub(r'(?ms)^\t\(segment\s*\n.*?^\t\)', '', self.src,count=1)
        with self.assertRaises(AssertionError):optimize(incomplete)
if __name__=='__main__':unittest.main(argv=[sys.argv[0]],verbosity=2)
