import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from decoder_scan import scan, MAX_SEGMENTS
from decoder_export import export_all
from event_core import BASE, CHANGE, STOP, LOST, Event, event_row
from session_index import SessionIndex
from pulse_search import ScanCancelled
from protocol_core import spi, i2c
from test_protocol_core import spiwave, segments
from test_la08r3 import restart_wave


class ExportTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'trace.jsonl';self.dest=self.path.with_suffix('.csv')

    def record(self, intervals, version='LA04', terminal=STOP):
        events=[Event(BASE if n==0 else CHANGE,a+1,v) for n,(a,b,v) in enumerate(intervals)]
        events.append(Event(terminal,intervals[-1][1]+1,intervals[-1][2]))
        with self.path.open('w') as f:
            f.write(json.dumps(dict(type='session',version=version,period_us=100))+'\n')
            for n,e in enumerate(events):
                row=event_row(e)
                if version=='LA04':row['sequence']=n
                f.write(json.dumps(row)+'\n')
        return SessionIndex(self.path)

    def read(self):
        with self.dest.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

    def clean(self):
        self.assertFalse(list(self.path.parent.glob('.la-decoder-*.partial')))

    def test_full_matches_and_issues(self):
        idx=self.record(segments((spiwave(165)+spiwave(3,half=5))*1100))
        snap=scan(idx,'SPI',(0,1,2,3),limit=3)
        self.assertEqual((snap['matches'],snap['issue_count']),(1100,1100))
        self.assertEqual(export_all(idx,snap,self.dest),(1100,1100))
        rows=self.read();self.assertEqual(len(rows),2200)
        matches=[r for r in rows if r['type']=='transaction'];issues=[r for r in rows if r['type']=='issue']
        self.assertEqual([json.loads(r['decoded_json']) for r in matches[:3]],snap['rows'])
        self.assertEqual([(int(r['page'])-1,int(r['tick']),r['issue']) for r in issues[:3]],snap['issues'])
        for r in rows:
            self.assertEqual((r['export_mode'],r['source_sha256'],r['exported_matches'],r['exported_issues'],r['retained_matches']),('all_matches',snap['source_sha256'],'1100','1100','3'))
        self.clean()

    def test_old_decoder_and_observed_end(self):
        for version in ('LA03','LA04'):
            for mode in range(4):
                for lsb in (False,True):
                    intervals=segments(spiwave(165,mode,lsb));idx=self.record(intervals,version)
                    old,issues=spi(idx.window(0,len(idx.offsets)),mode=mode,lsb=lsb,miso=3)
                    r=scan(idx,'SPI',(0,1,2,3),mode,lsb)
                    self.assertEqual([{k:x[k] for k in old[0]} for x in r['rows']],old);self.assertFalse(issues)
                    row=r['rows'][0];self.assertEqual(row['end_tick'],intervals[-1][0]+1)
                    self.assertEqual(row['duration_us'],(row['end_tick']-row['tick'])*100)
            idx=self.record(segments(restart_wave()),version);old,issues=i2c(idx.window(0,len(idx.offsets)))
            r=scan(idx,'I2C',(0,1));self.assertEqual([{k:x[k] for k in old[0]} for x in r['rows']],old);self.assertFalse(issues)
            self.assertEqual(r['rows'][0]['end_tick'],r['rows'][1]['tick'])
            self.assertEqual(r['rows'][0]['end_page'],r['rows'][1]['page'])

    def test_real_segment_limit_recovery(self):
        self.assertEqual(MAX_SEGMENTS,4096)
        def transaction(extra):
            states=[4,0];data=0
            for bit in range(2040):
                if bit<extra:data^=2;states.append(data)
                states.extend([data|1,data])
            return states+[data|4]
        for extra in (13,14):
            states=transaction(extra)+[4]+[v for _,_,v in segments(spiwave(165))]
            # Merge identical adjacent states; closing interval belongs to the cap.
            intervals=segments(states);intervals=[(a*25,b*25,v) for a,b,v in intervals]
            idx=self.record(intervals);r=scan(idx,'SPI',(0,1,2))
            self.assertEqual(r['matches'],2 if extra==13 else 1)
            self.assertEqual(r['issue_count'],0 if extra==13 else 1)
            self.assertEqual(r['rows'][-1]['mosi'],[165])
            if extra==14:self.assertIn('segment limit',r['issues'][0][2])
            else:self.assertEqual(len(r['rows'][0]['mosi']),255)

    def test_cancel_and_mutation(self):
        idx=self.record(segments(spiwave(165)*20));snap=scan(idx,'SPI',(0,1,2));calls=[]
        with self.assertRaises(ScanCancelled):export_all(idx,snap,self.dest,cancelled=lambda:bool(calls),progress=lambda *p:calls.append(p))
        self.assertFalse(self.dest.exists());self.clean()
        with self.assertRaisesRegex(ValueError,'snapshot'):export_all(idx,dict(snap,matches=99),self.dest)
        self.assertFalse(self.dest.exists());self.clean()
        with self.path.open('a') as f:f.write(' ')
        with self.assertRaises(ValueError):export_all(idx,snap,self.dest)
        self.assertFalse(self.dest.exists());self.clean()

    def test_collision_and_publication_failure(self):
        idx=self.record(segments(spiwave(165)));snap=scan(idx,'SPI',(0,1,2))
        self.dest.write_bytes(b'existing')
        with self.assertRaises(FileExistsError):export_all(idx,snap,self.dest)
        self.assertEqual(self.dest.read_bytes(),b'existing');self.dest.unlink()
        with self.assertRaises(FileExistsError):export_all(idx,snap,self.dest,progress=lambda *p:self.dest.write_bytes(b'race'))
        self.assertEqual(self.dest.read_bytes(),b'race');self.dest.unlink();self.clean()
        with patch('decoder_export.os.link',side_effect=OSError('unsupported')):
            with self.assertRaises(OSError):export_all(idx,snap,self.dest)
        self.assertFalse(self.dest.exists());self.clean()

    def test_empty_and_lost(self):
        idx=self.record(segments(spiwave(165)),terminal=LOST)
        snap=scan(idx,'SPI',(0,1,2),query='byte',value=0)
        self.assertEqual(snap['matches'],0);self.assertEqual(snap['issue_count'],1)
        export_all(idx,snap,self.dest);r=self.read()[0]
        self.assertEqual((r['type'],r['end_tick'],r['terminal']),('issue','',str(LOST)))
        self.dest.unlink();idx=self.record(segments(spiwave(165)));snap=scan(idx,'SPI',(0,1,2),query='byte',value=0)
        export_all(idx,snap,self.dest);self.assertEqual(self.read()[0]['type'],'empty');self.clean()

if __name__=='__main__':unittest.main()
