import io
import json
import struct
import unittest
from analysis_core import Frame, acquire, demo_frame, measure, write_record

class FakePort(io.BytesIO):
    def __init__(self, payload):
        super().__init__(payload)
        self.commands=[]
    def write(self, data):
        self.commands.append(data)
        return len(data)

class LA02Tests(unittest.TestCase):
    def test_acquire(self):
        raw=bytes(range(256))*4
        p=FakePort(struct.pack("<4sHH",b"LA01",1024,100)+raw)
        f=acquire(p)
        self.assertEqual(p.commands,[b"C"])
        self.assertEqual(f.samples,raw)
        self.assertLessEqual(f.start_ns,f.end_ns)
    def test_channel_metrics(self):
        for channel in range(8):
            data=bytes((1<<channel) if i%10>=7 else 0 for i in range(1024))
            m=measure(data,100,channel)
            self.assertEqual(m["frequency_hz"],1000)
            self.assertEqual(m["period_us"],1000)
            self.assertEqual(m["duty_pct"],30)
    def test_static(self):
        for level in (0,255):
            m=measure(bytes([level])*1024,100,0)
            self.assertIsNone(m["frequency_hz"])
            self.assertIsNone(m["duty_pct"])
            self.assertEqual(m["edges"],0)
    def test_window(self):
        self.assertIsNone(measure(bytes([0,1,0,1]),100,0,0,2)["period_us"])
        self.assertEqual(measure(bytes([0,1,0,1]),100,0)["period_us"],200)
    def test_invalid(self):
        for args in [(0,-1,0),(100,8,0),(100,0,2)]:
            with self.assertRaises(ValueError):
                measure(bytes([0,1]),args[0],args[1],args[2])
    def test_record(self):
        f=Frame(120,250,100,b"\x01\xff")
        out=io.StringIO()
        write_record(out,f,2,100)
        row=json.loads(out.getvalue())
        self.assertFalse(row["continuous"])
        self.assertEqual(row["between_requests_ns"],20)
        self.assertEqual(row["samples_hex"],"01ff")
        self.assertEqual(row["sequence"],2)
    def test_initial_record(self):
        out=io.StringIO()
        write_record(out,Frame(0,0,100,b""),0)
        self.assertIsNone(json.loads(out.getvalue())["between_requests_ns"])
    def test_bad_record(self):
        with self.assertRaises(ValueError):
            write_record(io.StringIO(),Frame(10,9,100,b""),0)
    def test_demo(self):
        f=demo_frame()
        self.assertEqual(len(f.samples),1024)
        self.assertEqual(f.period_us,100)
        for b in range(8):
            self.assertEqual(measure(f.samples,100,b)["duty_pct"],50)

if __name__=="__main__":
    unittest.main()
