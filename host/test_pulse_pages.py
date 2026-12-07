import csv
import json
import tempfile
import unittest
from pathlib import Path
from event_core import STOP, LOST
from session_index import SessionIndex
from pulse_search import search, ScanCancelled
from pulse_pages import page_count, result_page
from pulse_export import export_all
import test_pulse_stats


class PageTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.path = Path(d.name) / 'trace.jsonl'

    def record(self, durations, terminal=STOP, tail=''):
        return test_pulse_stats.StatsTests.record(self, durations, terminal, tail)

    def test_all_pages_exact_csv_order(self):
        idx = self.record([1,2,3,4]*600)
        snap = search(idx, range(1,9), 'both', 1, 1000)
        self.assertEqual(snap['matches'], 19200)
        self.assertEqual(page_count(snap), 20)
        dest = self.path.with_suffix('.csv')
        export_all(idx, snap, dest)
        with dest.open(encoding='utf-8-sig', newline='') as f:
            expected = [(int(r['channel']),int(r['level']),int(r['start_page'])-1,int(r['end_page'])-1,int(r['start_tick']),int(r['end_tick']),int(r['nominal_duration_us'])) for r in csv.DictReader(f)]
        for page in [20,1,2,*range(3,20),1]:
            actual = result_page(idx,snap,page)
            self.assertEqual(actual, expected[(page-1)*1000:page*1000])
            self.assertLessEqual(len(actual),1000)
        self.assertEqual(snap['hits'],expected[:1000])

    def test_zero_exact_boundary_and_bad_page(self):
        idx = self.record([1,2]*500)
        snap = search(idx,[1],'both',1,1000)
        self.assertEqual(snap['matches'],1000);self.assertEqual(page_count(snap),1)
        for bad in (0,2,-1,True,1.0,'1'):
            with self.assertRaises(ValueError):result_page(idx,snap,bad)
        empty = search(idx,[1],'both',999,1000)
        self.assertEqual(page_count(empty),1);self.assertEqual(result_page(idx,empty,1),[])

    def test_cancel_progress_and_changed_source(self):
        idx=self.record([1,2]*600);snap=search(idx,[1],'both',1,1000)
        calls=[]
        with self.assertRaises(ScanCancelled):
            result_page(idx,snap,2,cancelled=lambda:bool(calls),progress=lambda *p:calls.append(p))
        self.assertTrue(calls)
        with self.path.open('ab') as f:f.write(b' ')
        with self.assertRaises(ValueError):result_page(idx,snap,2)

    def test_snapshot_mismatch(self):
        idx=self.record([1,2]*600);snap=search(idx,[1],'both',1,1000)
        with self.assertRaisesRegex(ValueError,'snapshot'):result_page(idx,dict(snap,matches=1199),2)
        with self.assertRaisesRegex(ValueError,'snapshot'):result_page(idx,dict(snap,source_sha256='0'*64),2)

    def test_la02_and_lost_prefix(self):
        rows=[{'type':'session','version':'LA02'}]
        for data in (bytes([0]*1023+[255]),bytes([0,255,0]+[0]*1021)):
            rows.append({'type':'frame','nominal_period_us':100,'samples_hex':data.hex()})
        self.path.write_text('\n'.join(map(json.dumps,rows))+'\n')
        idx=SessionIndex(self.path);snap=search(idx,range(1,9),'high',100,100,limit=3)
        self.assertEqual(snap['matches'],8)
        self.assertEqual(result_page(idx,snap,3),[(7,1,1,1,1,2,100),(8,1,1,1,1,2,100)])
        idx=self.record([1,2,3],LOST,tail='{bad');snap=search(idx,[1],'both',1,1000,limit=1)
        self.assertEqual(snap['matches'],2);self.assertTrue(snap['error'])
        self.assertEqual(result_page(idx,snap,2)[0][-1],200)

if __name__=='__main__':unittest.main()
