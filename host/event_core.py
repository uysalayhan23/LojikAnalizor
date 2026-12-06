"""LA03 device tick event protocol; never reconstruct unobserved intervals."""
from dataclasses import dataclass
import struct
import json
from capture import read_exact

BASE, CHANGE, HEART, STOP, LOST, TIMEOUT, LIMIT = range(1, 8)
TERMINALS = {STOP, LOST, TIMEOUT, LIMIT}
PERIOD_US = 100
MAX_TICK = 6_000_000

def crc8(data):
    crc = 0
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = ((crc << 1) ^ (7 if crc & 128 else 0)) & 255
    return crc

@dataclass(frozen=True)
class Event:
    kind: int
    tick: int
    state: int

def encode(event):
    raw = struct.pack("<BBIB", 0xA3, event.kind, event.tick, event.state)
    return raw + bytes([crc8(raw)])

def decode(raw):
    if len(raw) != 8 or raw[0] != 0xA3 or crc8(raw[:7]) != raw[7]:
        raise ValueError("Invalid LA03 packet or CRC")
    _, kind, tick, state = struct.unpack("<BBIB", raw[:7])
    if kind not in range(1, 8) or tick > MAX_TICK:
        raise ValueError("Invalid LA03 event")
    return Event(kind, tick, state)

class Validator:
    def __init__(self):
        self.last = None
        self.terminal = False
        self.baseline = False
    def accept(self, event):
        if self.terminal:
            raise ValueError("Event after terminal")
        if self.last and (event.tick < self.last.tick or
                          (event.tick == self.last.tick and event.kind not in TERMINALS)):
            raise ValueError("Non-increasing event tick")
        if event.kind == BASE:
            if self.baseline or event.tick == 0:
                raise ValueError("Invalid baseline")
            self.baseline = True
        elif event.kind in (CHANGE, HEART):
            if not self.baseline:
                raise ValueError("Missing baseline")
            if (event.kind == CHANGE) == (event.state == self.last.state):
                raise ValueError("Invalid state transition")
        elif event.kind in TERMINALS:
            if event.kind == TIMEOUT and self.baseline:
                raise ValueError("Unexpected trigger timeout")
            if event.kind == LOST and not self.baseline:
                raise ValueError("Loss before baseline")
            if self.baseline and event.kind != LOST and event.state != self.last.state:
                raise ValueError("Unreported state transition")
            self.terminal = True
        else:
            raise ValueError("Unknown event")
        self.last = event
        return event

def begin(port, mode=0, channel=0):
    if mode not in (0,1,2) or not 0 <= channel < 8:
        raise ValueError("Invalid trigger")
    if port.write(bytes([ord("E"),mode,channel])) != 3:
        raise IOError("Incomplete command")
    if read_exact(port,4) != b"LA03":
        raise ValueError("LA03 firmware required")

def read_event(port, validator):
    return validator.accept(decode(read_exact(port,8)))

def event_row(event):
    return {"type":"event","kind":event.kind,"device_tick":event.tick,
            "nominal_time_us":event.tick*PERIOD_US,"state":event.state}

def parse_record(file):
    validator=Validator()
    header=json.loads(next(file))
    if header.get("type")!="session" or header.get("version")!="LA03" or header.get("period_us")!=PERIOD_US:
        raise ValueError("Invalid session")
    events=[]
    for line in file:
        row=json.loads(line)
        if row.get("type")!="event":
            raise ValueError("Invalid row")
        event=Event(row["kind"],row["device_tick"],row["state"])
        if any(type(v) is not int for v in (event.kind,event.tick,event.state)) or not 0<=event.tick<=MAX_TICK or not 0<=event.state<=255:
            raise ValueError("Invalid event fields")
        events.append(validator.accept(event))
    return events,validator.terminal

def observed_segments(events):
    """Half-open tick intervals; never extrapolate after a terminal or missing end."""
    return [(a.tick,b.tick,a.state) for a,b in zip(events,events[1:])
            if a.kind in (BASE,CHANGE,HEART) and b.tick>a.tick and b.kind!=LOST]
