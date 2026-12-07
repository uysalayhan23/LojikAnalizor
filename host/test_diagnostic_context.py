import json
import tempfile
import unittest
from pathlib import Path
from diagnostic_context import inspect
from pulse_search import fingerprint,ScanCancelled
from event_core import LOST
from session_index import SessionIndex
from test_protocol_core import segments
import test_decoder_export as fixtures

class ContextTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'trace.jsonl'

    def check(self,idx,page,tick,radius):
        return inspect(idx,page,tick,radius,fingerprint(idx,lambda:False))

    def test_eight_channel_cross_page(self):
        # At tick129 the page changes; transitions at 129 and 130 are observed.
        states=[i%2 for i in range(128)]+[2,3,7,0]+[0]*10
        idx=fixtures.ExportTests.record(self,segments(states))
        r=self.check(idx,1,129,3)
        self.assertEqual((r['lo'],r['hi']),(126,133))
        a,b,c,*rest=r['rows']
        self.assertEqual((a['level'],a['before'],a['after']),(0,(-1,'rising'),(0,'falling')))
        self.assertEqual((b['level'],b['rising'],b['falling'],b['after']),(1,1,1,(0,'rising')))
        self.assertEqual(c['after'],(2,'rising'))
        self.assertTrue(all(x['level']==0 and x['before'] is None and x['after'] is None for x in rest))

    def test_la02_no_crossing(self):
        blocks=[bytes([0]*1024),bytes([255]*1024)]
        self.path.write_text('\n'.join(map(json.dumps,[{'type':'session','version':'LA02'}]+[dict(type='frame',nominal_period_us=100,samples_hex=b.hex()) for b in blocks]))+'\n')
        idx=SessionIndex(self.path);r=self.check(idx,1,0,50)
        self.assertTrue(r['clipped_before']);self.assertTrue(r['local'])
        self.assertTrue(all(x['level']==1 and x['rising']==x['falling']==0 for x in r['rows']))

    def test_lost_clips_and_unobserved_rejected(self):
        idx=fixtures.ExportTests.record(self,segments([0]*10+[1]*10+[0]*10),terminal=LOST)
        r=self.check(idx,0,15,100)
        self.assertEqual((r['lo'],r['hi']),(1,21));self.assertTrue(r['clipped_after'])
        with self.assertRaises(ValueError):self.check(idx,0,21,100)

    def test_hash_cancel_and_invalid(self):
        idx=fixtures.ExportTests.record(self,segments([0]*10+[1]*10));sha=fingerprint(idx,lambda:False)
        with self.assertRaises(ScanCancelled):inspect(idx,0,5,5,sha,lambda:True)
        for p,t,r in ((-1,5,1),(0,5,0),(0,5,10001),(0,True,5)):
            with self.assertRaises(ValueError):inspect(idx,p,t,r,sha)
        with self.assertRaises(ValueError):inspect(idx,0,5,5,'0'*64)
        with self.path.open('a') as f:f.write(' ')
        with self.assertRaises(ValueError):inspect(idx,0,5,5,sha)
