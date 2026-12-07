import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from event_core import BASE, CHANGE, HEART, STOP, LOST, Event, event_row
from session_index import SessionIndex
from signal_order import scan
from pulse_search import ScanCancelled
from test_signal_order import STEPS


class RecordOrderTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'record.jsonl'

    def record(self,states,version='LA04',terminal=STOP,suffix=''):
        events=[Event(BASE,1,states[0])]
        for i,state in enumerate(states[1:],2):
            events.append(Event(CHANGE if state!=events[-1].state else HEART,i,state))
        events.append(Event(terminal,len(states)+1,states[-1]))
        rows=[dict(type='session',version=version,period_us=100)]
        for i,event in enumerate(events):
            row=event_row(event)
            if version=='LA04':row['sequence']=i
            rows.append(row)
        self.path.write_text('\n'.join(map(json.dumps,rows))+'\n'+suffix)
        return SessionIndex(self.path)

    def test_both_versions_cross_page(self):
        for version in ('LA03','LA04'):
            idx=self.record([0]*127+[1,1,3,7,0],version)
            r=scan(idx,STEPS)
            self.assertEqual(r['counts']['passed'],1)
            self.assertEqual(r['rows'][0]['observed'],((0,128,1,True),(1,130,2,True),(1,131,3,True)))
            self.assertEqual(r['source_sha256'],hashlib.sha256(self.path.read_bytes()).hexdigest())
            for page,tick,ch,rise in r['rows'][0]['observed']:
                self.assertTrue(any(a<=tick<b and bool(s&(1<<(ch-1)))==rise for a,b,s in idx.page(page)))

    def test_lost_and_invalid_prefix(self):
        r=scan(self.record([0,1,3,7],terminal=LOST),STEPS)
        self.assertEqual(r['counts']['passed'],0)
        self.assertEqual(r['counts']['censored'],1)
        self.assertEqual(r['observed_terminal'],LOST)
        r=scan(self.record([0,1,3,7],suffix='{bad'),STEPS)
        self.assertEqual(r['counts']['passed'],1)
        self.assertTrue(r['prefix_error']);self.assertIsNone(r['terminal'])

    def test_la02_no_join(self):
        blocks=[bytes([0]*1023+[1]),bytes([1,3,7]+[0]*1021)]
        self.path.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA02')]+[dict(type='frame',nominal_period_us=100,samples_hex=b.hex()) for b in blocks]))+'\n')
        r=scan(SessionIndex(self.path),STEPS)
        self.assertEqual(r['counts']['censored'],1);self.assertEqual(r['counts']['passed'],0)

    def test_mutation_and_cancel(self):
        idx=self.record([0,1,3,7])
        with self.assertRaises(ScanCancelled):scan(idx,STEPS,cancelled=lambda:True)
        def mutate(*args):
            with self.path.open('a') as f:f.write(' ')
        with self.assertRaises(ValueError):scan(idx,STEPS,progress=mutate)
