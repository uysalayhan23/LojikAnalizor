import copy,unittest
from pathlib import Path
import integrate_r19a as i
ROOT=Path(__file__).resolve().parent
class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.a=i.compose(ROOT);cls.parts=cls.a['parts'];cls.by=i.index(cls.parts)
    def test_full_counts(self):
        c=self.a['checks'];self.assertEqual((c['refs'],c['pins'],c['nets'],c['nc'],len(c['domains'])),(553,1579,305,149,13));self.assertEqual(c['one_endpoint_nets'],[])
        self.assertEqual([len(self.a['delta'][k]) for k in ('retained','changed','removed_from_review_only','added','explicit_core_pin_edits')],[98,22,104,433,6])
    def test_service(self):
        self.assertEqual(self.by['J9']['pins']['3'],'EXT_ADAPTER_TX');self.assertEqual(self.by['J9']['pins']['4'],'EXT_ADAPTER_RX');self.assertEqual(self.by['JTX101']['pins']['2'],'ADAPTER_TX');self.assertEqual(self.by['JRX101']['pins']['2'],'ADAPTER_RX')
        q=copy.deepcopy(self.parts);i.index(q)['RP97101']['pins']['2']='EXT_ADAPTER_RX'
        with self.assertRaises(ValueError):i.validate(q)
    def test_power_and_rx(self):
        b=self.by
        for n,t in [(101,'A'),(102,'B')]:
            self.assertEqual(b['UI'+str(n)]['pins']['1'],'TX_INHIBIT_'+t);self.assertEqual(b['RISO'+str(n)]['pins']['1'],'RX_SINK5_'+t)
            self.assertEqual(b['U93'+str(n)]['value'],'TPS389001DSER')
        self.assertEqual(b['J11']['pins']['1'],'USB_5V_RAW');self.assertEqual(b['J10']['pins']['1'],'EXT_5V_RAW');self.assertEqual(b['L_MODULE/US950']['pins']['6'],'USB_5V_RAW');self.assertEqual(b['A_MODULE/A_MODULE_U951']['pins']['6'],'ADAPTER_5V')
        q=copy.deepcopy(self.parts);i.index(q)['J906']['pins']['1']='ADAPTER_5V'
        with self.assertRaises(ValueError):i.validate(q)
    def test_domain_fault(self):
        for r,k,n in [('FIELD_SUPPLY/PSF2','5','F1_RET'),('A_MODULE/A_MODULE_U951','8','GND_L'),('FIELD_SUPPLY/PSF1','5','GND_L')]:
            q=copy.deepcopy(self.parts);i.index(q)[r]['pins'][k]=n
            with self.assertRaises(ValueError):i.validate(q)
    def test_field_and_collision(self):
        for n in range(1,9):
            p=self.by['UO'+str(n)];self.assertEqual(p['pins']['5'],'SIG'+str(n));self.assertNotIn('foot',p);self.assertEqual(self.by['U9']['pins'][str(n+4)],'SIG'+str(n))
        for r in ('RB941','CR942','CC941','RT941','CR941'):self.assertIn(r,self.by);self.assertIn('L_MODULE/'+r,self.by)
        with self.assertRaises(ValueError):i.validate(self.parts+[self.parts[0]])
    def test_negative_preservation(self):
        a=self.a;self.assertFalse(a['physical']);self.assertEqual(a['production'],'BLOCKED');n=a['negative_evidence'];self.assertEqual(sum(x['conditional'] for x in n['energy']),23);self.assertEqual(sum(x['conditional'] for x in n['rail']),32);self.assertEqual(sum(x['conditional'] for x in n['step_ramp']['step']),1);self.assertEqual(sum(x['conditional'] for x in n['step_ramp']['ramp']),4)
if __name__=='__main__':unittest.main()
