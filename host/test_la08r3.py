import json
import tempfile
import unittest
from pathlib import Path
from event_core import BASE, CHANGE, STOP, LOST, Event, event_row
from session_index import SessionIndex, strict_json
from protocol_core import spi, i2c
from test_protocol_core import spiwave, i2cwave


def restart_wave():
    # Write address + register, repeated START, read address + NACK data.
    first=i2cwave([(0xA0,True),(0x10,True)],stop=False)
    # ACK high -> SCL low -> SDA released -> SCL high -> repeated START.
    return first+[0]*25+[2]*25+[3]*25+i2cwave([(0xA1,True),(0x69,False)])[25:]


class R3Tests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'trace.jsonl'

    def record(self,states,version='LA04',loss=False):
        # Independent CH8 activity makes page boundaries inside transactions.
        states=[v|((j%2)<<7) for j,v in enumerate(states)]
        events=[Event(BASE,1,states[0])]
        events.extend(Event(CHANGE,j+1,v) for j,v in enumerate(states[1:],1))
        events.append(Event(LOST if loss else STOP,len(states)+1,states[-1]))
        rows=[{'type':'session','version':version,'period_us':100}]
        for j,e in enumerate(events):
            row=event_row(e)
            if version=='LA04':row['sequence']=j
            rows.append(row)
        self.path.write_text('\n'.join(map(json.dumps,rows))+'\n')
        return SessionIndex(self.path)

    def test_spi_cross_page(self):
        for mode in range(4):
            for lsb in (False,True):
                for version in ('LA03','LA04'):
                    with self.subTest(mode=mode,lsb=lsb,version=version):
                        idx=self.record(spiwave(0xA5,mode,lsb),version)
                        self.assertGreater(len(idx.offsets),1)
                        self.assertFalse(spi(idx.page(0),mode=mode,lsb=lsb,miso=3)[0])
                        r,e=spi(idx.window(0,len(idx.offsets)),mode=mode,lsb=lsb,miso=3)
                        self.assertEqual([(x['mosi'],x['miso']) for x in r],[([165],[105])]);self.assertFalse(e)

    def test_i2c_cross_page(self):
        for address in (0xA0,0xA1):
            idx=self.record(i2cwave([(address,True),(0x53,False)]))
            self.assertFalse(i2c(idx.page(0))[0])
            r,e=i2c(idx.window(0,len(idx.offsets)))
            self.assertEqual(len(r),1);self.assertEqual(r[0]['read'],bool(address&1))
            self.assertEqual(r[0]['data'],[(83,False)]);self.assertFalse(e)

    def test_repeated_start(self):
        idx=self.record(restart_wave());r,e=i2c(idx.window(0,len(idx.offsets)))
        self.assertFalse(e);self.assertEqual([(x['address'],x['read'],x['end'],x['data']) for x in r],[(80,False,'restart',[(16,True)]),(80,True,'stop',[(105,False)])])

    def test_lost_no_complete_spi(self):
        idx=self.record(spiwave(0xA5)[:-50],loss=True)
        self.assertEqual(idx.terminal,LOST)
        r,e=spi(idx.window(0,len(idx.offsets)));self.assertFalse(r);self.assertTrue(e)

    def test_lost_no_complete_i2c(self):
        idx=self.record(i2cwave([(0xA0,True)],stop=False),loss=True)
        r,e=i2c(idx.window(0,len(idx.offsets)));self.assertFalse(r);self.assertTrue(e)

    def test_exponent_overflow(self):
        for raw in ('{"x":1e999}','{"x":-1e999}','{"x":[1e999]}'):
            with self.assertRaises(ValueError):strict_json(raw)

    def test_overlong_header(self):
        self.path.write_text(json.dumps({'type':'session','version':'LA04','period_us':100,'note':'x'*65536}))
        with self.assertRaises(ValueError):SessionIndex(self.path)

    def test_overlong_row_retains_prefix(self):
        idx=self.record(spiwave(0x55));old=idx.count
        with self.path.open('a') as f:f.write(' '*65537+'\n')
        idx=SessionIndex(self.path);self.assertEqual(idx.count,old);self.assertIsNone(idx.terminal)
        self.assertIn('line limit',idx.error)

    def test_strict_page_type(self):
        idx=self.record(spiwave(1))
        for i in (True,0.0,'0'):
            with self.assertRaises(ValueError):idx.page(i)

    def test_i2c_unobserved_start(self):
        r,e=i2c([(0,30,0),(30,60,1),(60,90,3)])
        self.assertFalse(r);self.assertTrue(e)

if __name__=='__main__':unittest.main()
