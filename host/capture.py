"""LA01 capture and CSV export. Python 3; pip install pyserial for hardware."""
import argparse
import csv
import struct

def read_exact(port, n):
    data = bytearray()
    while len(data) < n:
        chunk = port.read(n - len(data))
        if not chunk:
            raise TimeoutError("Incomplete LA01 frame")
        data.extend(chunk)
    return bytes(data)

def read_frame(port):
    magic, count, period = struct.unpack("<4sHH", read_exact(port, 8))
    if (magic, count, period) != (b"LA01", 1024, 100):
        raise ValueError("Unsupported LA01 frame")
    return period, read_exact(port, count)

def export_csv(path, period, samples):
    with open(path, "w", newline="", encoding="utf-8") as file:
        out = csv.writer(file)
        out.writerow(["time_us"] + [f"CH{i}" for i in range(1, 9)])
        for i, value in enumerate(samples):
            out.writerow([i*period] + [(value >> b) & 1 for b in range(8)])

def main():
    import serial
    import time
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", help="COM port, e.g. COM3")
    parser.add_argument("--output", default="capture.csv")
    args = parser.parse_args()
    with serial.Serial(args.port, 115200, timeout=2) as port:
        time.sleep(2)
        port.reset_input_buffer()
        port.write(b"C")
        period, samples = read_frame(port)
    export_csv(args.output, period, samples)
    print(f"{len(samples)} samples, {period} us -> {args.output}")

if __name__ == "__main__":
    main()
