import csv
import io
import tempfile
import unittest
from pathlib import Path
from decoder_scan import scan, export_csv
from pulse_search import ScanCancelled
from event_core import LOST
from test_protocol_core import spiwave, i2cwave, segments
import test_la08r3 as fixtures


class ScanTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.path = Path(d.name) / 'trace.jsonl'

    def record(self, *args, **kwargs):
        return fixtures.R3Tests.record(self, *args, **kwargs)

    def test_spi_all_modes_and_long_record(self):
        for mode in range(4):
            for lsb in (False, True):
                idx = self.record(spiwave(0xA5, mode, lsb)*10)
                self.assertGreater(len(idx.offsets),32)
                r = scan(idx,'SPI',(0,1,2,3),mode,lsb,'byte',0x69,limit=2)
                self.assertEqual((r['complete'],r['matches'],r['issue_count']),(10,10,0))
                self.assertEqual([x['mosi'] for x in r['rows']],[[165],[165]])
                self.assertGreater(r['rows'][1]['page'],0)

    def test_i2c_restart_address_and_nack(self):
        idx = self.record(fixtures.restart_wave()*4)
        self.assertGreater(len(idx.offsets),32)
        r = scan(idx,'I2C',(0,1),query='address',value=80)
        self.assertEqual((r['complete'],r['matches'],r['issue_count']),(8,8,0))
        self.assertEqual([x['end'] for x in r['rows']],['restart','stop']*4)
        r = scan(idx,'I2C',(0,1),query='nack')
        self.assertEqual(r['matches'],4)
        self.assertTrue(all(x['read'] and x['data']==[(105,False)] for x in r['rows']))

    def test_lost_and_fast(self):
        idx = self.record(spiwave(165)+spiwave(3)[:-50],loss=True)
        r = scan(idx,'SPI',(0,1,2));self.assertEqual(r['matches'],1)
        self.assertEqual(r['terminal'],LOST);self.assertEqual(r['issue_count'],1)
        idx = self.record(spiwave(3,half=5))
        r = scan(idx,'SPI',(0,1,2));self.assertEqual(r['matches'],0);self.assertGreater(r['issue_count'],0)

    def test_overflow_and_recovery(self):
        from unittest.mock import patch
        # Many relevant transitions within one select; reject oversized transaction,
        # then decode a separate normal select without carrying invalid state.
        idx = self.record([4]*25+[0,1]*80+[0]*25+[4]*25+spiwave(165))
        with patch('decoder_scan.MAX_SEGMENTS',64):
            r=scan(idx,'SPI',(0,1,2))
        self.assertEqual(r['matches'],1);self.assertIn('segment limit',r['issues'][0][2])

    def test_cancel_mutation_and_validation(self):
        idx=self.record(spiwave(3)*2);calls=[]
        with self.assertRaises(ScanCancelled):
            scan(idx,'SPI',(0,1,2),cancelled=lambda:bool(calls),progress=lambda *p:calls.append(p))
        for chs,query,value in (((0,0,2),'all',None),((0,1,2),'address',3),((0,1,2),'byte',256)):
            with self.assertRaises(ValueError):scan(idx,'SPI',chs,query=query,value=value)
        with self.path.open('a') as f:f.write(' ')
        with self.assertRaises(ValueError):scan(idx,'SPI',(0,1,2))

    def test_csv_and_la02_separation(self):
        import json
        from session_index import SessionIndex
        wave=spiwave(165)
        # Split a single select at its midpoint: neither block may fabricate a frame.
        blocks=[bytes((x+[0]*1024)[:1024]) for x in (wave[:400],wave[400:])]
        data=[{'type':'session','version':'LA02'}]+[{'type':'frame','nominal_period_us':100,'samples_hex':b.hex()} for b in blocks]
        self.path.write_text('\n'.join(map(json.dumps,data))+'\n')
        r=scan(SessionIndex(self.path),'SPI',(0,1,2))
        self.assertEqual(r['matches'],0);self.assertTrue(r['discontinuous'])
        f=io.StringIO();export_csv(f,r);rows=list(csv.DictReader(io.StringIO(f.getvalue())))
        self.assertTrue(rows);self.assertTrue(all(x['type']=='issue' and x['source_sha256']==r['source_sha256'] for x in rows))

if __name__=='__main__':unittest.main()
