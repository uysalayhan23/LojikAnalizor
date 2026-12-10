import copy,tempfile,unittest
from pathlib import Path
import control_review as p
ROOT=Path(__file__).resolve().parent/'base'
class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.d,cls.p,cls.v,cls.a,cls.m,cls.rx=p.load(ROOT)
    def test_separate_controller(self):
        old=self.d.power(self.p,self.v,self.a,self.m);new=p.control(self.d,self.p,self.v,self.a,self.m);b={x['ref']:x for x in new['parts']}
        self.assertEqual(len(b),70);self.assertEqual(b['US950']['pins']['3'],'B_ARM_Q');self.assertEqual(b['QN940']['pins']['G'],'ARM_Q');self.assertEqual(b['B_UC940']['pins']['1'],'B_REF25');self.assertEqual(b['B_UH940']['pins']['3'],'B_OV4_WIRED_N');self.assertEqual(b['B_UL940']['pins']['6'],'B_OV4_CLEAR_N');self.assertEqual(b['B_SW940']['pins']['1'],'B_HK5');self.assertEqual(old,self.d.power(self.p,self.v,self.a,self.m))
    def test_faults(self):
        r=p.faults();self.assertEqual(len(r),16);self.assertEqual(sum(x['single_fault'] for x in r),4);self.assertFalse(any(x['conduction_on_OV'] for x in r if x['single_fault']));self.assertTrue(any(x['conduction_on_OV'] for x in r))
    def test_energy(self):
        r=p.energy();self.assertEqual(len(r),32);self.assertTrue(any(not x['conditional'] for x in r));self.assertTrue(all(x['conditional']==(x['delay_us']<=x['delay_budget_us']) for x in r));self.assertGreater(max(x['capacitor_energy_added_uJ'] for x in r),min(x['headroom_energy_uJ'] for x in r))
    def test_power_budget(self):
        r=p.budget(self.d,self.p);self.assertEqual(len(r),36);self.assertEqual(sum(x['conditional'] for x in r),32);self.assertLess(min(x['rail_margin_mV'] for x in r),0);self.assertLess(max(x['source_W_dual_control'] for x in r),3.84)
    def test_field_sources(self):
        f,s=p.field_supply(self.d,self.p,self.m);self.assertEqual(sum(map(len,f)),208);self.assertEqual(len(s),32);self.assertEqual(self.p.verify_domains(self.v,ROOT,f),list(range(1,9)))
        for i in range(1,9):
            x=next(x for x in s if x['ref']=='PSF'+str(i));self.assertEqual(x['pins'],{'1':'FIELD_BUS_'+str(i),'2':'FIELD_BUS_RET','3':'FIELD_BUS_RET','4':None,'5':f'F{i}_RET','6':None,'7':f'F{i}_ISO12'})
        self.assertTrue(all(x['conditional_module_capacity'] for x in p.field_budget()));self.assertTrue(all(n not in ('GND_L','GND_A') for x in s for n in x['pins'].values()))
    def test_adapter_module(self):
        a=p.adapter_module(ROOT,p.control(self.d,self.p,self.v,self.a,self.m));b={x['ref']:x for x in a};self.assertEqual(len(a),78);self.assertEqual(b['A_MODULE_U951']['pins']['6'],'ADAPTER_5V');self.assertEqual(b['A_MODULE_U951']['pins']['8'],'GND_A');self.assertEqual(b['A_MODULE_US950']['pins']['6'],'A_MODULE_USB_5V_RAW');self.assertTrue(all(n not in ('GND_L','+5V_L','RX_VIO_A') for x in a for n in x['pins'].values()))
    def test_full_output(self):
        with tempfile.TemporaryDirectory() as t:
            result=p.generate(ROOT,Path(t)/'new');self.assertFalse(result['physical']);self.assertEqual(result['full_R19A'],'NOT_RUN');self.assertEqual(result['harness']['adapter_supply']['return_port'],'J9.2')
if __name__=='__main__':unittest.main()
