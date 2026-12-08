import json
import random
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from cycle_source_support import inspect_bytes, classify, profile, MAX_TICK
from cycle_source_support_gui import SupportApp


def model():
    def record(sha,lo,hi):
        return dict(schema='LA-cycle-reference/1',name='Motor',mask=3,anchor=0,min_samples=2,period_us=100,version='LA04',coverage='stopped',source_sha256=sha*64,observed_ticks=lo+hi+2,excluded=dict(prefix=[1,1],open=[1,1],oversize=[0,0]),variants=[dict(sequence=[0,1],n=2,min=lo,max=hi,sum=lo+hi)])
    return dict(schema='LA-multi-cycle-reference/1',name='Motor',mask=3,anchor=0,min_samples=2,min_sources=2,records=[record('a',4,6),record('b',10,12),record('c',5,7)])


def raw(m):return json.dumps(m).encode()


class SupportTests(unittest.TestCase):
    def test_gap_weak_support_and_bounds(self):
        v=inspect_bytes(raw(model()))['variants'][0]
        self.assertEqual([(b['lo'],b['hi'],len(b['sources']),b['status']) for b in v['bands']],[(4,4,1,'weak'),(5,6,2,'supported'),(7,7,1,'weak'),(8,9,0,'gap'),(10,12,1,'weak')])
        self.assertEqual([classify(v,t)['status'] for t in (3,4,5,8,13)],['below','weak','supported','gap','above'])
        self.assertEqual(v['supported_ticks'],2);self.assertEqual(v['n'],6)
    def test_source_threshold_and_large_intervals(self):
        m=model();m['min_samples']=100
        for r in m['records']:r['min_samples']=100
        v=inspect_bytes(raw(m))['variants'][0];self.assertFalse(classify(v,5)['sufficient'])
        r=dict(sha='x',n=2,lo=2,hi=MAX_TICK-2,total=MAX_TICK)
        v=profile([r],2,1);self.assertEqual(len(v['bands']),1);self.assertEqual(v['supported_ticks'],MAX_TICK-3)
    def test_random_envelope_oracle(self):
        rng=random.Random(42)
        for _ in range(100):
            rows=[]
            for i in range(8):
                lo=rng.randint(2,25);hi=rng.randint(lo,30);rows.append(dict(sha=str(i),n=2,lo=lo,hi=hi,total=lo+hi))
            v=profile(rows,2,3)
            for t in range(v['lo'],v['hi']+1):
                a=classify(v,t);expected=tuple(r['sha'] for r in rows if r['lo']<=t<=r['hi']);self.assertEqual(a['sources'],expected);self.assertEqual(a['status'],'gap' if not expected else 'weak' if len(expected)<3 else 'supported')
    def test_reject_duplicate_invalid_model(self):
        for raw_data in (b'{"schema":1,"schema":2}',b'NaN',b'\xff',b'{}'):
            with self.assertRaises(ValueError):inspect_bytes(raw_data)
        for mutation in ('dup','range','mask','sum','sequence'):
            m=model();r=m['records'][0]
            if mutation=='dup':m['records'].append(r)
            elif mutation=='range':r['variants'][0]['max']=1
            elif mutation=='mask':r['mask']=True
            elif mutation=='sum':r['variants'][0]['sum']=999
            else:r['variants'][0]['sequence']=[0,4]
            with self.assertRaises(ValueError):inspect_bytes(raw(m))


class GuiTests(unittest.TestCase):
    def test_bilingual_actual_widgets_and_readonly(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'r42.json';original=raw(model());p.write_bytes(original)
            for lang in ('TR','EN'):
                root=tk.Tk()
                try:
                    app=SupportApp(root,lang);self.assertTrue(app.open_path(p));root.update()
                    self.assertEqual(len(app.bands.get_children()),5);app.tick.insert(0,'5');app.inspect();root.update();self.assertEqual(len(app.sources.get_children()),2)
                    self.assertIn('2',app.status['text']);app.tick.delete(0,'end');app.tick.insert(0,'8');app.inspect();root.update();self.assertEqual(len(app.sources.get_children()),0)
                    self.assertIn('Kaynak aralığı yok' if lang=='TR' else 'No source envelope',app.status['text'])
                    self.assertFalse(app.open_path(Path(d)/'missing'));self.assertEqual(len(app.bands.get_children()),5);self.assertEqual(p.read_bytes(),original)
                finally:root.destroy()
