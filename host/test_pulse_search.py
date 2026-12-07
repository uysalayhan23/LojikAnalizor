import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
from event_core import BASE, CHANGE, HEART, STOP, LOST, Event, event_row
from session_index import SessionIndex
from pulse_search import search, export_csv, ScanCancelled


class PulseTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'trace.jsonl'

    def event_record(self, events, version='LA04', tail=''):
        rows=[{'type':'session','version':version,'period_us':100}]
        for i,e in enumerate(events):
            row=event_row(e)
            if version=='LA04':row['sequence']=i
            rows.append(row)
        self.path.write_text('\n'.join(map(json.dumps,rows))+'\n'+tail)
        return SessionIndex(self.path)

    def test_cross_page_all_channels(self):
        for version in ('LA03','LA04'):
            idx=self.event_record([Event(BASE,1,0),Event(CHANGE,2,255)]+[Event(HEART,t,255) for t in range(3,140)]+[Event(CHANGE,140,0),Event(STOP,141,0)],version)
            r=search(idx,range(1,9),'high',13800,13800)
            self.assertEqual(r['matches'],8)
            self.assertEqual(r['hits'],[(ch,1,0,1,2,140,13800) for ch in range(1,9)])

    def test_no_boundary_extrapolation(self):
        for terminal in (STOP,LOST):
            idx=self.event_record([Event(BASE,1,1),Event(CHANGE,2,0),Event(CHANGE,5,1),Event(terminal,9,1)])
            r=search(idx,[1],'both',1,1000)
            # LOST provides no interval beginning at the last change; its edge is unobserved.
            self.assertEqual(r['matches'],0 if terminal==LOST else 1)
            self.assertEqual(r['terminal'],terminal)

    def test_corrupt_prefix(self):
        idx=self.event_record([Event(BASE,1,0),Event(CHANGE,2,1),Event(CHANGE,4,0),Event(HEART,5,0)],tail='{bad')
        r=search(idx,[1],'high',200,200)
        self.assertEqual(r['matches'],1);self.assertIsNone(r['terminal']);self.assertTrue(r['error'])

    def test_la02_separate(self):
        rows=[{'type':'session','version':'LA02'}]
        for samples in (bytes([0]*1023+[1]),bytes([0,1,0]+[0]*1021)):
            rows.append({'type':'frame','nominal_period_us':100,'samples_hex':samples.hex()})
        self.path.write_text('\n'.join(map(json.dumps,rows))+'\n')
        r=search(SessionIndex(self.path),[1],'high',100,100)
        self.assertEqual(r['hits'],[(1,1,1,1,1,2,100)])

    def test_limit_and_export(self):
        idx=self.event_record([Event(BASE,1,0)]+[Event(CHANGE,t,(t+1)%2) for t in range(2,2505)]+[Event(STOP,2505,1)])
        r=search(idx,[1],'both',100,100)
        self.assertEqual(r['matches'],2502);self.assertEqual(len(r['hits']),1000);self.assertTrue(r['truncated'])
        f=io.StringIO();export_csv(f,r);rows=list(csv.DictReader(io.StringIO(f.getvalue())))
        self.assertEqual(len(rows),1000);self.assertEqual(rows[-1]['matches_total'],'2502');self.assertEqual(rows[-1]['retained'],'1000')

    def test_invalid_cancel_changed(self):
        idx=self.event_record([Event(BASE,1,0),Event(STOP,2,0)])
        for args in (([True],'high',1,100),([1,1],'high',1,100),([1],'bad',1,100),([1],'low',200,100),([1],'low',True,100)):
            with self.assertRaises(ValueError):search(idx,*args)
        with self.assertRaises(ScanCancelled):search(idx,[1],'both',1,100,cancelled=lambda:True)
        self.path.write_text('changed')
        with self.assertRaises(ValueError):search(idx,[1],'both',1,100)

    def test_empty_export(self):
        idx=self.event_record([Event(BASE,1,0),Event(STOP,2,0)])
        r=search(idx,[1],'high',1,100);f=io.StringIO();export_csv(f,r)
        row=next(csv.DictReader(io.StringIO(f.getvalue())))
        self.assertEqual(row['matches_total'],'0');self.assertEqual(row['channel'],'')

if __name__=='__main__':unittest.main()
