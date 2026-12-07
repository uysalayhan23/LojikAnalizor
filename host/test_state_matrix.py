import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from state_matrix import verify,scan,locate
from test_rule_profile import recording
from session_index import SessionIndex
from event_core import LOST
from pulse_search import ScanCancelled


def wave(states):return [(i,i+1,s) for i,s in enumerate(states)]


class StateTests(unittest.TestCase):
    def test_projected_occupancy_and_runs(self):
        r=verify([wave([0,1,5,3,0,1])],3)
        self.assertEqual((r['observed_ticks'],r['transitions'],r['blocks']),(6,4,1))
        self.assertEqual([(s['state'],s['ticks'],s['runs'],s['longest_ticks'],s['censored_runs']) for s in r['states']],[(0,2,2,1,1),(1,3,2,2,1),(3,1,1,1,0)])
        self.assertEqual([(e['source'],e['target'],e['count']) for e in r['edges']],[(0,1,2),(1,3,1),(3,0,1)])
        self.assertEqual(r['edges'][0]['first'],((0,0),(0,1)));self.assertEqual(r['edges'][0]['last'],((0,4),(0,5)))

    def test_all_states_and_long_interval(self):
        r=verify([wave(range(256))]);self.assertEqual((len(r['states']),len(r['edges']),r['transitions']),(256,255,255))
        r=verify([[(0,10_000_000,255)]]);self.assertEqual(r['states'][0]['longest_ticks'],10_000_000)
        self.assertEqual(r['states'][0]['censored_runs'],1)

    def test_independent_boundaries(self):
        r=verify([wave([1,1]),wave([1,0])],1,True)
        self.assertEqual((r['blocks'],r['transitions']),(2,1));self.assertEqual(r['states'][1]['runs'],2)
        self.assertEqual(r['states'][1]['censored_runs'],2)
        self.assertEqual(verify([],1)['states'],[])

    def test_random_reference(self):
        rng=random.Random(37)
        for _ in range(100):
            values=[rng.randrange(256) for _ in range(80)];mask=rng.randint(1,255);v=[s&mask for s in values];r=verify([wave(values)],mask)
            self.assertEqual({e['state']:e['ticks'] for e in r['states']},{s:v.count(s) for s in set(v)})
            pairs=[(a,b) for a,b in zip(v,v[1:]) if a!=b]
            self.assertEqual({(e['source'],e['target']):e['count'] for e in r['edges']},{p:pairs.count(p) for p in set(pairs)})
            self.assertEqual(sum(e['runs'] for e in r['states']),len(pairs)+1)

    def test_bad_input_and_cancel(self):
        for mask in (0,256,True,1.0):
            with self.assertRaises(ValueError):verify([],mask)
        with self.assertRaises(ValueError):verify([[(0,1,0),(2,3,0)]])
        with self.assertRaises(ScanCancelled):verify([wave([1])],cancelled=lambda:True)


class StateRecordTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.path=Path(d.name)/'trace.jsonl'

    def test_cross_page_evidence_and_mutation(self):
        idx=recording(self.path,[0]*128+[1,1,3,0]);r=scan(idx,3)
        self.assertEqual(r['edges'][0]['first'],((0,128),(1,129)))
        self.assertEqual(locate(idx,r,'edges',0),(1,129,1));self.assertEqual(locate(idx,r,'states',0),(0,1,1))
        with self.path.open('a') as f:f.write(' ')
        with self.assertRaises(ValueError):locate(idx,r,'edges',0)

    def test_lost_and_prefix(self):
        idx=recording(self.path,[0,1,3],LOST);r=scan(idx,3)
        self.assertEqual((r['observed_ticks'],r['transitions']),(2,1));self.assertEqual(r['observed_terminal'],LOST)
        self.assertNotIn(3,[e['state'] for e in r['states']])
        idx=recording(self.path,[0,1,0]);self.path.write_text(self.path.read_text()+'{bad\n');r=scan(SessionIndex(self.path),3)
        self.assertTrue(r['prefix_error']);self.assertIsNone(r['terminal'])

    def test_actual_la02_no_cross_block(self):
        rows=[dict(type='session',version='LA02')]+[dict(type='frame',nominal_period_us=100,samples_hex=bytes([s]*1024).hex()) for s in (0,3)]
        self.path.write_text('\n'.join(map(json.dumps,rows))+'\n');idx=SessionIndex(self.path);r=scan(idx,3)
        self.assertEqual((r['observed_ticks'],r['blocks'],r['transitions']),(2048,2,0))
        self.assertEqual([e['censored_runs'] for e in r['states']],[1,1])
