import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from rule_profile import profile,encode,decode,load,save,compare,compare_files,MAX_BYTES
from event_core import BASE,CHANGE,HEART,STOP,LOST,Event,event_row
from session_index import SessionIndex
from pulse_search import ScanCancelled

VALUE=profile('Makine şablonu',[('İzin',(1,0,None,None,None,None,None,None),2),('Çakışma',(1,1,None,None,None,None,None,None),3)])


def recording(path,states,terminal=STOP):
    events=[Event(BASE,1,states[0])]
    for i,state in enumerate(states[1:],2):
        events.append(Event(CHANGE if state!=events[-1].state else HEART,i,state))
    events.append(Event(terminal,len(states)+1,states[-1]))
    rows=[dict(type='session',version='LA04',period_us=100)]
    for i,event in enumerate(events):rows.append(dict(event_row(event),sequence=i))
    path.write_text('\n'.join(map(json.dumps,rows))+'\n')
    return SessionIndex(path)


class ProfileTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.dir=Path(d.name)

    def test_roundtrip_and_exclusive(self):
        p=self.dir/'machine.json';sha=save(p,VALUE)
        self.assertEqual(load(p),VALUE);self.assertEqual(p.read_bytes(),encode(VALUE));self.assertEqual(len(sha),64)
        with self.assertRaises(FileExistsError):save(p,VALUE)
        self.assertEqual(p.read_bytes(),encode(VALUE));self.assertEqual(list(self.dir.iterdir()),[p])

    def test_reject_bad_schema(self):
        for raw in (b'{"schema":1}',b'{"schema":1,"schema":2}',b'\xff',b' '* (MAX_BYTES+1),b'['*1200):
            with self.assertRaises(ValueError):decode(raw)
        for key,value in [('levels',[True]+[None]*7),('minimum_ticks',2.0),('name','')]:
            obj=json.loads(encode(VALUE));obj['rules'][0][key]=value
            with self.assertRaises(ValueError):decode(json.dumps(obj).encode())
        obj=json.loads(encode(VALUE));obj['rules'][0]['extra']=1
        with self.assertRaises(ValueError):decode(json.dumps(obj).encode())

    def test_failed_publish_and_race(self):
        p=self.dir/'x.json'
        with patch('rule_profile.os.link',side_effect=OSError('unsupported')):
            with self.assertRaises(OSError):save(p,VALUE)
        self.assertEqual(list(self.dir.iterdir()),[])
        def race(src,dst):
            Path(dst).write_bytes(b'other');raise FileExistsError(dst)
        with patch('rule_profile.os.link',side_effect=race):
            with self.assertRaises(FileExistsError):save(p,VALUE)
        self.assertEqual(p.read_bytes(),b'other');self.assertEqual(list(self.dir.iterdir()),[p])

    def test_actual_distinct_comparison(self):
        a=self.dir/'a';b=self.dir/'b';recording(a,[0,1,1,0]);recording(b,[0,3,3,3,0,0])
        r=compare_files(a,b,VALUE);self.assertEqual(r['profile'],VALUE)
        self.assertEqual((r['a']['observed_ticks'],r['b']['observed_ticks']),(4,6))
        self.assertEqual(r['rules'][0]['delta_fraction'],-.5);self.assertEqual(r['rules'][1]['delta_fraction'],.5)
        self.assertEqual(r['rules'][1]['b_counts']['qualified'],1)
        with self.assertRaises(ValueError):compare_files(a,a,VALUE)

    def test_lost_empty_and_mutation(self):
        a=recording(self.dir/'a',[0,1,1,0]);b=recording(self.dir/'b',[3],LOST)
        r=compare(a,b,VALUE);self.assertEqual(r['b']['observed_ticks'],0);self.assertIsNone(r['rules'][1]['delta_fraction'])
        self.assertEqual(r['rules'][1]['b_outcome'],'no_observation')
        b=recording(self.dir/'b',[0,3,3,3,0])
        def mutate(side,*args):
            if side=='B':
                with open(a.path,'a') as f:f.write(' ')
        with self.assertRaises(ValueError):compare(a,b,VALUE,progress=mutate)
        with self.assertRaises(ScanCancelled):compare(a,b,VALUE,cancelled=lambda:True)
