import csv
import json
import tempfile
import unittest
from pathlib import Path
from decoder_scan import scan
from decoder_export import export_all
from decoder_pages import page_count, result_pages
from pulse_search import ScanCancelled
from test_protocol_core import spiwave, segments
from event_core import LOST
from session_index import SessionIndex
import test_decoder_export as fixtures


class PagesTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'trace.jsonl';self.dest=self.path.with_suffix('.csv')

    def record(self, wave, **kwargs):
        return fixtures.ExportTests.record(self,segments(wave),**kwargs)

    def test_full_csv_order_independent_pages(self):
        idx=self.record((spiwave(165)+spiwave(3,half=5))*1100+spiwave(66)*5)
        snap=scan(idx,'SPI',(0,1,2,3));self.assertEqual((snap['matches'],snap['issue_count']),(1105,1100))
        export_all(idx,snap,self.dest)
        with self.dest.open(encoding='utf-8-sig',newline='') as f:records=list(csv.DictReader(f))
        rows=[json.loads(r['decoded_json']) for r in records if r['type']=='transaction']
        issues=[(int(r['page'])-1,int(r['tick']),r['issue']) for r in records if r['type']=='issue']
        for rp,ip in ((2,1),(1,2),(2,2),(1,1)):
            a,b=result_pages(idx,snap,rp,ip)
            self.assertEqual(a,rows[(rp-1)*1000:rp*1000]);self.assertEqual(b,issues[(ip-1)*1000:ip*1000])
        self.assertEqual(snap['rows'],rows[:1000]);self.assertEqual(snap['issues'],issues[:1000])

    def test_empty_and_invalid(self):
        idx=self.record(spiwave(165)*3);snap=scan(idx,'SPI',(0,1,2),limit=3)
        self.assertEqual(page_count(snap,'rows'),1);self.assertEqual(page_count(snap,'issues'),1)
        self.assertEqual(result_pages(idx,snap,1,1),(snap['rows'],[]))
        for bad in (0,2,True,1.0,'1'):
            with self.assertRaises(ValueError):result_pages(idx,snap,bad,1)
            with self.assertRaises(ValueError):result_pages(idx,snap,1,bad)
        empty=scan(idx,'SPI',(0,1,2),query='byte',value=0)
        self.assertEqual(result_pages(idx,empty,1,1),([],[]))

    def test_cancel_mismatch_source(self):
        idx=self.record(spiwave(165)*20);snap=scan(idx,'SPI',(0,1,2),limit=2);calls=[]
        with self.assertRaises(ScanCancelled):result_pages(idx,snap,2,1,cancelled=lambda:bool(calls),progress=lambda *p:calls.append(p))
        with self.assertRaisesRegex(ValueError,'snapshot'):result_pages(idx,dict(snap,matches=21),2,1)
        with self.assertRaisesRegex(ValueError,'snapshot'):result_pages(idx,dict(snap,source_sha256='0'*64),2,1)
        with self.path.open('a') as f:f.write(' ')
        with self.assertRaises(ValueError):result_pages(idx,snap,2,1)

    def test_i2c_restarts_and_filter(self):
        from test_la08r3 import restart_wave
        for version in ('LA03','LA04'):
            idx=self.record(restart_wave()*4,version=version);snap=scan(idx,'I2C',(0,1),query='nack',limit=2)
            self.assertEqual(snap['matches'],4)
            rows,issues=result_pages(idx,snap,2,1);self.assertFalse(issues)
            self.assertTrue(all(r['data']==[(105,False)] and r['end']=='stop' and r['end_tick']>r['tick'] for r in rows))

    def test_lost_and_la02(self):
        idx=self.record(spiwave(165)*2,terminal=LOST);snap=scan(idx,'SPI',(0,1,2),limit=1)
        self.assertEqual(snap['terminal'],LOST);self.assertEqual(snap['matches'],1)
        self.assertEqual(result_pages(idx,snap,1,1),(snap['rows'],snap['issues']))
        wave=spiwave(165);blocks=[bytes((x+[0]*1024)[:1024]) for x in (wave[:400],wave[400:])]
        records=[{'type':'session','version':'LA02'}]+[{'type':'frame','nominal_period_us':100,'samples_hex':b.hex()} for b in blocks]
        self.path.write_text('\n'.join(map(json.dumps,records))+'\n')
        idx=SessionIndex(self.path);snap=scan(idx,'SPI',(0,1,2),limit=1)
        self.assertEqual(snap['matches'],0);self.assertTrue(snap['discontinuous'])
        rows,issues=result_pages(idx,snap,1,page_count(snap,'issues'));self.assertFalse(rows);self.assertTrue(issues)

if __name__=='__main__':unittest.main()
