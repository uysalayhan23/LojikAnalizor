"""LA04 sequence checked wire and JSONL protocol. LA03 validators are reused."""
import struct
import json
from event_core import Event, Validator, crc8, MAX_TICK, PERIOD_US, event_row
from capture import read_exact

class SequenceError(ValueError):
    pass

def encode4(sequence,event):
    raw=struct.pack("<BBIBI",0xA4,event.kind,event.tick,event.state,sequence)
    return raw+bytes([crc8(raw)])

def decode4(raw):
    if len(raw)!=12 or raw[0]!=0xA4 or crc8(raw[:11])!=raw[11]:
        raise ValueError("Invalid LA04 packet/CRC")
    _,kind,tick,state,sequence=struct.unpack("<BBIBI",raw[:11])
    if not 1<=kind<=7 or tick>MAX_TICK:
        raise ValueError("Invalid LA04 event")
    return sequence,Event(kind,tick,state)

class SequenceValidator:
    def __init__(self):
        self.expected=0
        self.events=Validator()
    def accept(self,sequence,event):
        if type(sequence) is not int or sequence!=self.expected:
            raise SequenceError(f"Expected packet {self.expected}, received {sequence}")
        self.events.accept(event)
        self.expected+=1
        return event

def begin4(port,mode,channel):
    if mode not in (0,1,2) or not 0<=channel<8:
        raise ValueError("Invalid trigger")
    if port.write(bytes([ord("Q"),mode,channel]))!=3:
        raise IOError("Incomplete command")
    if read_exact(port,4)!=b"LA04":
        raise ValueError("LA04 firmware required")

def record4(port,file,mode=0,channel=0,stop_requested=lambda:False):
    begin4(port,mode,channel)
    file.write(json.dumps({"type":"session","version":"LA04","period_us":PERIOD_US,
        "trigger_mode":mode,"trigger_channel":channel,"clock":"device_nominal"})+"\n")
    file.flush()
    v=SequenceValidator();sent=False
    while not v.events.terminal:
        if stop_requested() and not sent:
            if port.write(b"S")!=1:raise IOError("Incomplete stop command")
            sent=True
        seq,event=decode4(read_exact(port,12))
        v.accept(seq,event)
        row=event_row(event);row["sequence"]=seq
        file.write(json.dumps(row)+"\n");file.flush()
    return v.events.last.kind
