import csv
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from event_core import BASE, CHANGE, STOP, LOST, Event, event_row
from session_index import SessionIndex
from pulse_search import search, export_csv, export_summary_csv, ScanCancelled, BIN_LABELS


class StatsTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.path = Path(d.name) / 'trace.jsonl'

    def record(self, durations, terminal=STOP, tail=''):
        events = [Event(BASE, 1, 0), Event(CHANGE, 2, 255)]
        tick, state = 2, 255
        for duration in durations:
            tick += duration
            state ^= 255
            events.append(Event(CHANGE, tick, state))
        events.append(Event(terminal, tick+1, state))
        rows = [{'type':'session','version':'LA04','period_us':100}]
        for i,e in enumerate(events):
            row=event_row(e); row['sequence']=i; rows.append(row)
        self.path.write_text('\n'.join(map(json.dumps, rows))+'\n'+tail)
        return SessionIndex(self.path)

    def test_all_channels_beyond_limit(self):
        r=search(self.record([1,2,3,4]*600),range(1,9),'both',1,1000,limit=3)
        self.assertEqual(r['matches'],19200); self.assertEqual(len(r['hits']),3)
        self.assertEqual(len(r['statistics']),16)
        for g in r['statistics']:
            expected=(100,300,200,240000) if g['level'] else (200,400,300,360000)
            self.assertEqual((g['min_us'],g['max_us'],g['mean_us'],g['sum_us']),expected)
            self.assertEqual(g['count'],1200); self.assertEqual(sum(g['bins']),1200)

    def test_bin_boundaries(self):
        durations=[1,2,5,10,20,50,100,1000,10000,10001]
        r=search(self.record(durations),[1],'both',1,600000000)
        self.assertEqual([sum(g['bins'][i] for g in r['statistics']) for i in range(len(BIN_LABELS))],[1]*10)

    def test_filtered_empty_summary_and_identity(self):
        idx=self.record([1,2,3],tail='{bad')
        r=search(idx,[1,8],'high',999,1000)
        self.assertEqual(r['matches'],0); self.assertEqual(len(r['statistics']),2)
        self.assertEqual(r['source_sha256'],hashlib.sha256(self.path.read_bytes()).hexdigest())
        self.assertEqual(r['source_bytes'],self.path.stat().st_size); self.assertTrue(r['error'])
        for export in (export_csv,export_summary_csv):
            f=io.StringIO(); export(f,r); rows=list(csv.DictReader(io.StringIO(f.getvalue())))
            self.assertTrue(rows)
            for row in rows:
                self.assertEqual(row['filter_channels'],'1;8'); self.assertEqual(row['filter_min_us'],'999')
                self.assertEqual(row['prefix_error'],'1'); self.assertEqual(row['source_sha256'],r['source_sha256'])
                self.assertEqual(row['nominal_period_us'],'100')

    def test_lost_does_not_invent_end(self):
        r=search(self.record([1,2,3],LOST),[1],'both',1,1000)
        self.assertEqual(r['matches'],2); self.assertEqual(sum(g['count'] for g in r['statistics']),2)
        self.assertEqual(r['terminal'],LOST)

    def test_cancel_hash_and_change_between_passes(self):
        idx=self.record([1,2,3]); calls=[]
        def cancel():
            calls.append(1); return len(calls)>1
        with self.assertRaises(ScanCancelled):search(idx,[1],'both',1,1000,cancelled=cancel)
        original=idx.page
        def page(n):
            rows=original(n)
            with self.path.open('ab') as f:f.write(b' ')
            return rows
        idx.page=page
        with self.assertRaisesRegex(ValueError,'Recording changed'):search(idx,[1],'both',1,1000)

    def test_la02_groups_not_joined(self):
        rows=[{'type':'session','version':'LA02'}]
        for data in (bytes([0]*1023+[255]),bytes([0,255,0]+[0]*1021)):
            rows.append({'type':'frame','nominal_period_us':100,'samples_hex':data.hex()})
        self.path.write_text('\n'.join(map(json.dumps,rows))+'\n')
        r=search(SessionIndex(self.path),range(1,9),'high',100,100)
        self.assertEqual(r['matches'],8); self.assertTrue(all(g['count']==1 for g in r['statistics']))
        f=io.StringIO(); export_summary_csv(f,r)
        self.assertTrue(all(x['discontinuous_blocks']=='1' for x in csv.DictReader(io.StringIO(f.getvalue()))))

if __name__=='__main__':unittest.main()
