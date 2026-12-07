import tempfile
import unittest
from pathlib import Path
from decoder_scan import scan
from protocol_core import spi,i2c
from test_protocol_core import segments,i2cwave
import test_decoder_export as fixtures
import json
from session_index import SessionIndex

class WarningTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'trace.jsonl'

    def verify(self,idx,kind,chs):
        result=scan(idx,kind,chs)
        self.assertTrue(result['issues'])
        for page,tick,msg in result['issues']:
            self.assertTrue(any(a<=tick<b for a,b,v in idx.page(page)))
        return result

    def test_spi_late_edge(self):
        wave=[4]*25+[0]*25+([1]*25+[0]*25)*80+[1]*5+[0]*25+[4]*25
        for version in ('LA03','LA04'):
            idx=fixtures.ExportTests.record(self,segments(wave),version)
            r=self.verify(idx,'SPI',(0,1,2));page,tick,_=r['issues'][0]
            self.assertGreater(page,0);self.assertEqual(tick,4056)
            old=spi([s for n in range(len(idx.offsets)) for s in idx.page(n)])[1]
            self.assertEqual(old[0][0],26)

    def test_i2c_late_edge(self):
        wave=i2cwave([(0xA0,True)]+[(0x55,True)]*10,stop=False)
        wave += [0]*25+[1]*5+[0]*25+[1]*25+[3]*25
        idx=fixtures.ExportTests.record(self,segments(wave))
        r=self.verify(idx,'I2C',(0,1));page,tick,_=r['issues'][0]
        self.assertGreater(page,0);self.assertEqual(tick,len(wave)-74)

    def test_la02_local_coordinates(self):
        block=bytes(([4]*25+[0]*25+[1]*5+[0]*25+[4]*944)[:1024])
        self.path.write_text('\n'.join(map(json.dumps,[{'type':'session','version':'LA02'}]+[dict(type='frame',nominal_period_us=100,samples_hex=block.hex())]*2))+'\n')
        r=self.verify(SessionIndex(self.path),'SPI',(0,1,2));self.assertEqual([(p,t) for p,t,m in r['issues']],[(0,55),(1,55)])
