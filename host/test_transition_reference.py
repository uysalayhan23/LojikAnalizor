import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from transition_reference import build,encode,decode,save,load,diagnose,locate_observed,MAX_BYTES
from test_rule_profile import recording
from event_core import LOST
from pulse_search import ScanCancelled
from session_index import SessionIndex


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.dir=Path(d.name)
        self.a=recording(self.dir/'a',[0,1,0,3,0]);self.model=build(self.a,'Makine şablonu',3)
    def target(self,states,terminal=None):
        return recording(self.dir/'b',states,**({'terminal':terminal} if terminal is not None else {}))
    def test_distinct_observed_classes(self):
        r=diagnose(self.target([0,1,3,2,0]),self.model)
        self.assertEqual(r['counts'],dict(shared=1,novel_pair=1,new_state=2))
        self.assertEqual(r['new_states'],[2]);self.assertEqual(len(r['absent']),3)
        self.assertEqual(sum(r['counts'].values()),r['recording']['transitions'])
        self.assertEqual(r['coverage'],'stopped');self.assertEqual(self.model['coverage'],'stopped')
    def test_reusable_file_and_same_content_reject(self):
        p=self.dir/'ref.json';h=save(p,self.model);self.assertEqual(len(h),64);self.assertEqual(load(p),self.model)
        with self.assertRaises(FileExistsError):save(p,self.model)
        self.assertEqual(p.read_bytes(),encode(self.model))
        with self.assertRaises(ValueError):diagnose(self.a,load(p))
        r=diagnose(self.target([0,1,0]),load(p));self.assertEqual(r['counts']['shared'],2)
    def test_invalid_models(self):
        for raw in (b'{"schema":1,"schema":2}',b'\xff',b' '* (MAX_BYTES+1),b'['*1200):
            with self.assertRaises(ValueError):decode(raw)
        for key,value in [('mask',True),('source_sha256','x'),('observed_ticks',100),('states',[[0,1],[0,4]]),('edges',[[0,1,99]]),('coverage','unknown')]:
            v=dict(self.model,**{key:value})
            with self.assertRaises(ValueError):decode(json.dumps(v).encode())
    def test_publish_failure_and_race(self):
        p=self.dir/'ref.json'
        with patch('transition_reference.os.link',side_effect=OSError('unsupported')):
            with self.assertRaises(OSError):save(p,self.model)
        self.assertFalse(p.exists());self.assertFalse(list(self.dir.glob('*.partial')))
        def race(src,dst):Path(dst).write_bytes(b'other');raise FileExistsError(dst)
        with patch('transition_reference.os.link',side_effect=race):
            with self.assertRaises(FileExistsError):save(p,self.model)
        self.assertEqual(p.read_bytes(),b'other')
    def test_lost_empty_and_constant_reference(self):
        r=diagnose(self.target([2],LOST),self.model)
        self.assertEqual(r['coverage'],'lost');self.assertFalse(r['rows']);self.assertEqual(len(r['absent']),4)
        with self.assertRaises(ValueError):locate_observed(self.target([2],LOST),r,0)
        with self.assertRaises(ValueError):build(self.target([2],LOST),'empty')
        m=build(self.target([0,0]),'constant',3);self.assertFalse(m['edges'])
        r=diagnose(self.a,m);self.assertEqual(r['counts']['new_state'],4)
    def test_actual_page_navigation_and_mutation(self):
        idx=self.target([0]*128+[2,2,0]);r=diagnose(idx,self.model)
        self.assertEqual(locate_observed(idx,r,0),(1,129,2))
        with open(idx.path,'a') as f:f.write(' ')
        with self.assertRaises(ValueError):locate_observed(idx,r,0)
    def test_actual_independent_blocks_and_cancel(self):
        p=self.dir/'la02';rows=[dict(type='session',version='LA02')]+[dict(type='frame',nominal_period_us=100,samples_hex=bytes([v]*1024).hex()) for v in (0,3)]
        p.write_text('\n'.join(map(json.dumps,rows))+'\n');idx=SessionIndex(p)
        m=build(idx,'blocks',3);self.assertEqual(m['coverage'],'independent_blocks');self.assertFalse(m['edges'])
        with self.assertRaises(ScanCancelled):diagnose(idx,self.model,cancelled=lambda:True)
