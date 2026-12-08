"""R43-R5 new native inspection flow, actual R42/LA04 synthetic recordings."""
import copy
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from test_cycle_step_report_integration import recording
import multi_cycle_reference as multi
import cycle_step_timing as step
import cycle_step_burden as burden
import cycle_step_events as events
from cycle_step_matrix_gui import MatrixApp
from cycle_step_events_gui import EventsApp
from pulse_search import ScanCancelled


class EventsTests(unittest.TestCase):
    def wait(self,app):
        deadline=time.monotonic()+12
        while app.job and time.monotonic()<deadline:self.root.update();time.sleep(.01)
        self.assertIsNone(app.job,app.info.cget('text'));self.root.update()

    def test_native_ranked_middle_events_and_filters(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        a=recording(p/'a.jsonl',[(2,8),(4,6)]);b=recording(p/'b.jsonl',[(6,4)])
        x=recording(p/'x.jsonl',[(7,3)]*130+[(12,1)]+[(7,3)]*18+[(12,1),(1,9)]+[(7,3)]*149,126)
        y=recording(p/'y.jsonl',[(4,6)]*10);z=recording(p/'z.jsonl',[]);targets=[x,y,z];paths=tuple(str(t.path) for t in targets)
        model=multi.learn([a,b],'Events',3,0);mp=p/'model.json';multi.save(mp,model);raw=mp.read_bytes();e=step.learn([a,b],multi.load(mp))
        from pulse_search import fingerprint
        snap=burden.compare(targets,e,(0,1),[fingerprint(t,lambda:False) for t in targets]);snap['model']=e['model']
        self.root=tk.Tk();self.root.withdraw();self.addCleanup(self.root.destroy)
        for lang in ('TR','EN'):
            win=tk.Toplevel(self.root);app=MatrixApp(win,lang,e,paths,snap);errors=[];seen=[]
            try:
                app.select(2,1);self.assertEqual(str(app.events_button.cget('state')),'disabled');app.select(0,1);win.grab_set()
                class Child(EventsApp):
                    def __init__(child,*args):
                        super().__init__(*args);child.limit.set('10');child.root.after(60,lambda:exercise(child))
                def exercise(child):
                    try:
                        self.wait(child);r=child.result;self.assertIsNotNone(r,child.info.cget('text'))
                        self.assertEqual((r['matched'],r['total'],len(r['rows']),r['omitted']),(300,300,10,290))
                        self.assertEqual(r['counts'],{'long':299,'short':1});self.assertEqual(r['totals'],{'long':309,'short':1})
                        self.assertEqual([(v['occurrence'],v['delta_ticks']) for v in r['rows'][:3]],[(131,6),(150,6),(1,1)])
                        item=next(k for k,v in child.items.items() if v==1);x0,y0,x1,y1=child.graph.coords(item)
                        child.graph.event_generate('<Button-1>',x=round((x0+x1)/2),y=round((y0+y1)/2));self.root.update();self.assertEqual(child.selected(),1)
                        child.go.invoke();self.wait(child);self.assertEqual(child.wave[:2],r['rows'][1]['first']);self.assertTrue(child.canvas.find_all())
                        child.threshold.set('2');self.assertIsNone(child.result);self.assertIsNone(child.wave);child.run_button.invoke();self.wait(child)
                        self.assertEqual((child.result['total'],child.result['omitted']),(2,0))
                        child.threshold.set('1');child.kind.current(2);child.kind.event_generate('<<ComboboxSelected>>');self.root.update();child.run_button.invoke();self.wait(child)
                        r=child.result;self.assertEqual((r['total'],r['rows'][0]['occurrence'],r['rows'][0]['delta_ticks']),(1,151,-1))
                        child.rows.selection_set('0');self.root.update();child.endpoint.current(1);child.go.invoke();self.wait(child);self.assertEqual(child.wave[:2],r['rows'][0]['last'])
                        child.threshold.set('0');child.run_button.invoke();self.assertIsNone(child.result);self.assertEqual(str(child.go.cget('state')),'disabled')
                        self.assertEqual(mp.read_bytes(),raw);seen.append(lang)
                    except Exception as exc:errors.append(exc)
                    finally:child.close()
                with patch('cycle_step_events_gui.EventsApp',Child):app.events_button.invoke()
                self.assertFalse(errors,errors);self.assertEqual(seen,[lang]);self.assertEqual(win.grab_current(),win)
            finally:app.close()
        forged=copy.deepcopy(snap);forged['reports'][0]['steps'][0]['excess_ticks']+=1
        with self.assertRaises(ValueError):events.scan(x,e,forged,0,1)
        with self.assertRaises(ScanCancelled):events.scan(x,e,snap,0,1,cancelled=lambda:True)
        good=events.scan(x,e,snap,0,1,limit=1)
        with open(x.path,'a') as stream:stream.write(' ')
        with self.assertRaises(ValueError):events.scan(x,e,snap,0,1)
        with self.assertRaises(ValueError):events.locate(x,good,0)


if __name__=='__main__':unittest.main()
