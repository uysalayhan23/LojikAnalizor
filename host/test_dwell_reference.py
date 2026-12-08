import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from dwell_reference import runs,build,diagnose,locate,encode,decode,save,load,MAX_BYTES
from event_core import Event,BASE,CHANGE,HEART,STOP,LOST,event_row
from pulse_search import ScanCancelled
from session_index import SessionIndex


def recording(path,states,terminal=STOP,version='LA04'):
    events=[Event(BASE,1,states[0])]
    for i,s in enumerate(states[1:],2):events.append(Event(CHANGE if s!=events[-1].state else HEART,i,s))
    events.append(Event(terminal,len(states)+1,states[-1]))
    rows=[dict(type='session',version=version,period_us=100)]
    for i,e in enumerate(events):rows.append(dict(event_row(e),sequence=i))
    path.write_text('\n'.join(map(json.dumps,rows))+'\n',encoding='utf-8')
    return SessionIndex(path)


def wave(values):return [(i,i+1,s) for i,s in enumerate(values)]


class DwellTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.dir=Path(d.name)
        self.a=recording(self.dir/'a',[0]+[1]*2+[0]*2+[1]*4+[0]*3+[2]*2+[0])
        self.model=build(self.a,'Makine süreleri',3)
    def target(self,states,**kw):return recording(self.dir/'b',states,**kw)

    def test_complete_distribution_and_all_statuses(self):
        m={e['state']:e for e in self.model['states']};self.assertEqual((m[1]['n'],m[1]['min'],m[1]['max'],m[1]['sum']),(2,2,4,6))
        self.assertEqual(m[0]['censored'],2);self.assertEqual(m[2]['n'],1)
        idx=self.target([0,1,0]+[1]*3+[0]+[1]*5+[0,2,2,0,3,3,0]+[1]*6);r=diagnose(idx,self.model)
        for status in ('short','within','long','censored_above'):
            self.assertTrue(any(e['state']==1 for e in r['rows'][status]),status)
        self.assertEqual(r['counts']['new_state'],1);self.assertEqual(r['counts']['insufficient'],1)
        self.assertEqual(sum(e['ticks'] for v in r['rows'].values() for e in v),r['observed_ticks'])
        self.assertTrue(r['rows']['censored_above'][0]['right']);self.assertFalse(r['rows']['long'][0]['right'])

    def test_projection_random_and_large_interval(self):
        rng=random.Random(39)
        for _ in range(100):
            states=[rng.randrange(256) for i in range(97)];mask=rng.randrange(1,256);v=[s&mask for s in states]
            starts=[0]+[i for i in range(1,len(v)) if v[i]!=v[i-1]]+[len(v)]
            actual=list(runs([wave(states)[:32],wave(states)[32:]],mask))
            self.assertEqual([(e['state'],e['ticks'],e['left'],e['right']) for e in actual],[(v[a],b-a,a==0,b==len(v)) for a,b in zip(starts,starts[1:])])
        self.assertEqual(list(runs([[(0,10_000_000,3)]],1))[0]['ticks'],10_000_000)
        self.assertEqual(len(list(runs([wave([1,5,1])],1))),1)
        with self.assertRaises(ValueError):list(runs([[(0,1,0),(2,3,0)]],1))

    def test_cross_page_and_source_mutation(self):
        idx=self.target([0]*127+[1]*5+[0,0]);r=diagnose(idx,self.model)
        self.assertEqual(locate(idx,r,'long',0,'first')[:2],(0,128))
        self.assertEqual(locate(idx,r,'long',0,'last')[:2],(1,132))
        with open(idx.path,'a') as f:f.write(' ')
        with self.assertRaises(ValueError):locate(idx,r,'long',0)
        with self.assertRaises(ValueError):diagnose(self.a,self.model)

    def test_lost_prefix_and_la02_boundaries(self):
        idx=self.target([0]+[1]*6,terminal=LOST);r=diagnose(idx,self.model)
        self.assertEqual(r['coverage'],'lost');self.assertEqual(r['observed_ticks'],6);self.assertEqual(r['counts']['long'],0);self.assertEqual(r['counts']['censored_above'],1)
        idx=self.target([0,1,1,0],version='LA03');Path(idx.path).write_text(Path(idx.path).read_text()+'{bad\n');r=diagnose(SessionIndex(idx.path),self.model);self.assertEqual(r['coverage'],'prefix')
        p=self.dir/'blocks';rows=[dict(type='session',version='LA02')]+[dict(type='frame',nominal_period_us=100,samples_hex=bytes([s]*1024).hex()) for s in (1,1)]
        p.write_text('\n'.join(map(json.dumps,rows))+'\n');r=diagnose(SessionIndex(p),self.model)
        self.assertEqual(r['coverage'],'independent_blocks');self.assertEqual(r['counts']['censored_above'],2);self.assertEqual(r['counts']['long'],0)
        self.assertEqual([e['ticks'] for e in r['rows']['censored_above']],[1024,1024])

    def test_reference_roundtrip_exclusive_schema(self):
        p=self.dir/'ref.json';sha=save(p,self.model);self.assertEqual(len(sha),64);self.assertEqual(load(p),self.model)
        with self.assertRaises(FileExistsError):save(p,self.model)
        self.assertEqual(p.read_bytes(),encode(self.model))
        for raw in (b'{"schema":1,"schema":2}',b'\xff',b' '*(MAX_BYTES+1),b'['*1200):
            with self.assertRaises(ValueError):decode(raw)
        for k,v in [('mask',True),('min_samples',0),('source_sha256','x'),('observed_ticks',100)]:
            with self.assertRaises(ValueError):decode(json.dumps(dict(self.model,**{k:v})).encode())
        obj=json.loads(encode(self.model));obj['states'][1]['sum']=99
        with self.assertRaises(ValueError):decode(json.dumps(obj).encode())

    def test_publication_failure_and_race(self):
        p=self.dir/'new.json'
        with patch('dwell_reference.os.link',side_effect=OSError('unsupported')):
            with self.assertRaises(OSError):save(p,self.model)
        self.assertFalse(p.exists());self.assertFalse(list(self.dir.glob('*.partial')))
        def race(src,dst):Path(dst).write_bytes(b'other');raise FileExistsError(dst)
        with patch('dwell_reference.os.link',side_effect=race):
            with self.assertRaises(FileExistsError):save(p,self.model)
        self.assertEqual(p.read_bytes(),b'other');self.assertFalse(list(self.dir.glob('*.partial')))

    def test_bounded_anomaly_rows_and_cancel(self):
        r=diagnose(self.target([0]+[1,0]*1200+[1]*5+[0]),self.model,limit=3)
        self.assertGreater(r['counts']['short'],1200);self.assertEqual(len(r['rows']['short']),3);self.assertEqual(len(r['rows']['long']),1)
        with self.assertRaises(ScanCancelled):diagnose(self.a,self.model,cancelled=lambda:True)
        idx=self.target([1],terminal=LOST)
        with self.assertRaises(ValueError):build(idx,'empty')
        self.assertEqual(diagnose(idx,self.model)['observed_ticks'],0)
