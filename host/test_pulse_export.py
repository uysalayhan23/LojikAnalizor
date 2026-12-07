import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from event_core import BASE, CHANGE, STOP, LOST
import test_pulse_stats
from pulse_search import search, ScanCancelled
from pulse_export import export_all


class ExportTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'input.jsonl';self.dest=self.path.with_name('out.csv')

    def record(self, durations, terminal=STOP, tail=''):
        return test_pulse_stats.StatsTests.record(self,durations,terminal,tail)

    def read(self):
        with self.dest.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

    def clean(self):
        self.assertFalse(list(self.path.parent.glob('.la-pulse-*.partial')))

    def test_all_rows_and_order(self):
        idx=self.record([1,2,3,4]*600)
        snap=search(idx,range(1,9),'both',1,1000,limit=3)
        progress=[]
        self.assertEqual(export_all(idx,snap,self.dest,progress=lambda *p:progress.append(p)),19200)
        rows=self.read();self.assertEqual(len(rows),19200)
        self.assertEqual([(int(r['channel']),int(r['level']),int(r['start_page'])-1,int(r['end_page'])-1,int(r['start_tick']),int(r['end_tick']),int(r['nominal_duration_us'])) for r in rows[:3]],snap['hits'])
        for r in rows:
            self.assertEqual((r['matches_total'],r['retained'],r['truncated'],r['source_sha256'],r['export_mode']),('19200','19200','0',snap['source_sha256'],'all_matches'))
        self.assertEqual(progress[-1],(snap['pages'],snap['pages'],19200));self.clean()

    def test_empty_and_lost(self):
        idx=self.record([1,2,3],LOST)
        snap=search(idx,[1],'both',999,1000)
        self.assertEqual(export_all(idx,snap,self.dest),0)
        r=self.read()[0];self.assertEqual((r['channel'],r['matches_total'],r['terminal']),('','0',str(LOST)));self.clean()

    def test_cancel_midstream(self):
        idx=self.record([1,2]*500);snap=search(idx,[1],'both',1,1000)
        stop=[]
        with self.assertRaises(ScanCancelled):export_all(idx,snap,self.dest,cancelled=lambda:bool(stop),progress=lambda *p:stop.append(p))
        self.assertFalse(self.dest.exists());self.clean()

    def test_source_change_and_snapshot_mismatch(self):
        idx=self.record([1,2,3]);snap=search(idx,[1],'both',1,1000)
        with self.assertRaisesRegex(ValueError,'snapshot'):export_all(idx,dict(snap,matches=99),self.dest)
        self.assertFalse(self.dest.exists());self.clean()
        with self.path.open('ab') as f:f.write(b' ')
        with self.assertRaises(ValueError):export_all(idx,snap,self.dest)
        self.assertFalse(self.dest.exists());self.clean()

    def test_existing_and_racing_destination(self):
        idx=self.record([1,2,3]);snap=search(idx,[1],'both',1,1000)
        self.dest.write_bytes(b'original')
        with self.assertRaises(FileExistsError):export_all(idx,snap,self.dest)
        self.assertEqual(self.dest.read_bytes(),b'original');self.dest.unlink()
        def race(*p):self.dest.write_bytes(b'racer')
        with self.assertRaises(FileExistsError):export_all(idx,snap,self.dest,progress=race)
        self.assertEqual(self.dest.read_bytes(),b'racer');self.clean()

    def test_publish_error(self):
        idx=self.record([1,2,3]);snap=search(idx,[1],'both',1,1000)
        with patch('pulse_export.os.link',side_effect=OSError('unsupported')):
            with self.assertRaises(OSError):export_all(idx,snap,self.dest)
        self.assertFalse(self.dest.exists());self.clean()

if __name__=='__main__':unittest.main()
