import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uart_scan import scan
from uart_report import export_all,result_pages,page_count
from pulse_search import ScanCancelled
from test_protocol_core import serial,segments
import test_decoder_export as fixtures


class ReportTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'trace.jsonl';self.dest=self.path.with_suffix('.csv')

    def record(self,wave):
        return fixtures.ExportTests.record(self,segments(wave))

    def test_full_report_and_pages(self):
        bad=serial([0]);bad[200:220]=[0]*20
        idx=self.record((serial([65])+bad)*1002);snap=scan(idx,0,500)
        self.assertEqual((snap['matches'],snap['issue_count']),(1002,1002))
        self.assertEqual(export_all(idx,snap,self.dest),(1002,1002))
        with self.dest.open(encoding='utf-8-sig') as f:all_rows=list(csv.DictReader(f))
        frames=[r for r in all_rows if r['type']=='frame'];warnings=[r for r in all_rows if r['type']=='issue']
        self.assertEqual(len(all_rows),2004)
        for rp,ip in ((2,1),(1,2),(2,2),(1,1)):
            rows,issues=result_pages(idx,snap,rp,ip)
            self.assertEqual(rows,[dict(page=int(r['page'])-1,tick=int(r['start_tick']),byte=int(r['byte_decimal']),stop_page=int(r['stop_sample_page'])-1,stop_tick=int(r['stop_sample_tick'])) for r in frames[(rp-1)*1000:rp*1000]])
            self.assertEqual(issues,[(int(r['page'])-1,int(r['start_tick']),r['issue']) for r in warnings[(ip-1)*1000:ip*1000]])
        self.assertTrue(all(not r['stop_sample_tick'] for r in warnings))
        self.assertTrue(all(r['source_sha256']==snap['source_sha256'] for r in all_rows))

    def test_empty_and_bounds(self):
        idx=self.record(serial([65]));snap=scan(idx,0,500,0)
        self.assertEqual(result_pages(idx,snap,1,1),([],[]));self.assertEqual(page_count(snap,'rows'),1)
        for p in (0,2,True,1.0):
            with self.assertRaises(ValueError):result_pages(idx,snap,p,1)
        self.assertEqual(export_all(idx,snap,self.dest),(0,0))
        with self.dest.open(encoding='utf-8-sig') as f:self.assertEqual(next(csv.DictReader(f))['type'],'empty')

    def test_cancel_mutation_and_mismatch(self):
        idx=self.record(serial([65]*100));snap=scan(idx,0,500,limit=3);calls=[]
        with self.assertRaises(ScanCancelled):export_all(idx,snap,self.dest,cancelled=lambda:bool(calls),progress=lambda *p:calls.append(p))
        with self.assertRaises(ValueError):result_pages(idx,dict(snap,matches=101),2,1)
        with self.assertRaises(ValueError):export_all(idx,dict(snap,source_sha256='0'*64),self.dest)
        with self.path.open('a') as f:f.write(' ')
        with self.assertRaises(ValueError):result_pages(idx,snap,2,1)
        self.assertFalse(self.dest.exists());self.assertFalse(list(self.dest.parent.glob('.la-uart-*.partial')))

    def test_collision_and_link_failure(self):
        idx=self.record(serial([65]));snap=scan(idx,0,500)
        self.dest.write_bytes(b'original')
        with self.assertRaises(FileExistsError):export_all(idx,snap,self.dest)
        self.assertEqual(self.dest.read_bytes(),b'original');self.dest.unlink()
        with self.assertRaises(FileExistsError):export_all(idx,snap,self.dest,progress=lambda *p:self.dest.write_bytes(b'race'))
        self.assertEqual(self.dest.read_bytes(),b'race');self.dest.unlink()
        with patch('uart_report.os.link',side_effect=OSError('unsupported')):
            with self.assertRaises(OSError):export_all(idx,snap,self.dest)
        self.assertFalse(self.dest.exists());self.assertFalse(list(self.dest.parent.glob('.la-uart-*.partial')))
