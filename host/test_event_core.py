import io
import json
import unittest
from event_core import *

class Port(io.BytesIO):
    def write(self, value):
        self.command = value
        return len(value)

class EventTests(unittest.TestCase):
    def test_crc_reference(self):
        self.assertEqual(crc8(b'123456789'), 0xf4)
    def test_all_states(self):
        for kind in range(1,8):
            for state in range(256):
                event=Event(kind,6000000,state)
                self.assertEqual(decode(encode(event)),event)
    def test_bit_errors(self):
        raw=encode(Event(CHANGE,123,129))
        for bit in range(64):
            changed=bytearray(raw);changed[bit//8]^=1<<(bit%8)
            with self.assertRaises(ValueError):decode(changed)
    def test_short_packet(self):
        with self.assertRaises(TimeoutError):read_event(io.BytesIO(b'\xa3'),Validator())
    def test_begin(self):
        p=Port(b'LA03');begin(p,2,7)
        self.assertEqual(p.command,b'E\x02\x07')
    def test_invalid_trigger(self):
        with self.assertRaises(ValueError):begin(Port(b'LA03'),3,0)
    def test_old_firmware(self):
        with self.assertRaises(ValueError):begin(Port(b'LA01'))
    def test_order(self):
        v=Validator();v.accept(Event(BASE,10,0));v.accept(Event(CHANGE,20,1))
        with self.assertRaises(ValueError):v.accept(Event(CHANGE,19,0))
    def test_missing_baseline(self):
        with self.assertRaises(ValueError):Validator().accept(Event(CHANGE,1,1))
    def test_terminal(self):
        v=Validator();v.accept(Event(BASE,1,0));v.accept(Event(STOP,2,0))
        self.assertTrue(v.terminal)
        with self.assertRaises(ValueError):v.accept(Event(CHANGE,3,1))
    def test_timeout(self):
        v=Validator();v.accept(Event(TIMEOUT,100000,1));self.assertTrue(v.terminal)
    def test_state(self):
        v=Validator();v.accept(Event(BASE,1,0))
        with self.assertRaises(ValueError):v.accept(Event(HEART,2,1))
    def test_loss(self):
        events=[Event(BASE,1,0),Event(CHANGE,5,1),Event(LOST,8,0)]
        v=Validator()
        for e in events:v.accept(e)
        self.assertEqual(observed_segments(events),[(1,5,0)])
    def test_incomplete(self):
        header={'type':'session','version':'LA03','period_us':100}
        f=io.StringIO(json.dumps(header)+'\n'+json.dumps(event_row(Event(BASE,1,0)))+'\n')
        events,done=parse_record(f)
        self.assertFalse(done);self.assertEqual(observed_segments(events),[])
    def test_complete(self):
        header={'type':'session','version':'LA03','period_us':100}
        events=[Event(BASE,1,0),Event(CHANGE,2,1),Event(STOP,3,1)]
        f=io.StringIO('\n'.join(json.dumps(x) for x in [header]+[event_row(e) for e in events]))
        self.assertEqual(parse_record(f),(events,True))
        self.assertEqual(observed_segments(events),[(1,2,0),(2,3,1)])

if __name__=='__main__':unittest.main()
