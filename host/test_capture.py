import csv
import io
import struct
import tempfile
import unittest
from pathlib import Path
from capture import read_frame, export_csv

class FrameTests(unittest.TestCase):
    def frame(self, payload=bytes(range(256))*4):
        return struct.pack("<4sHH", b"LA01", 1024, 100)+payload
    def test_all_values(self):
        self.assertEqual(read_frame(io.BytesIO(self.frame())), (100, bytes(range(256))*4))
    def test_short_header(self):
        with self.assertRaises(TimeoutError):
            read_frame(io.BytesIO(b"LA"))
    def test_short_payload(self):
        with self.assertRaises(TimeoutError):
            read_frame(io.BytesIO(self.frame(b"\x00")))
    def test_bad_magic(self):
        with self.assertRaises(ValueError):
            read_frame(io.BytesIO(b"NOPE"+self.frame()[4:]))
    def test_bad_count(self):
        with self.assertRaises(ValueError):
            read_frame(io.BytesIO(struct.pack("<4sHH", b"LA01", 65535, 100)))
    def test_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"out.csv"
            export_csv(path, 100, bytes([1,128,255]))
            with path.open(newline="") as file:
                rows=list(csv.reader(file))
            self.assertEqual(rows[1], ["0","1","0","0","0","0","0","0","0"])
            self.assertEqual(rows[2], ["100","0","0","0","0","0","0","0","1"])
            self.assertEqual(rows[3], ["200"]+["1"]*8)

if __name__ == "__main__":
    unittest.main()
