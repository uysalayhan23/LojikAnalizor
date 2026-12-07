import json
import math
import tempfile
import unittest
from pathlib import Path
from protocol_core import uart
from uart_scan import scan
from pulse_search import ScanCancelled
from session_index import SessionIndex
from event_core import LOST
from test_protocol_core import serial, segments
import test_decoder_export as fixtures


def wave(values, baud):
    bits = [1]+[b for v in values for b in [0]+[(v>>i)&1 for i in range(8)]+[1]]+[1]
    return [bits[min(len(bits)-1,int(t*baud/10000))] for t in range(math.ceil(len(bits)*10000/baud))]


class UARTScanTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'trace.jsonl'

    def record(self, states, **kw):
        return fixtures.ExportTests.record(self,segments(states),**kw)

    def compare(self, idx, ch=0, baud=500):
        old,issues=uart([s for p in range(len(idx.offsets)) for s in idx.page(p)],ch,baud)
        r=scan(idx,ch,baud)
        self.assertEqual([{k:x[k] for k in ('tick','byte')} for x in r['rows']],old)
        self.assertEqual([(t,msg) for p,t,msg in r['issues']],issues)
        for row in r['rows']:
            self.assertTrue(any(a<=row['stop_tick']<b and (v>>ch)&1 for a,b,v in idx.page(row['stop_page'])))
        return r

    def test_all_bytes_versions_and_channels(self):
        for version in ('LA03','LA04'):
            for baud in (300,500,600):
                idx=self.record([s<<7 for s in wave(range(256),baud)],version=version)
                r=self.compare(idx,7,baud)
                self.assertEqual([x['byte'] for x in r['rows']],list(range(256)))

    def test_long_cross_page_and_filter(self):
        idx=self.record(serial([85,170]*600))
        self.assertGreater(len(idx.offsets),32)
        r=scan(idx,0,500,170,limit=3)
        self.assertEqual((r['complete'],r['matches'],len(r['rows'])),(1200,600,3))
        r=scan(idx,0,500,85,limit=1000)
        self.assertTrue(any(x['page']!=x['stop_page'] for x in r['rows']))
        self.assertTrue(all(x['byte']==85 for x in r['rows']))

    def test_framing_truncated_lost(self):
        bad=serial([0]);bad[200:220]=[0]*20
        r=self.compare(self.record(bad+serial([42])),baud=500)
        self.assertEqual(r['issue_count'],1);self.assertEqual(r['rows'][0]['byte'],42)
        r=self.compare(self.record(serial([42])[:100]),baud=500)
        self.assertEqual((r['matches'],r['issue_count']),(0,1))
        r=self.compare(self.record(serial([42])[:100],terminal=LOST),baud=500)
        self.assertEqual(r['terminal'],LOST);self.assertEqual(r['matches'],0)

    def test_la02_independent_blocks(self):
        s=serial([165]);blocks=[bytes([1]*924+s[:100]),bytes((s[100:]+[1]*1024)[:1024])]
        self.path.write_text('\n'.join(map(json.dumps,[{'type':'session','version':'LA02'}]+[dict(type='frame',nominal_period_us=100,samples_hex=b.hex()) for b in blocks]))+'\n')
        idx=SessionIndex(self.path);r=scan(idx,0,500)
        expected=[uart(idx.page(p),0,500) for p in range(2)]
        self.assertEqual(r['matches'],sum(len(x[0]) for x in expected));self.assertTrue(r['discontinuous'])
        self.assertNotIn(165,[x['byte'] for x in r['rows']])

    def test_validation_cancel_and_mutation(self):
        idx=self.record(serial([85]*20));calls=[]
        for kw in (dict(baud=9600),dict(baud=True),dict(ch=8),dict(value=256),dict(limit=0)):
            with self.assertRaises(ValueError):scan(idx,**kw)
        with self.assertRaises(ScanCancelled):scan(idx,cancelled=lambda:bool(calls),progress=lambda *p:calls.append(p))
        with self.path.open('a') as f:f.write(' ')
        with self.assertRaises(ValueError):scan(idx)

if __name__=='__main__':unittest.main()
