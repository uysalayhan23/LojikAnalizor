import json
import tempfile
import unittest
from pathlib import Path
from response_core import scan
from pulse_search import ScanCancelled
from event_core import LOST
from session_index import SessionIndex
from test_protocol_core import segments
import test_decoder_export as fixtures


class ResponseTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'trace.jsonl'

    def record(self,wave,**kw):
        return fixtures.ExportTests.record(self,segments(wave),**kw)

    def test_distribution_and_limit(self):
        wave=[0]+([1]*2+[3]+[0]*12+[1]*5+[3]+[0]*12+[3]+[0]*12)*400
        for version in ('LA03','LA04'):
            idx=self.record(wave,version=version);r=scan(idx,window=10,limit=3)
            self.assertEqual(r['counts'],dict(paired=1200,missing=0,censored=0,overlap=0))
            self.assertEqual((r['min_ticks'],r['max_ticks'],r['sum_ticks'],r['simultaneous']),(0,5,2800,400))
            self.assertAlmostEqual(r['mean_ticks'],7/3);self.assertEqual(sum(r['histogram']),1200)
            self.assertEqual(len(r['rows']),3)
            for row in scan(idx,window=10)['rows']:
                self.assertTrue(any(a<=row['response_tick']<b for a,b,v in idx.page(row['response_page'])))

    def test_overlap_and_deadline(self):
        r=scan(self.record([0,1,0,3,0,1,0,2]+[0]*10+[1]*5+[3,0]),window=5)
        self.assertEqual(r['counts'],dict(paired=1,missing=0,censored=0,overlap=3))
        self.assertEqual(r['unmatched'],2);self.assertEqual(r['rows'][-1]['delay_ticks'],5)

    def test_missing_vs_censored_and_lost(self):
        r=scan(self.record([0]+[1]*5),window=4)
        self.assertEqual(r['counts']['missing'],1)
        r=scan(self.record([0]+[1]*4),window=4)
        self.assertEqual(r['counts']['censored'],1)
        r=scan(self.record([0,1,0,2],terminal=LOST),window=4)
        self.assertEqual(r['counts']['censored'],1);self.assertEqual(r['counts']['paired'],0)

    def test_falling_and_cross_page(self):
        wave=[4*(i%2)+3 for i in range(127)]+[2,0,0]
        idx=self.record(wave);r=scan(idx,trigger_rise=False,response_rise=False,window=5)
        self.assertEqual(r['counts']['paired'],1)
        self.assertEqual((r['rows'][0]['page'],r['rows'][0]['response_page'],r['rows'][0]['delay_ticks']),(0,1,1))

    def test_la02_separate(self):
        blocks=[bytes([0]*1023+[1]),bytes([0,2]+[0]*1022)]
        self.path.write_text('\n'.join(map(json.dumps,[{'type':'session','version':'LA02'}]+[dict(type='frame',nominal_period_us=100,samples_hex=b.hex()) for b in blocks]))+'\n')
        r=scan(SessionIndex(self.path),window=4)
        self.assertEqual(r['counts']['censored'],1);self.assertEqual(r['unmatched'],1);self.assertEqual(r['counts']['paired'],0)

    def test_invalid_cancel_mutation(self):
        idx=self.record([0,1,3,0]*100);calls=[]
        for kw in (dict(trigger=1),dict(response=8),dict(window=0),dict(limit=True),dict(trigger_rise=1)):
            with self.assertRaises(ValueError):scan(idx,**kw)
        with self.assertRaises(ScanCancelled):scan(idx,cancelled=lambda:bool(calls),progress=lambda *a:calls.append(a))
        with self.path.open('a') as f:f.write(' ')
        with self.assertRaises(ValueError):scan(idx)
