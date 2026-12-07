import unittest,tempfile,sys,csv,collections
from pathlib import Path
from service_isolation import design,split_design,screen,policy,fault_matrix
from generate_cad import generate
from procurement_r14 import write
sys.path.append(str(Path(__file__).resolve().parents[2]/'tools'))
from audit_run9 import parse,fields,field

def xy(n):return tuple(round(float(x)*10000) for x in field(n,'at')[1:3])
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blocks=design();cls.parts={p['ref']:p for b in cls.blocks for p in b}
    def test_preserved_field(self):self.assertEqual(self.blocks[:8],split_design()[:8])
    def test_count_and_old_supervisors_absent(self):
        self.assertEqual(len(self.parts),157)
        self.assertFalse(any(p['value'] in ('CD74HC123E','LM393P','UTC TL431G-T92-B') for p in self.blocks[-1]))
    def test_receive_and_transmit_disconnect(self):
        for tag,num,other,rail,gnd,rx,tx in [('A',101,102,'ADAPTER_5V','GND_A','ADAPTER_RX','ADAPTER_TX'),('B',102,101,'+5V_L','GND_L','MCU_RX','MCU_TX')]:
            p=lambda k:self.parts[k+str(num)]['pins'];n=lambda k:k+'_'+tag
            self.assertEqual(p('JE'),{'1':rail,'2':n('ARM')});self.assertEqual(p('RLED'),{'1':n('ARM'),'2':n('A')});self.assertEqual(p('JR'),{'1':n('RX_OPT'),'2':n('RX_LINK')});self.assertEqual(p('RISO'),{'1':n('RX_LINK'),'2':rx});self.assertEqual(p('RIDLE'),{'1':rail,'2':rx});self.assertEqual(p('RDIS'),{'1':rail,'2':gnd});self.assertEqual(p('UI')['1'],tx)
            self.assertEqual(self.parts['UX'+str(other)]['pins']['6'],n('RX_OPT'));self.assertEqual(self.parts['UX'+str(other)]['pins']['5'],gnd);self.assertEqual(self.parts['UX'+str(other)]['pins']['7'],rail);self.assertEqual(self.parts['UX'+str(other)]['pins']['8'],rail)
    def test_no_conductive_bridge_in_topology(self):
        # Conservative structural graph: join ALL pins of ordinary components, even open links;
        # opto barriers separated explicitly. No physical insulation or external cable claim.
        graph=collections.defaultdict(set)
        for ref,p in self.parts.items():
            pinsets=[list(p['pins'])]
            if ref.startswith('UX'):pinsets=[['2','3'],['5','6','7','8']]
            elif ref.startswith('UO'):pinsets=[['1','2'],['3','4']]
            for pins in pinsets:
                ns={p['pins'][i] for i in pins}-{None}
                for a in ns:graph[a].update(ns-{a})
        def reach(start):
            seen={start};pending=[start]
            while pending:
                for n in graph[pending.pop()]-seen:seen.add(n);pending.append(n)
            return seen
        domains=[reach('GND_A'),reach('GND_L')]+[reach(f'F{i}_RET') for i in range(1,9)]
        for i,a in enumerate(domains):
            for b in domains[i+1:]:self.assertFalse(a&b)
        self.assertIn('ADAPTER_5V',domains[0]);self.assertIn('MCU_RX',domains[1]);self.assertIn('USB_5V',domains[1]);self.assertIn('EXT_5V',domains[1]);self.assertEqual(set(graph),set.union(*domains))
    def test_u9_and_sw9(self):
        p=self.parts['U9']['pins'];self.assertEqual([p[str(i)] for i in range(5,13)],[f'SIG{i}' for i in range(1,9)]);self.assertEqual((p['1'],p['2'],p['4'],p['16']),('MCU_TX','MCU_RX','GND_L','+5V_L'));self.assertEqual(self.parts['SW9']['pins'],{'1':'USB_5V','2':'+5V_L','3':'EXT_5V'})
    def test_model_and_limits(self):
        r=screen();self.assertEqual(r['cases'],256);self.assertGreater(r['led_mA'][0],5);self.assertLess(r['led_mA'][1],15);self.assertLess(r['max_rx_low_V'],.8);self.assertGreater(r['min_rx_high_V'],.7*5.25);self.assertLess(r['max_sink_mA'],13);self.assertLess(r['max_rc_rise_us'],r['bit_us']/8);self.assertFalse(r['physical_acceptance'])
    def test_discharge_model_only(self):
        r=screen();self.assertEqual(r['bleeder_cases'],8);self.assertLess(r['max_discharge_to_0_3_s'],.8);self.assertLess(r['max_bleeder_mW'],15);self.assertGreater(r['max_stored_energy_mJ'],1.6)
    def test_policy_and_negative_cases(self):
        r=fault_matrix();self.assertEqual(len(r),1152);self.assertEqual(sum(x['status']=='BENCH_CANDIDATE' for x in r),9)
        self.assertEqual(policy(5,5,True,True,True,True,True),'BLOCKED_LINKS_PRESENT');self.assertEqual(policy(0,5,True,True,True,True),'BLOCKED_LINKS_PRESENT');self.assertEqual(policy(0,5,False,False,False,False),'DISCONNECTED')
        # Physical rail failure while links inserted is NOT automatically inhibited.
        self.assertEqual(policy(5,4.49,True,True,True,True),'BLOCKED_LINKS_PRESENT')
    def test_bom(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'bom.csv';write(p)
            with p.open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
            self.assertEqual(sum(int(r['quantity']) for r in rows),157);self.assertEqual({ref for row in rows for ref in row['references'].split()},set(self.parts))
    def test_actual_serialized_connections(self):
        with tempfile.TemporaryDirectory() as td:
            r=generate(td);root=parse((Path(td)/'R2DTR14.kicad_sch').read_text())
        lib={x[1]:x for x in fields(field(root,'lib_symbols'),'symbol')};labels={xy(x):x[1] for x in fields(root,'label')};nc={xy(x) for x in fields(root,'no_connect')};wires={}
        for x in fields(root,'wire'):
            a,b=[tuple(round(float(v)*10000) for v in t[1:3]) for t in field(x,'pts')[1:]];self.assertNotIn(a,wires);wires[a]=b
        actual={}
        for s in fields(root,'symbol'):
            ref=next(v[2] for v in fields(s,'property') if v[1]=='Reference');x,y=xy(s);pins={}
            for sub in fields(lib[field(s,'lib_id')[1]],'symbol'):
                for p in fields(sub,'pin'):
                    px,py=xy(p);ep=x+px,y-py;pins[field(p,'number')[1]]=None if ep in nc else labels[wires[ep]]
            self.assertNotIn(ref,actual);actual[ref]=pins
        self.assertEqual(actual,{ref:p['pins'] for ref,p in self.parts.items()});self.assertEqual((r['refs'],r['pins'],r['nc'],r['nets']),(157,425,26,120));self.assertEqual(len(wires),399);self.assertEqual(len(nc),26)
if __name__=='__main__':unittest.main(verbosity=2)
