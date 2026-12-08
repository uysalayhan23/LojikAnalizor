import json
import random
import tempfile
import unittest
from pathlib import Path
from cycle_diagnosis import config,verify,scan,locate
from test_dwell_reference import recording,wave
from event_core import LOST
from pulse_search import ScanCancelled
from session_index import SessionIndex

SETTINGS=(3,(0,1,3),4,6)


class CycleTests(unittest.TestCase):
    def test_complete_order_and_duration_independent(self):
        states=[2,0,1,1,3,0,3,1,0,1,1,1,3,3,3,0,2]
        r=verify([wave(states)],SETTINGS)
        self.assertEqual(r['counts'],dict(match=2,different=1,prefix=1,open=1))
        self.assertEqual(r['timing'],dict(short=1,within=1,long=1,unknown=2,open_above=0))
        self.assertEqual(r['complete'],dict(n=3,min=3,max=7,sum=14))
        self.assertEqual(r['rows']['different'][0]['mismatch'],dict(step=2,expected=1,actual=3,location=(0,6)))
        self.assertEqual(sum(x['ticks'] for rows in r['rows'].values() for x in rows),len(states))

    def test_missing_step_and_extra_step(self):
        r=verify([wave([2,0,1,0,1,3,2,0])],SETTINGS)
        a,b=r['rows']['different'];self.assertEqual(a['mismatch'],dict(step=3,expected=3,actual=0,location=(0,3)))
        self.assertEqual(b['mismatch'],dict(step=4,expected=0,actual=2,location=(0,6)))
        self.assertEqual(a['closing'],(0,3));self.assertEqual(b['closing'],(0,7))

    def test_initial_anchor_is_not_start_and_open_above(self):
        r=verify([wave([0,1,3,0]+[1]*9)],SETTINGS)
        self.assertEqual(r['complete']['n'],0);self.assertEqual(r['counts']['prefix'],1)
        self.assertTrue(r['rows']['prefix'][0]['end_known']);self.assertFalse(r['rows']['prefix'][0]['start_known'])
        self.assertEqual(r['timing']['open_above'],1);self.assertIsNone(r['rows']['open'][0]['closing'])
        r=verify([wave([1,1,1])],SETTINGS);self.assertEqual(r['counts']['prefix'],1);self.assertFalse(r['rows']['prefix'][0]['end_known'])

    def test_random_entry_reference(self):
        rng=random.Random(40)
        for _ in range(100):
            v=[rng.randrange(8) for _ in range(150)];p=[s&3 for s in v];entries=[i for i in range(1,len(p)) if p[i]==0 and p[i-1]!=0]
            r=verify([wave(v)[:73],wave(v)[73:]],SETTINGS)
            self.assertEqual(r['complete']['n'],max(0,len(entries)-1))
            expected=[]
            for a,b in zip(entries,entries[1:]):
                seq=[p[a]]+[p[i] for i in range(a+1,b) if p[i]!=p[i-1]]
                expected.append(('match' if seq==[0,1,3] else 'different',b-a))
            actual=[(g,x['ticks']) for g in ('match','different') for x in r['rows'][g]]
            self.assertEqual(sorted(actual),sorted(expected));self.assertEqual(sum(x['ticks'] for rows in r['rows'].values() for x in rows),len(v))

    def test_bounded_preview_and_counts(self):
        r=verify([wave([2,0]+[1,3]*100+[0,1,3]*1200+[0])],SETTINGS,limit=3)
        self.assertEqual(r['counts']['different'],1);self.assertEqual(r['counts']['match'],1200)
        self.assertTrue(r['rows']['different'][0]['truncated']);self.assertEqual(len(r['rows']['different'][0]['preview']),64);self.assertEqual(len(r['rows']['match']),3)
        r=verify([[(0,10_000_000,2)]],SETTINGS);self.assertEqual(r['observed_ticks'],10_000_000)

    def test_invalid_and_cancel(self):
        for cfg in ((True,(0,1),1,2),(3,(0,0),1,2),(3,(0,4),1,2),(3,(0,1,0),1,2),(3,(0,1),5,4)):
            with self.assertRaises(ValueError):config(*cfg)
        with self.assertRaises(ScanCancelled):verify([wave([0])],SETTINGS,cancelled=lambda:True)
        with self.assertRaises(ValueError):verify([[(0,1,0),(2,3,1)]],SETTINGS)


class CycleRecordTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.path=Path(d.name)/'trace.jsonl'
    def test_actual_cross_page_and_mutation(self):
        idx=recording(self.path,[2]*127+[0,1,3,0,2]);r=scan(idx,SETTINGS)
        self.assertEqual(locate(idx,r,'match',0)[:2],(0,128));self.assertEqual(locate(idx,r,'match',0,'closing')[:2],(1,131))
        self.assertEqual(locate(idx,r,'match',0,'last')[:2],(1,130))
        with self.assertRaises(ValueError):locate(idx,r,'match',0,'mismatch')
        with open(self.path,'a') as f:f.write(' ')
        with self.assertRaises(ValueError):locate(idx,r,'match',0)
    def test_lost_and_independent_blocks(self):
        idx=recording(self.path,[2,0,1,3,0],terminal=LOST);r=scan(idx,SETTINGS)
        self.assertEqual(r['coverage'],'lost');self.assertEqual(r['complete']['n'],0);self.assertEqual(r['observed_ticks'],4)
        data=bytes([2]*1023+[0]);data2=bytes([1,3,0]+[2]*1021)
        self.path.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA02'),dict(type='frame',nominal_period_us=100,samples_hex=data.hex()),dict(type='frame',nominal_period_us=100,samples_hex=data2.hex())]))+'\n')
        r=scan(SessionIndex(self.path),SETTINGS);self.assertEqual(r['coverage'],'independent_blocks');self.assertEqual(r['blocks'],2);self.assertEqual(r['complete']['n'],0);self.assertEqual(r['observed_ticks'],2048)
