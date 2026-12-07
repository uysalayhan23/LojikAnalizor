import unittest
from protocol_core import Trace,uart,spi,i2c

def segments(states):
    out=[]
    for t,v in enumerate(states):
        if out and out[-1][2]==v:out[-1]=(out[-1][0],t+1,v)
        else:out.append((t,t+1,v))
    return out

def serial(values,baud=500):
    n=10000//baud;states=[1]*n
    for v in values:
        for bit in [0]+[(v>>j)&1 for j in range(8)]+[1]:states.extend([bit]*n)
    return states+[1]*n

def spiwave(value,mode=0,lsb=False,half=25,rx=0x69):
    cpol=mode>>1;cpha=mode&1;states=[4|cpol]*half+[cpol]*half
    for j in range(8):
        p=j if lsb else 7-j;d=((value>>p)&1)*2+((rx>>p)&1)*8
        if not cpha:states.extend([cpol|d]*half)
        states.extend([(1-cpol)|d]*half)
        states.extend([cpol|d]*half)
    states.extend([4|cpol|d]*half)
    return states

def i2cwave(values,half=25,stop=True):
    states=[3]*half+[1]*half;prev=0
    for v,ack in values:
        for b in [(v>>j)&1 for j in range(7,-1,-1)]+[0 if ack else 1]:
            states.extend([2*prev]*half);states.extend([2*b]*half);states.extend([1+2*b]*half);prev=b
    if stop:states.extend([2*prev]*half);states.extend([0]*half);states.extend([1]*half);states.extend([3]*half)
    return states

class Tests(unittest.TestCase):
    def test_uart_all(self):
        for v in range(256):
            r,e=uart(segments(serial([v])),baud=500);self.assertEqual([x['byte'] for x in r],[v]);self.assertFalse(e)
    def test_uart_back_to_back(self):
        r,e=uart(segments(serial([0,255,85,170])),baud=500);self.assertEqual([x['byte'] for x in r],[0,255,85,170]);self.assertFalse(e)
    def test_uart_framing(self):
        s=serial([0]);s[200:220]=[0]*20;r,e=uart(segments(s),baud=500);self.assertFalse(r);self.assertTrue(e)
    def test_uart_truncated(self):
        r,e=uart(segments(serial([5])[:100]),baud=500);self.assertFalse(r);self.assertTrue(e)
    def test_fractional_uart(self):
        import math
        for baud in (300,600):
            bits=[1,0]+[(0x96>>j)&1 for j in range(8)]+[1,1]
            states=[bits[min(len(bits)-1,int(t*baud/10000))] for t in range(math.ceil(len(bits)*10000/baud))]
            r,e=uart(segments(states),baud=baud);self.assertEqual([x['byte'] for x in r],[0x96]);self.assertFalse(e)
    def test_uart_speed(self):
        with self.assertRaises(ValueError):uart([(0,100,1)],baud=9600)
    def test_spi_modes(self):
        for m in range(4):
            for l in (False,True):
                for v in (0,1,85,170,255):
                    r,e=spi(segments(spiwave(v,m,l)),mode=m,lsb=l,miso=3);self.assertEqual(r[0]['mosi'],[v]);self.assertEqual(r[0]['miso'],[0x69]);self.assertFalse(e)
    def test_spi_fast(self):
        r,e=spi(segments(spiwave(3,half=10)));self.assertFalse(r);self.assertTrue(e)
    def test_spi_truncated(self):
        r,e=spi(segments(spiwave(3)[:-50]));self.assertFalse(r);self.assertTrue(e)
    def test_i2c(self):
        r,e=i2c(segments(i2cwave([(0xA0,True),(0x53,False)])));self.assertEqual(r[0]['address'],0x50);self.assertFalse(r[0]['read']);self.assertTrue(r[0]['address_ack']);self.assertEqual(r[0]['data'],[(0x53,False)]);self.assertFalse(e)
    def test_i2c_10bit(self):
        r,e=i2c(segments(i2cwave([(0xF0,True),(0x23,True)])));self.assertFalse(r);self.assertTrue(e)
    def test_i2c_read(self):
        r,e=i2c(segments(i2cwave([(0xA1,True),(0xAA,False)])));self.assertTrue(r[0]['read']);self.assertEqual(r[0]['data'],[(0xAA,False)]);self.assertFalse(e)
    def test_i2c_fast(self):
        r,e=i2c(segments(i2cwave([(0xA0,True)],half=5)));self.assertFalse(r);self.assertTrue(e)
    def test_i2c_truncated(self):
        r,e=i2c(segments(i2cwave([(0xA1,True)],stop=False)));self.assertFalse(r);self.assertTrue(e)
    def test_gap(self):
        for fn in (uart,spi,i2c):
            with self.assertRaises(ValueError):fn([(0,5,0),(6,9,1)])
    def test_channels(self):
        with self.assertRaises(ValueError):spi([(0,5,0)],clk=1,data=1)
    def test_ambiguous(self):
        r,e=spi(segments([4]*25+[0]*25+[3]*25+[0]*25+[4]*25));self.assertFalse(r);self.assertTrue(e)
if __name__=='__main__':unittest.main()
