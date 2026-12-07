"""Conservative offline decoders for observed 100-us intervals; not hardware qualification."""
from bisect import bisect_right

class Trace:
    def __init__(self, segments):
        self.s = list(segments)
        if not self.s: raise ValueError('Empty trace')
        for i,(a,b,v) in enumerate(self.s):
            if not (type(a) is type(b) is type(v) is int and 0 <= a < b and 0 <= v <= 255):
                raise ValueError('Invalid interval')
            if i and self.s[i-1][1] != a: raise ValueError('Gap/overlap')
        self.starts=[x[0] for x in self.s]
        self.lo,self.hi=self.s[0][0],self.s[-1][1]
    def bit(self,t,ch):
        if not self.lo <= t < self.hi: raise ValueError('Outside observation')
        return (self.s[bisect_right(self.starts,t)-1][2]>>ch)&1
    def changes(self):
        return [(b[0],a[2],b[2]) for a,b in zip(self.s,self.s[1:]) if a[2]!=b[2]]

def channels(*chs):
    if any(type(c) is not int or not 0<=c<8 for c in chs) or len(set(chs))!=len(chs):
        raise ValueError('Distinct CH1..CH8 required')

def uart(segments,ch=0,baud=300):
    channels(ch)
    if type(baud) is not int or not 1<=baud<=600: raise ValueError('UART limit: 1..600 baud')
    tr=Trace(segments);bit=10000/baud;rows=[];issues=[]
    high_since=tr.lo if tr.bit(tr.lo,ch) else None;next_start=tr.lo
    for t,a,b in tr.changes():
        if not ((a^b)>>ch)&1:continue
        if (b>>ch)&1:high_since=t;continue
        idle=high_since is not None and t-high_since>=bit-1
        high_since=None
        if t<next_start or not idle:continue
        if t+10*bit>tr.hi+1:
            issues.append((t,'truncated UART frame'));break
        values=[tr.bit(t+(i+.5)*bit,ch) for i in range(10)]
        next_start=t+10*bit-1
        if values[0] or not values[9]:issues.append((t,'UART framing error'));continue
        rows.append({'tick':t,'byte':sum(v<<i for i,v in enumerate(values[1:9]))})
    return rows,issues

def spi(segments,clk=0,data=1,cs=2,mode=0,lsb=False,miso=None,*,diagnostic_ticks=False):
    channels(clk,data,cs,*(() if miso is None else (miso,)))
    if type(mode) is not int or not 0<=mode<=3:raise ValueError('SPI mode 0..3')
    tr=Trace(segments);cpol=mode>>1;cpha=mode&1;rows=[];issues=[]
    active=False;bad=False;bits=[];rx=[];start=last=bad_tick=None;edges=0
    if not tr.bit(tr.lo,cs):issues.append((tr.lo,'unobserved SPI select start'))
    for t,a,b in tr.changes():
        old=(a>>cs)&1;new=(b>>cs)&1;clock_changed=bool((a^b)&(1<<clk))
        if old and not new:
            active=True;bad=clock_changed or ((b>>clk)&1)!=cpol;start=t;last=t;edges=0;bits=[];rx=[];bad_tick=t if bad else None
            continue
        if not active:continue
        if not old and new:
            if clock_changed or ((a>>clk)&1)!=cpol or len(bits)==0 or len(bits)%8 or edges!=2*len(bits):bad=True
            if bad:issues.append(((bad_tick if bad_tick is not None else t) if diagnostic_ticks else start,'SPI ambiguous/fast/incomplete transaction'))
            else:
                def words(seq):return [sum(v<<(j if lsb else 7-j) for j,v in enumerate(seq[i:i+8])) for i in range(0,len(seq),8)]
                rows.append({'tick':start,'mosi':words(bits),'miso':words(rx) if miso is not None else None})
            active=False;continue
        if clock_changed:
            if t-last<25:
                bad=True;bad_tick=t if bad_tick is None else bad_tick
            last=t;edges+=1
            leading=((b>>clk)&1)!=cpol
            if leading!=bool(cpha):
                if (a^b)&((1<<data)|(0 if miso is None else 1<<miso)):
                    bad=True;bad_tick=t if bad_tick is None else bad_tick
                bits.append((b>>data)&1)
                if miso is not None:rx.append((b>>miso)&1)
    if active:issues.append((start,'truncated SPI select'))
    return rows,issues

def i2c(segments,scl=0,sda=1,*,diagnostic_ticks=False):
    channels(scl,sda);tr=Trace(segments);rows=[];issues=[]
    active=False;bad=False;start=last=bad_tick=None;bits=[];words=[]
    if not (tr.bit(tr.lo,scl) and tr.bit(tr.lo,sda)):
        issues.append((tr.lo,'unobserved I2C start or non-idle bus'))
    for t,a,b in tr.changes():
        ac,bc=(a>>scl)&1,(b>>scl)&1;ad,bd=(a>>sda)&1,(b>>sda)&1
        if ac==bc==1 and ad!=bd:
            if active:
                # A single tentative high-phase bit can be STOP/repeated START setup.
                if bits not in ([],[ad]) or not words or last is None or t-last<1:bad=True
                if words and 0x78<=words[0][0]>>1<=0x7b:bad=True
                if bad:issues.append(((bad_tick if bad_tick is not None else t) if diagnostic_ticks else start,'I2C ambiguous/fast/incomplete or unsupported 10-bit address'))
                else:rows.append({'tick':start,'address':words[0][0]>>1,'read':bool(words[0][0]&1),'address_ack':words[0][1],'data':words[1:],'end':'restart' if not bd else 'stop'})
            active=not bd;bad=False;start=t;last=t;bits=[];words=[];bad_tick=None
            continue
        if not active:continue
        if ac!=bc:
            if ad!=bd or t-last<25:
                bad=True;bad_tick=t if bad_tick is None else bad_tick
            last=t
            if bc:
                bits.append(bd)
                if len(bits)==9:
                    words.append((sum(v<<(7-j) for j,v in enumerate(bits[:8])),not bool(bits[8])));bits=[]
    if active:issues.append((start,'truncated I2C transaction'))
    return rows,issues
