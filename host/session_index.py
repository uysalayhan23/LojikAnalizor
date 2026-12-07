"""Disk-backed JSONL indexing: only offsets and current page are retained."""
import json
import math
import os
from event_core import Event,Validator,BASE,CHANGE,HEART,LOST,MAX_TICK
from sequence_core import SequenceValidator

def strict_json(raw):
    def unique(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise ValueError("Duplicate JSON key: "+key)
            result[key]=value
        return result
    def bad_constant(value):
        raise ValueError("Non-finite JSON constant: "+value)
    def finite_float(value):
        parsed=float(value)
        if not math.isfinite(parsed):raise ValueError("Non-finite JSON number: "+value)
        return parsed
    return json.loads(raw,object_pairs_hook=unique,parse_constant=bad_constant,parse_float=finite_float)

MAX_LINE_BYTES=65536

def bounded_line(file):
    raw=file.readline(MAX_LINE_BYTES+1)
    if len(raw)>MAX_LINE_BYTES:raise ValueError("JSONL line limit exceeded")
    return raw

class SessionIndex:
    PAGE=128
    def __init__(self,path):
        self.path=path;self.offsets=[];self.count=0;self.terminal=None
        self.error=None;self.observed_terminal=None
        with open(path,"rb") as f:
            self.signature=self._signature(f)
            header=strict_json(bounded_line(f))
            if not isinstance(header,dict):raise ValueError("Invalid session header")
            self.version=header.get("version")
            if header.get("type")!="session" or self.version not in ("LA02","LA03","LA04"):
                raise ValueError("Unknown session")
            if self.version!="LA02" and (type(header.get("period_us")) is not int or header["period_us"]!=100):
                raise ValueError("Wrong period")
            v=SequenceValidator() if self.version=="LA04" else Validator()
            previous=None
            while True:
                offset=f.tell()
                try:
                    raw=bounded_line(f)
                    if not raw:break
                    row=strict_json(raw)
                    if self.version=="LA02":
                        self.block(row)
                        self.offsets.append((offset,None));self.count+=1
                    else:
                        e=self.event(row)
                        if self.version=="LA04":v.accept(row["sequence"],e)
                        else:v.accept(e)
                        if previous and previous.kind in (BASE,CHANGE,HEART) and previous.tick<e.tick and e.kind!=LOST:
                            if self.count%self.PAGE==0:self.offsets.append((offset,previous))
                            self.count+=1
                        previous=e
                        core=v.events if self.version=="LA04" else v
                        if core.terminal:self.terminal=self.observed_terminal=e.kind
                except (ValueError,KeyError,TypeError) as exc:
                    self.error=str(exc);self.terminal=None;break
            if self._signature(f)!=self.signature:
                raise ValueError("Recording changed during indexing")
    @staticmethod
    def _signature(f):
        st=os.fstat(f.fileno())
        return (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
    @staticmethod
    def event(row):
        if not isinstance(row,dict) or row.get("type")!="event":raise ValueError("Invalid event row")
        e=Event(row["kind"],row["device_tick"],row["state"])
        if any(type(x) is not int for x in (e.kind,e.tick,e.state)) or not 1<=e.kind<=7 or not 0<=e.tick<=MAX_TICK or not 0<=e.state<=255:
            raise ValueError("Invalid event fields")
        if "nominal_time_us" in row and (type(row["nominal_time_us"]) is not int or row["nominal_time_us"]!=e.tick*100):
            raise ValueError("Inconsistent nominal time")
        return e
    @staticmethod
    def block(row):
        if not isinstance(row,dict) or row.get("type")!="frame" or (type(row.get("nominal_period_us")) is not int or row["nominal_period_us"]!=100):
            raise ValueError("Invalid LA02 block")
        data=bytes.fromhex(row["samples_hex"])
        if len(data)!=1024:raise ValueError("Invalid block size")
        return data
    def page(self,index):
        if type(index) is not int:raise ValueError("Page index must be integer")
        if not 0<=index<len(self.offsets):raise IndexError(index)
        offset,previous=self.offsets[index]
        with open(self.path,"rb") as f:
            if self._signature(f)!=self.signature:
                raise ValueError("Recording changed after indexing")
            f.seek(offset)
            if self.version=="LA02":
                result=[(i,i+1,s) for i,s in enumerate(self.block(strict_json(bounded_line(f))))]
                if self._signature(f)!=self.signature:raise ValueError("Recording changed during page read")
                return result
            result=[]
            remaining=min(self.PAGE,self.count-index*self.PAGE)
            while len(result)<remaining:
                raw=bounded_line(f)
                if not raw:raise ValueError("Recording changed after indexing")
                e=self.event(strict_json(raw))
                if previous.kind in (BASE,CHANGE,HEART) and previous.tick<e.tick and e.kind!=LOST:
                    result.append((previous.tick,e.tick,previous.state))
                previous=e
            if self._signature(f)!=self.signature:raise ValueError("Recording changed during page read")
            return result
    def window(self,start,pages=1):
        """Bounded contiguous verified prefix; LA02 blocks never joined."""
        if type(start) is not int or type(pages) is not int or not 1<=pages<=32 or not 0<=start<=len(self.offsets)-pages:
            raise ValueError("Invalid page window (1..32 pages)")
        if self.version=="LA02" and pages!=1:
            raise ValueError("LA02 blocks are discontinuous")
        result=[]
        for index in range(start,start+pages):
            chunk=self.page(index)
            if result and (not chunk or result[-1][1]!=chunk[0][0]):
                raise ValueError("Gap between pages")
            result.extend(chunk)
        return result
