import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from cycle_reference import cycles,learn,diagnose,locate,encode,decode,save,load
from event_core import Event,BASE,CHANGE,HEART,STOP,LOST,event_row
from session_index import SessionIndex
from pulse_search import ScanCancelled


def recording(path,states,terminal=STOP):
    events=[Event(BASE,1,states[0])]
    for i,s in enumerate(states[1:],2):events.append(Event(CHANGE if s!=events[-1].state else HEART,i,s))
    events.append(Event(terminal,len(states)+1,states[-1]))
    rows=[dict(type='session',version='LA04',period_us=100)]
    rows.extend(dict(event_row(e),sequence=i) for i,e in enumerate(events))
    path.write_text('\n'.join(map(json.dumps,rows))+'\n');return SessionIndex(path)


def wave(v):return [(i,i+1,s) for i,s in enumerate(v)]


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.dir=Path(d.name)
        self.ref=recording(self.dir/'a',[2,0,1,0,1,1,0,3,0,3,3,0,2,0,1])
        self.model=learn(self.ref,'Çevrim',3,0)
    def target(self,states,terminal=STOP):return recording(self.dir/'b',states,terminal)
    def test_learn_and_distinct_classes(self):
        v={tuple(e['sequence']):e for e in self.model['variants']}
        self.assertEqual(v[0,1],dict(sequence=[0,1],n=2,min=2,max=3,sum=5))
        self.assertEqual(v[0,3]['n'],2);self.assertEqual(v[0,2]['n'],1)
        r=diagnose(self.target([2,0,1,1,1,0,3,0,2,0,1,3,0,1]),self.model)
        self.assertEqual({k:r['counts'][k] for k in ('long','within','insufficient','novel','prefix','open')},dict(long=1,within=1,insufficient=1,novel=1,prefix=1,open=1))
        self.assertEqual(sum(e['ticks'] for rs in r['rows'].values() for e in rs),r['observed_ticks'])
    def test_random_reference(self):
        rng=random.Random(41)
        for _ in range(100):
            v=[rng.randrange(8) for _ in range(120)];p=[s&3 for s in v];starts=[i for i in range(1,len(p)) if p[i]==0!=p[i-1]]
            expected=[(b-a,[p[a]]+[p[i] for i in range(a+1,b) if p[i]!=p[i-1]]) for a,b in zip(starts,starts[1:])]
            actual=list(cycles([wave(v)[:63],wave(v)[63:]],3,0))
            self.assertEqual([(e['ticks'],e['sequence']) for e in actual if e['kind']=='complete'],expected)
            self.assertEqual(sum(e['ticks'] for e in actual),len(v))
    def test_cross_page_navigation_mutation(self):
        idx=self.target([2]*127+[0,1,1,1,0,3]);r=diagnose(idx,self.model)
        self.assertEqual(locate(idx,r,'long',0)[:2],(0,128));self.assertEqual(locate(idx,r,'long',0,'closing')[:2],(1,132))
        with self.assertRaises(ValueError):locate(idx,r,'open',0,'closing')
        with open(idx.path,'a') as f:f.write(' ')
        with self.assertRaises(ValueError):locate(idx,r,'long',0)
        with self.assertRaises(ValueError):diagnose(self.ref,self.model)
    def test_boundaries_lost_and_la02(self):
        r=diagnose(self.target([2,0,1,0],LOST),self.model)
        self.assertEqual(r['counts']['open'],1);self.assertEqual(r['coverage'],'lost');self.assertEqual(r['counts']['within'],0)
        p=self.dir/'blocks';p.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA02'),dict(type='frame',nominal_period_us=100,samples_hex=bytes([2]*1023+[0]).hex()),dict(type='frame',nominal_period_us=100,samples_hex=bytes([1,0]+[2]*1022).hex())]))+'\n')
        r=diagnose(SessionIndex(p),self.model);self.assertEqual(r['counts']['open'],2);self.assertEqual(r['coverage'],'independent_blocks');self.assertEqual(r['observed_ticks'],2048)
    def test_oversize_and_bounded_details(self):
        idx=self.target([2,0]+[1,3]*40+[0]+[1,0]*1200+[2]);r=diagnose(idx,self.model,limit=2)
        self.assertEqual(r['counts']['oversize'],1);self.assertEqual(r['counts']['within'],1200);self.assertEqual(len(r['rows']['within']),2)
        m=learn(idx,'bounded',3,0);self.assertEqual(m['excluded']['oversize'][0],1);self.assertEqual(m['variants'][0]['n'],1200)
    def test_model_roundtrip_and_validation(self):
        p=self.dir/'model.json';self.assertEqual(len(save(p,self.model)),64);self.assertEqual(load(p),self.model)
        with self.assertRaises(FileExistsError):save(p,self.model)
        for raw in (b'{"schema":1,"schema":2}',b'\xff',b'['*1200):
            with self.assertRaises(ValueError):decode(raw)
        for k,v in [('mask',True),('observed_ticks',9),('min_samples',0),('source_sha256','x')]:
            with self.assertRaises(ValueError):decode(json.dumps(dict(self.model,**{k:v})).encode())
        m=json.loads(encode(self.model));m['variants'].append(m['variants'][0])
        with self.assertRaises(ValueError):decode(json.dumps(m).encode())
    def test_cancel_and_no_reference(self):
        with self.assertRaises(ScanCancelled):learn(self.ref,'cancel',3,0,cancelled=lambda:True)
        with self.assertRaises(ValueError):learn(self.target([0,1,0]),'partial',3,0)
        p=self.dir/'blocked.json'
        with patch('cycle_reference.os.link',side_effect=OSError('unsupported')):
            with self.assertRaises(OSError):save(p,self.model)
        self.assertFalse(p.exists());self.assertFalse(list(self.dir.glob('*.partial')))
    def test_short_and_reference_only(self):
        ref=recording(self.dir/'a2',[2,0,1,1,1,0,1,1,1,1,0,3,0,3,0,2]);m=learn(ref,'short',3,0)
        r=diagnose(self.target([2,0,1,0,2]),m)
        self.assertEqual(r['counts']['short'],1);self.assertEqual([e['sequence'] for e in r['unobserved']],[[0,3]])
    def test_variant_limit_fails_closed(self):
        values=[2,0]
        for i in range(257):values.extend((i%127+1,i//127+128,0))
        idx=self.target(values)
        with self.assertRaisesRegex(ValueError,'variant limit'):learn(idx,'too many',255,0)
