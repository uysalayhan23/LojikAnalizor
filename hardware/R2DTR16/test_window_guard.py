"""Actual imported R14/R15 topology, conditional R16 model and negative controls."""
import copy, json, subprocess, unittest
from window_guard import ROOT, PINS, git_blob, baseline, design, topology, screen, service_paths, dynamic_cases, event_trace

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r14,cls.r15=baseline(); cls.r16=design(cls.r15)
        cls.by={p['ref']:p for b in cls.r16 for p in b}
    def test_source_pins(self):
        for p,h in PINS.items(): self.assertEqual(git_blob((ROOT/p).read_bytes()),h)
    def test_r15_actual_node_evidence(self):
        raw=subprocess.check_output(['node',str(ROOT/'hardware/R2DTR15/guard.mjs')])
        self.assertEqual(git_blob(raw),'f5cf688654301f4ee0c52dd2f6ea930ab2ef66d0')
    def test_counts(self):
        for blocks,expected in [(self.r14,(157,425,26,120)),(self.r15,(171,457,22,128)),(self.r16,(227,593,24,154))]:
            t=topology(blocks); self.assertEqual((t['refs'],t['pins'],t['nc'],t['nets']),expected); self.assertEqual(t['domains'],10)
    def test_preserved_fields_and_old_parts(self):
        self.assertEqual(self.r14[:8],self.r15[:8]); self.assertEqual(self.r15[:8],self.r16[:8])
        old={p['ref']:p for b in self.r15 for p in b}
        self.assertEqual({r for r,p in old.items() if p!=self.by[r]},{'J9','UX101','UX102'})
        old_copy=copy.deepcopy(self.r15); design(self.r15); self.assertEqual(old_copy,self.r15)
    def test_exact_monitor_and_clamps(self):
        for t,n,o,rail,gnd in [('A',101,102,'ADAPTER_5V','GND_A'),('B',102,101,'+5V_L','GND_L')]:
            p=lambda ref:self.by[ref+str(n)]['pins']; net=lambda x:x+'_'+t
            self.assertEqual(p('UW'),dict(zip('12345678',(net('RAW_PG'),net('REF125'),net('LOW_SENSE'),gnd,net('REF125'),net('HIGH_SENSE'),net('RAW_PG'),rail))))
            self.assertEqual(p('URF'),{'1':None,'2':net('REF25'),'3':gnd})
            self.assertEqual(p('QW'),{'1':rail,'2':net('W_BASE'),'3':net('RAW_BAD')})
            self.assertEqual(p('QRAW')['1'],net('BASE')); self.assertEqual(p('QRST')['1'],net('RST')); self.assertEqual(p('QRE')['1'],net('EN_BASE'))
            self.assertEqual(p('QEN'),{'1':rail,'2':net('EN_BASE'),'3':net('RX_ENABLE')})
            self.assertEqual(p('RED'),{'1':net('RX_ENABLE'),'2':gnd}); self.assertEqual(self.by['UX'+str(o)]['pins']['7'],net('RX_ENABLE'))
            self.assertEqual(p('UI')['9'],gnd); self.assertIsNone(p('UI')['8'])
    def test_j9_signal_cut(self):
        for pin,ref,net in [('3','JTX101','ADAPTER_TX'),('4','JRX101','ADAPTER_RX')]:
            self.assertEqual(self.by['J9']['pins'][pin],'EXT_'+net)
            self.assertEqual(self.by[ref]['pins'],{'1':'EXT_'+net,'2':net})
            self.assertEqual({p['ref'] for p in self.by.values() if 'EXT_'+net in p['pins'].values()},{'J9',ref})
    def test_bad_baseline(self):
        b=copy.deepcopy(self.r15); next(p for p in b[-1] if p['ref']=='UX102')['pins']['7']='WRONG'
        with self.assertRaises(ValueError): design(b)
    def test_cross_domain_rejected(self):
        b=copy.deepcopy(self.r16); next(p for p in b[-1] if p['ref']=='RED101')['pins']['2']='GND_L'
        with self.assertRaises(ValueError): topology(b)
    def test_window(self):
        s=screen(); self.assertEqual(s['corners'],8192); self.assertTrue(s['conditional_static_pass']); self.assertGreater(s['common_mode_margin_at_trip_V'],1)
        self.assertGreater(s['ref_current_mA'][0],.065); self.assertLess(s['ref_current_mA'][1],1); self.assertFalse(s['icl_fixed_upper_possible'])
    def test_raw_and_enable(self):
        s=screen(); self.assertEqual(s['raw_cases'],256); self.assertEqual(s['enable_cases'],64)
        self.assertLess(s['raw_sink_upper_mA'],4); self.assertLess(s['raw_pnp_forced_beta_upper'],10); self.assertLess(s['raw_npn_forced_beta_upper'],10)
        self.assertLess(s['enable_open_drive_max_V'],.8); self.assertLess(s['enable_gate_current_upper_mA'],4); self.assertLess(s['enable_forced_beta_upper'],10); self.assertFalse(s['physical_acceptance'])
    def test_passive_backfeed(self):
        s=service_paths(); self.assertEqual(s['cases'],128); self.assertLess(s['both_open_max_V'],.3); self.assertGreater(s['rx_only_max_V'],.3); self.assertGreater(s['both_closed_max_V'],1)
    def test_dynamic_negative_controls(self):
        d=dynamic_cases(); self.assertTrue(d['ov_captured'][2]['tx_blocked']); self.assertTrue(d['ov_captured'][4]['rx_blocked']); self.assertFalse(d['ov_captured'][5]['tx_blocked'])
        self.assertTrue(d['raw_only_reset_missed'][2]['tx_blocked']); self.assertFalse(d['raw_only_reset_missed'][3]['tx_blocked'])
        self.assertTrue(d['both_missed'][2]['target_violation']); self.assertIsNone(d['collapse'][2]['tx_blocked']); self.assertTrue(d['uv_captured'][2]['rx_blocked'])
    def test_bad_event(self):
        with self.assertRaises(ValueError): event_trace([(0,5,False,False),(0,5,False,False)])

if __name__=='__main__': unittest.main(verbosity=2)
