import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from event_core import LOST
from level_rule import verify, scan
from pulse_search import ScanCancelled
from session_index import SessionIndex
import test_signal_order_record as fixtures

RULE=(1,1,None,None,None,None,None,None)


def wave(states):
    return [(i,i+1,s) for i,s in enumerate(states)]


class LevelRuleTests(unittest.TestCase):
    def test_cross_page_inclusive_proof(self):
        r=verify([[(0,2,0),(2,4,3)],[(4,8,7),(8,9,0)]],RULE,minimum=3)
        self.assertEqual(r['counts'],dict(qualified=1,short=0,censored=0))
        row=r['rows'][0]
        self.assertEqual((row['first'],row['proof'],row['last'],row['exit'],row['ticks']),((0,2),(1,4),(1,7),(1,8),6))
        self.assertFalse(row['left_censored']);self.assertFalse(row['right_censored'])
        self.assertEqual((r['observed_ticks'],r['matching_ticks'],r['longest_ticks']),(9,6,6))
        self.assertAlmostEqual(r['matching_fraction'],2/3)

    def test_boundary_censor_and_short(self):
        r=verify([wave([3,0,3,0,3])],RULE,minimum=2)
        self.assertEqual(r['counts'],dict(qualified=0,short=1,censored=2))
        self.assertTrue(r['rows'][0]['left_censored']);self.assertTrue(r['rows'][-1]['right_censored'])
        self.assertIsNone(r['rows'][-1]['exit']);self.assertTrue(all(row['proof'] is None for row in r['rows']))
        r=verify([wave([3,3])],RULE,minimum=2)
        self.assertEqual(r['counts']['qualified'],1);self.assertEqual(r['rows'][0]['proof'],(0,1))
        self.assertTrue(r['rows'][0]['left_censored']);self.assertTrue(r['rows'][0]['right_censored'])

    def test_active_low_and_irrelevant_changes(self):
        rule=(None,None,None,None,None,None,0,1)
        r=verify([wave([0,128,129,191,192,0])],rule,minimum=3)
        self.assertEqual(r['counts']['qualified'],1);self.assertEqual(r['rows'][0]['ticks'],3)
        self.assertEqual(r['rows'][0]['proof'],(0,3));self.assertEqual(r['rows'][0]['exit'],(0,4))

    def test_independent_no_join(self):
        blocks=[wave([0,3,3]),wave([3,3,0])]
        r=verify(blocks,RULE,minimum=3,independent=True)
        self.assertEqual(r['counts'],dict(qualified=0,short=0,censored=2))
        self.assertEqual(r['matching_ticks'],4);self.assertEqual(r['longest_ticks'],2)
        self.assertEqual(r['rows'][1]['first'],(1,0))
        with self.assertRaises(ValueError):verify(blocks,RULE,minimum=3)

    def test_all_runs_bounded_and_no_observation(self):
        r=verify([wave([0,3,3,0]*1200)],RULE,2,limit=3)
        self.assertEqual(r['counts']['qualified'],1200);self.assertEqual(len(r['rows']),3)
        self.assertTrue(r['truncated']);self.assertEqual(r['matching_ticks'],2400)
        r=verify([],RULE,1);self.assertIsNone(r['matching_fraction']);self.assertEqual(r['observed_ticks'],0)
        r=verify([[(0,10000000,3)]],RULE,10000000)
        self.assertEqual(r['rows'][0]['proof'],(0,9999999))

    def test_invalid_and_cancel(self):
        for levels,minimum,limit in (([None]*8,1,1),([True]+[None]*7,1,1),(RULE,0,1),(RULE,1,True),(RULE,10000001,1),([1]*7,1,1)):
            with self.assertRaises(ValueError):verify([],levels,minimum,limit=limit)
        for intervals in ([(0,1,256)],[(0,0,0)],[(0,1,0),(2,3,3)],[(False,1,3)]):
            with self.assertRaises(ValueError):verify([intervals],RULE)
        with self.assertRaises(ScanCancelled):verify([wave([0,3])],RULE,cancelled=lambda:True)


class RecordLevelTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.path=Path(d.name)/'trace.jsonl'

    def record(self,states,**kw):
        return fixtures.RecordOrderTests.record(self,states,**kw)

    def test_actual_la03_la04_and_lost(self):
        for version in ('LA03','LA04'):
            idx=self.record([0]*127+[3,3,7,7,0],version=version)
            r=scan(idx,RULE,minimum=3);row=r['rows'][0]
            self.assertEqual((row['first'],row['proof'],row['last'],row['exit']),((0,128),(1,130),(1,131),(1,132)))
            self.assertEqual(r['source_sha256'],hashlib.sha256(self.path.read_bytes()).hexdigest())
            self.assertEqual(r['counts']['qualified'],1)
        r=scan(self.record([0,3,3],terminal=LOST),RULE,minimum=2)
        self.assertEqual(r['counts']['censored'],1);self.assertIsNone(r['rows'][0]['proof'])
        self.assertEqual(r['observed_terminal'],LOST)
        r=scan(self.record([0,3,3,0],suffix='{bad'),RULE,minimum=2)
        self.assertEqual(r['counts']['qualified'],1);self.assertTrue(r['prefix_error']);self.assertIsNone(r['terminal'])

    def test_actual_la02_and_mutation(self):
        blocks=[bytes([0]*1022+[3,3]),bytes([3,3]+[0]*1022)]
        self.path.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA02')]+[dict(type='frame',nominal_period_us=100,samples_hex=b.hex()) for b in blocks]))+'\n')
        r=scan(SessionIndex(self.path),RULE,minimum=3)
        self.assertEqual(r['counts']['censored'],2);self.assertEqual(r['observed_ticks'],2048)
        self.assertEqual(r['matching_ticks'],4);self.assertTrue(r['discontinuous'])
        idx=self.record([0,3,3,0]);
        def mutate(*args):
            with self.path.open('a') as f:f.write(' ')
        with self.assertRaises(ValueError):scan(idx,RULE,progress=mutate)
        with self.assertRaises(ScanCancelled):scan(self.record([0,3,0]),RULE,cancelled=lambda:True)
