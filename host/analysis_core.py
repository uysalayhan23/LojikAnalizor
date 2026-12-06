"""LA02 analysis and timestamped, discontinuous LA01 capture sessions."""
import json
import time
from dataclasses import dataclass
from capture import read_frame

@dataclass(frozen=True)
class Frame:
    start_ns: int  # Host command timestamp, NOT device sample timestamp.
    end_ns: int    # Host receipt timestamp.
    period_us: int
    samples: bytes

def acquire(port):
    start = time.monotonic_ns()
    if port.write(b"C") != 1:
        raise IOError("Incomplete command")
    period, samples = read_frame(port)
    return Frame(start, time.monotonic_ns(), period, samples)

def measure(samples, period_us, channel, first=0, last=None):
    if not 0 <= channel < 8 or period_us <= 0:
        raise ValueError("Invalid channel or period")
    last = len(samples) if last is None else min(last, len(samples))
    if not 0 <= first < last:
        raise ValueError("Empty measurement window")
    levels = [(x >> channel) & 1 for x in samples[first:last]]
    rises = [i for i in range(1, len(levels)) if levels[i-1] == 0 and levels[i] == 1]
    cycles = [b-a for a,b in zip(rises, rises[1:])]
    result = {"edges": sum(a != b for a,b in zip(levels, levels[1:])),
              "frequency_hz": None, "period_us": None, "duty_pct": None}
    if cycles:
        p = sum(cycles)/len(cycles)*period_us
        result.update(period_us=p, frequency_hz=1e6/p,
                      duty_pct=100*sum(levels[rises[0]:rises[-1]])/(rises[-1]-rises[0]))
    return result

def write_record(file, frame, sequence, previous_end_ns=None):
    if sequence < 0 or frame.end_ns < frame.start_ns:
        raise ValueError("Invalid frame metadata")
    item = {"type":"frame", "sequence":sequence,
            "host_command_ns":frame.start_ns, "host_received_ns":frame.end_ns,
            "nominal_period_us":frame.period_us, "samples_hex":frame.samples.hex(),
            "between_requests_ns":None if previous_end_ns is None else frame.start_ns-previous_end_ns,
            "continuous":False}
    file.write(json.dumps(item, separators=(",",":"))+"\n")
    file.flush()

def demo_frame():
    return Frame(0, 0, 100, bytes(sum(((i//(5*(b+1)))%2)<<b for b in range(8)) for i in range(1024)))
