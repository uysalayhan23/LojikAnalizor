import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from test_cycle_reference import recording
from multi_cycle_reference import learn,aggregate,diagnose,locate,encode,decode,save,load
from pulse_search import ScanCancelled
from event_core import LOST


class MultiReferenceTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.dir=Path(d.name)
        self.a=recording(self.dir/'a',[2,0,1,0,1,1,0,3,0,3,0,2])
        self.b=recording(self.dir/'b',[2,0,1,1,1,0,2])
        self.model=learn([self.a,self.b],'Multi',3,0)
    def target(self,v,terminal=None):
        return recording(self.dir/'target',v,terminal) if terminal is not None else recording(self.dir/'target',v)
    def test_aggregate_and_source_threshold(self):
        rows={tuple(e['sequence']):e for e in aggregate(self.model)}
        a,b=rows[(0,1)],rows[(0,3)]
        self.assertEqual((a['n'],a['support'],a['min'],a['max'],a['sum'],a['sufficient']),(3,2,2,4,9,True))
        self.assertEqual((b['n'],b['support'],b['sufficient']),(2,1,False))
        self.assertEqual(sorted(s['n'] for s in a['sources']),[1,2])
        r=diagnose(self.target([2,0,1,1,1,1,0,3,0,2,0,1]),self.model)
        self.assertEqual((r['counts']['long'],r['counts']['insufficient'],r['counts']['novel'],r['counts']['open']),(1,1,1,1))
    def test_duplicate_and_target_identity(self):
        p=self.dir/'copy';p.write_bytes(Path(self.a.path).read_bytes())
        from session_index import SessionIndex
        with self.assertRaisesRegex(ValueError,'Duplicate'):learn([self.a,SessionIndex(p)],'Multi',3,0)
        with self.assertRaisesRegex(ValueError,'reference recording'):diagnose(self.b,self.model)
    def test_order_canonical_and_schema(self):
        self.assertEqual(encode(self.model),encode(learn([self.b,self.a],'Multi',3,0)))
        self.assertEqual(decode(encode(self.model)),self.model)
        for key,value in [('min_sources',3),('mask',True),('min_samples',3)]:
            m=dict(self.model,**{key:value})
            with self.assertRaises(ValueError):encode(m)
        m=copy.deepcopy(self.model);m['records'][0]['variants'][0]['sum']+=1
        with self.assertRaises(ValueError):encode(m)
        with self.assertRaises(ValueError):decode(b'{"schema":1,"schema":2}')
    def test_record_boundaries_and_lost(self):
        a=recording(self.dir/'c',[2,0,1,0,1,1]);b=recording(self.dir/'d',[0,1,0,1,0,2],LOST)
        m=learn([a,b],'Separate',3,0);rows=aggregate(m)
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['n'],2);self.assertEqual(rows[0]['support'],2)
        c=recording(self.dir/'empty',[0,1,0],LOST)
        with self.assertRaises(ValueError):learn([a,c],'Separate',3,0)
    def test_navigation_and_mutation(self):
        idx=self.target([2]*127+[0,1,1,1,1,0,2]);r=diagnose(idx,self.model)
        self.assertEqual(locate(idx,r,'long',0)[:2],(0,128));self.assertEqual(locate(idx,r,'long',0,'closing')[:2],(1,133))
        with open(idx.path,'a') as f:f.write(' ')
        with self.assertRaises(ValueError):locate(idx,r,'long',0)
    def test_save_exclusive_and_cancel(self):
        p=self.dir/'model';self.assertEqual(len(save(p,self.model)),64);self.assertEqual(load(p),self.model)
        with self.assertRaises(FileExistsError):save(p,self.model)
        with self.assertRaises(ScanCancelled):learn([self.a,self.b],'Multi',3,0,cancelled=lambda:True)
        with patch('multi_cycle_reference.os.link',side_effect=OSError('unsupported')):
            with self.assertRaises(OSError):save(self.dir/'bad',self.model)
        self.assertFalse(list(self.dir.glob('*.partial')))
    def test_reference_mutation_after_first_scan(self):
        import cycle_reference
        original=cycle_reference.learn
        def change(index,*args):
            r=original(index,*args)
            if index is self.b:
                with open(self.a.path,'a') as f:f.write(' ')
            return r
        with patch('cycle_reference.learn',side_effect=change):
            with self.assertRaises(ValueError):learn([self.a,self.b],'Multi',3,0)
