"""H1 isolated harness contract tests; optional real R19A design JSON input.
Synthetic interface fixture is not physical or full-design acceptance.
"""
import copy
import unittest
import json
import os
from pathlib import Path
from power_selector import bind, contacts, screen


def blocks():
    path=os.environ.get('LA08_R19A_DESIGN')
    if path:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    return [[{'ref':ref,'pins':pins} for ref,pins in (
        ('J11',{'1':'USB_5V','2':'GND_L'}),('J10',{'1':'EXT_5V','2':'GND_L'}),
        ('SW9',{'1':'USB_5V','2':'+5V_L','3':'EXT_5V'}),('C2',{'1':'+5V_L','2':'GND_L'}),
        ('J9',{'1':'ADAPTER_5V','2':'GND_A','3':'ADAPTER_TX','4':'ADAPTER_RX'}),
        ('U9',{'4':'GND_L','16':'+5V_L'}))]]


class HarnessTests(unittest.TestCase):
    def test_three_wires_no_mutation(self):
        b=blocks();old=copy.deepcopy(b)
        rows=bind(b)
        self.assertEqual(b,old)
        self.assertEqual([(r['board_header'],r['switch_lug'],r['net']) for r in rows],
                         [('SW9.1','1','USB_5V'),('SW9.2','2','+5V_L'),('SW9.3','3','EXT_5V')])

    def test_switch_positions(self):
        self.assertEqual(contacts(1),('EXT_5V','+5V_L'))
        self.assertEqual(contacts(2),())
        self.assertEqual(contacts(3),('USB_5V','+5V_L'))
        with self.assertRaises(KeyError):contacts(4)

    def test_wrong_interface_rejected(self):
        for ref,pin in [('SW9','1'),('J9','2'),('U9','16'),('C2','1'),('J11','1'),('J10','2')]:
            b=copy.deepcopy(blocks());p=next(p for group in b for p in group if p['ref']==ref)
            p['pins'][pin]='INVALID'
            with self.subTest(ref=ref),self.assertRaises(ValueError):bind(b)

    def test_duplicate_rejected(self):
        b=copy.deepcopy(blocks());b[0].append(copy.deepcopy(b[0][0]))
        with self.assertRaises(ValueError):bind(b)

    def test_rail_boundaries(self):
        r=screen();self.assertFalse(r['physical_acceptance']);self.assertEqual(len(r['cases']),45)
        self.assertEqual(sum(c['screen']=='OUTSIDE_ASSUMED_RAIL' for c in r['cases']),9)
        self.assertAlmostEqual(min(c['rail_V'] for c in r['cases']),4.71)
        self.assertIsNone(r['dynamic_BBM_gap_us']);self.assertIsNone(r['contact_resistance_max'])

if __name__=='__main__':unittest.main()
