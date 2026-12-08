"""R43 acceptance with actual LA04 JSONL parser and R42 learning/serialization."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
import multi_cycle_reference as multi
import cycle_step_timing as step
import cycle_source_support as support
from event_core import Event, BASE, CHANGE, HEART, STOP, LOST, event_row
from session_index import SessionIndex
from pulse_search import ScanCancelled


def recording(path, states, terminal=STOP):
    events=[Event(BASE,1,states[0])]
    for i,s in enumerate(states[1:],2):
        events.append(Event(CHANGE if s!=events[-1].state else HEART,i,s))
    events.append(Event(terminal,len(states)+1,states[-1]))
    rows=[dict(type='session',version='LA04',period_us=100)]
    rows.extend(dict(event_row(e),sequence=i) for i,e in enumerate(events))
    path.write_text('\n'.join(map(json.dumps,rows))+'\n',encoding='utf-8')
    return SessionIndex(path)


def signal(pairs, prefix=1):
    return [2]*prefix+[s for a,b in pairs for s in [0]*a+[1]*b]+[0,2]


class RecordingTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.dir=Path(d.name)
        self.a=recording(self.dir/'a',signal([(2,8),(4,6)]))
        self.b=recording(self.dir/'b',signal([(6,4)]))
        self.model=multi.learn([self.a,self.b],'R43',3,0)
        self.path=self.dir/'r42.json';multi.save(self.path,self.model)

    def test_actual_r42_file_readonly_inspector_and_step_recompute(self):
        raw=self.path.read_bytes();m=multi.load(self.path)
        r=support.load(self.path);v=r['variants'][0]
        self.assertEqual((v['n'],v['lo'],v['hi'],len(v['sources'])),(3,10,10,2))
        self.assertEqual(support.classify(v,10)['status'],'supported')
        e=step.learn([self.b,self.a],m);stats=e['variants'][(0,1)]
        self.assertEqual((stats[0]['n'],stats[0]['min'],stats[0]['max'],stats[1]['mean']),(3,2,6,6))
        self.assertEqual(e['model_sha256'],r['sha256'])
        self.assertEqual(self.path.read_bytes(),raw)
        self.assertEqual(multi.encode(m),raw)

    def test_actual_equal_total_deviation_and_cross_page_navigation(self):
        e=step.learn([self.a,self.b],self.model)
        target=recording(self.dir/'target',signal([(1,9)],prefix=126))
        whole=multi.diagnose(target,self.model)
        self.assertEqual(whole['counts']['within'],1)
        r=step.diagnose(target,e)
        self.assertEqual((r['counts']['short'],r['counts']['long']),(1,1))
        self.assertEqual(step.locate(target,r,'short',0)[:2],(0,127))
        self.assertEqual(step.locate(target,r,'long',0)[:2],(0,128))
        self.assertEqual(step.locate(target,r,'long',0,'last')[:2],(1,136))
        with open(target.path,'a') as f:f.write(' ')
        with self.assertRaises(ValueError):step.locate(target,r,'long',0)

    def test_changed_duplicate_forged_cancel_and_lost(self):
        e=step.learn([self.a,self.b],self.model)
        with self.assertRaises(ValueError):step.diagnose(self.a,e)
        with self.assertRaises(ValueError):step.learn([self.a,self.a],self.model)
        forged=copy.deepcopy(self.model)
        rec=next(r for r in forged['records'] if r['variants'][0]['n']==1)
        rec['variants'][0].update(min=11,max=11,sum=11);rec['observed_ticks']+=1
        multi.checked(forged)
        with self.assertRaisesRegex(ValueError,'statistics differ'):step.learn([self.a,self.b],forged)
        with self.assertRaises(ScanCancelled):step.learn([self.a,self.b],self.model,lambda:True)
        target=recording(self.dir/'lost',[2,0,1,0,1,1],LOST)
        r=step.diagnose(target,e)
        self.assertEqual((r['complete'],sum(r['counts'].values())),(1,2))
        with open(self.a.path,'a') as f:f.write(' ')
        with self.assertRaises(ValueError):step.learn([self.a,self.b],self.model)


if __name__=='__main__':unittest.main()
