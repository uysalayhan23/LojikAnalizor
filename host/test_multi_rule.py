import json
import random
import unittest
from unittest.mock import patch
from level_rule import verify as single
from multi_rule import verify, scan, locate, ruleset
from pulse_search import ScanCancelled
import test_level_rule as fixtures
from session_index import SessionIndex
wave=fixtures.wave
from event_core import LOST

A=(1,1,None,None,None,None,None,None)
B=(None,1,0,None,None,None,None,None)
RULES=(('A',A,3),('B',B,2))


class MultiTests(unittest.TestCase):
    def test_exact_single_rule_equivalence(self):
        rng=random.Random(35)
        for independent in (False,True):
            for _ in range(30):
                states=[rng.randrange(256) for _ in range(96)]
                pages=[wave(states[:32]),wave(states[32:64]),wave(states[64:])] if independent else [wave(states)[:32],wave(states)[32:64],wave(states)[64:]]
                rules=tuple((str(i),tuple(rng.choice((0,1,None)) for _ in range(7))+(1,),rng.randint(1,8)) for i in range(16))
                r=verify(pages,rules,independent,5)
                for e,(_,levels,minimum) in zip(r['rules'],rules):
                    expected=single(pages,levels,minimum,independent,5)
                    for k in ('counts','rows','matching_ticks','longest_ticks','observed_ticks','matching_fraction','truncated'):
                        self.assertEqual(e[k],expected[k])

    def test_one_pass_union_overlap(self):
        pages=iter([wave([0,3,3,7,2,0])]);r=verify(pages,RULES)
        self.assertEqual((r['observed_ticks'],r['union_ticks'],r['overlap_ticks'],r['unmatched_ticks']),(6,4,2,2))
        self.assertEqual([e['matching_ticks'] for e in r['rules']],[3,3])
        self.assertEqual([e['counts']['qualified'] for e in r['rules']],[1,1])
        self.assertEqual(r['rules'][0]['rows'][0]['proof'],(0,3))

    def test_outcomes_and_block_boundaries(self):
        r=verify([wave([3,3]),wave([3,0])],RULES,True)
        self.assertEqual(r['blocks'],2);self.assertEqual(r['rules'][0]['outcome'],'uncertain')
        self.assertEqual(r['rules'][1]['outcome'],'observed_threshold')
        self.assertEqual(verify([],RULES)['rules'][0]['outcome'],'no_observation')
        self.assertEqual(verify([wave([0,3,0])],RULES)['rules'][0]['outcome'],'below_threshold')
        self.assertEqual(verify([wave([0,0])],RULES)['rules'][0]['outcome'],'not_observed')

    def test_bounded_all_counts(self):
        r=verify([wave([0,3,3,3,0]*1200)],RULES,limit=3)
        self.assertEqual([e['counts']['qualified'] for e in r['rules']],[1200,1200])
        self.assertEqual([len(e['rows']) for e in r['rules']],[3,3]);self.assertEqual(r['union_ticks'],3600)

    def test_validation_and_cancel(self):
        for rules in ((),RULES*9,(RULES[0],('a',B,1)),((' ',A,1),),(('x',A,0),)):
            with self.assertRaises(ValueError):ruleset(rules)
        with self.assertRaises(ValueError):verify([[(0,1,0),(2,3,3)]],RULES)
        with self.assertRaises(ScanCancelled):verify([wave([0,3])],RULES,cancelled=lambda:True)


class RecordMultiTests(unittest.TestCase):
    setUp=fixtures.RecordLevelTests.setUp
    record=fixtures.RecordLevelTests.record

    def test_actual_pages_and_locations(self):
        for version in ('LA03','LA04'):
            idx=self.record([0]*127+[3,3,7,7,0],version=version)
            with patch.object(idx,'page',wraps=idx.page) as read:
                r=scan(idx,RULES);self.assertEqual(read.call_count,len(idx.offsets))
            self.assertEqual(locate(idx,r,0,0,'proof'),(1,130,1))
            self.assertEqual(locate(idx,r,1,0,'exit'),(1,130,2))
            self.assertEqual(r['observed_ticks'],132)
            self.assertEqual(r['source_bytes'],self.path.stat().st_size)

    def test_lost_prefix_mutation(self):
        idx=self.record([0,3,3],terminal=LOST);r=scan(idx,RULES)
        self.assertEqual(r['rules'][0]['outcome'],'uncertain');self.assertEqual(r['observed_terminal'],LOST)
        with self.assertRaises(ValueError):locate(idx,r,0,0,'proof')
        idx=self.record([0,3,3,3,0],suffix='{bad');r=scan(idx,RULES)
        self.assertTrue(r['prefix_error']);self.assertIsNone(r['terminal'])
        with self.path.open('a') as f:f.write(' ')
        with self.assertRaises(ValueError):locate(idx,r,0,0,'proof')
        idx=self.record([0,3,0])
        def mutate(*a):
            with self.path.open('a') as f:f.write(' ')
        with self.assertRaises(ValueError):scan(idx,RULES,progress=mutate)

    def test_actual_independent_blocks(self):
        blocks=[bytes([0]*1022+[3,3]),bytes([3,3]+[0]*1022)]
        rows=[dict(type='session',version='LA02')]+[dict(type='frame',nominal_period_us=100,samples_hex=b.hex()) for b in blocks]
        self.path.write_text('\n'.join(map(json.dumps,rows))+'\n')
        idx=SessionIndex(self.path);r=scan(idx,RULES)
        self.assertEqual((r['observed_ticks'],r['blocks'],r['union_ticks'],r['overlap_ticks']),(2048,2,4,4))
        self.assertEqual(r['rules'][0]['counts']['censored'],2)
        self.assertEqual(r['rules'][1]['counts']['qualified'],2)
        self.assertEqual(locate(idx,r,1,1,'proof'),(1,1,2))
