import io,json,tempfile,unittest
from pathlib import Path
from event_core import Event,BASE,CHANGE,HEART,STOP,LOST,event_row
from sequence_core import encode4,decode4,SequenceValidator,SequenceError,record4
from timing_core import metrics,first_delay
from session_index import SessionIndex

class Port(io.BytesIO):
    def write(self,data):
        return len(data)

class LA04Tests(unittest.TestCase):
    def test_packets(self):
        for k in range(1,8):
            for s in range(256):
                e=Event(k,6000000,s)
                self.assertEqual(decode4(encode4(123456,e)),(123456,e))
    def test_crc(self):
        raw=encode4(0,Event(BASE,1,0))
        for i in range(96):
            corrupt=bytearray(raw);corrupt[i//8]^=1<<(i%8)
            with self.assertRaises(ValueError):decode4(corrupt)
    def test_sequence(self):
        v=SequenceValidator();v.accept(0,Event(BASE,1,0))
        for seq in (0,2,99):
            with self.assertRaises(SequenceError):v.accept(seq,Event(CHANGE,2,1))
        v.accept(1,Event(CHANGE,2,1))
        self.assertEqual(v.expected,2)
    def test_record(self):
        events=[Event(BASE,1,0),Event(CHANGE,2,1),Event(STOP,3,1)]
        p=Port(b'LA04'+b''.join(encode4(i,e) for i,e in enumerate(events)))
        f=io.StringIO();self.assertEqual(record4(p,f),STOP)
        self.assertEqual([json.loads(x)['sequence'] for x in f.getvalue().splitlines()[1:]],[0,1,2])
    def test_gap(self):
        with self.assertRaises(ValueError):metrics([(1,3,0),(4,8,1)],0,1,8)
    def test_metrics(self):
        for b in range(8):
            s=[(0,2,0),(2,5,1<<b),(5,12,0),(12,15,1<<b),(15,22,0),(22,25,1<<b)]
            m=metrics(s,b,0,25)
            self.assertEqual(m['period_us'],1000)
            self.assertEqual(m['frequency_hz'],1000)
            self.assertEqual(m['duty_pct'],30)
            self.assertEqual(m['high_us'],[300,300])
            self.assertEqual(m['low_us'],[700,700])
    def test_delay(self):
        s=[(0,2,0),(2,5,1),(5,10,3),(10,12,0)]
        self.assertEqual(first_delay(s,0,1,0,12),300)
        self.assertIsNone(first_delay(s,1,0,0,12))
        self.assertEqual(first_delay(s,0,1,0,12,False),0)
    def session(self,path,events,skip=None):
        with path.open('w') as f:
            f.write(json.dumps({'type':'session','version':'LA04','period_us':100})+'\n')
            for i,e in enumerate(events):
                if i==skip:continue
                r=event_row(e);r['sequence']=i;f.write(json.dumps(r)+'\n')
    def test_large_index(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x';events=[Event(BASE,1,0)]+[Event(CHANGE,i+2,(i+1)%2) for i in range(10000)]+[Event(STOP,10002,0)]
            self.session(p,events);idx=SessionIndex(p)
            self.assertIsNone(idx.error);self.assertEqual(idx.count,10001)
            self.assertEqual(len(idx.offsets),79)
            self.assertEqual(idx.page(78)[-1],(10001,10002,0))
            self.assertEqual(len(idx.page(0)),128)
    def test_lost(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x';self.session(p,[Event(BASE,1,0),Event(CHANGE,2,1),Event(LOST,5,0)])
            idx=SessionIndex(p);self.assertEqual(idx.terminal,LOST);self.assertEqual(idx.page(0),[(1,2,0)])
    def test_missing_packet(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x';self.session(p,[Event(BASE,1,0),Event(CHANGE,2,1),Event(CHANGE,3,0),Event(STOP,4,0)],2)
            idx=SessionIndex(p);self.assertIsNotNone(idx.error);self.assertIsNone(idx.terminal);self.assertEqual(idx.page(0),[(1,2,0)])
    def test_la02(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x';p.write_text(json.dumps({'type':'session','version':'LA02'})+'\n'+json.dumps({'type':'frame','nominal_period_us':100,'samples_hex':'00'*1024})+'\n')
            idx=SessionIndex(p);self.assertEqual(len(idx.page(0)),1024)
    def test_changed_file(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x';self.session(p,[Event(BASE,1,0),Event(CHANGE,2,1),Event(STOP,3,1)])
            idx=SessionIndex(p)
            with p.open('a') as f:f.write('\n')
            with self.assertRaisesRegex(ValueError,'Recording changed'):idx.page(0)
    def test_partial(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x';self.session(p,[Event(BASE,1,0),Event(CHANGE,2,1)])
            idx=SessionIndex(p);self.assertIsNone(idx.terminal);self.assertEqual(idx.count,1)

if __name__=='__main__':unittest.main()
