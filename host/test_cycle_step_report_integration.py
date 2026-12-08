"""R43-R2 real native R43 parent, LA04 files, R42 model and full CSV."""
import csv
import json
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from event_core import Event, BASE, CHANGE, HEART, STOP, event_row
from session_index import SessionIndex
import multi_cycle_reference as multi
from cycle_step_timing_gui import StepTimingApp
from cycle_step_report_gui import ReportTrendApp


def recording(path, pairs, prefix=1):
    states=[2]*prefix+[s for a,b in pairs for s in [0]*a+[1]*b]+[0,2]
    events=[Event(BASE,1,states[0])]
    for i,s in enumerate(states[1:],2):events.append(Event(CHANGE if s!=events[-1].state else HEART,i,s))
    events.append(Event(STOP,len(states)+1,states[-1]))
    rows=[dict(type='session',version='LA04',period_us=100)]
    rows.extend(dict(event_row(e),sequence=i) for i,e in enumerate(events))
    path.write_text('\n'.join(map(json.dumps,rows))+'\n',encoding='utf-8')
    return SessionIndex(path)


class ReportIntegrationTests(unittest.TestCase):
    def wait(self,app):
        deadline=time.monotonic()+12
        while app.job and time.monotonic()<deadline:self.root.update();time.sleep(.01)
        self.assertIsNone(app.job,app.info.cget('text'));self.root.update()

    def test_r43_menu_real_graph_onset_csv_both_languages(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        a=recording(p/'a.jsonl',[(2,8),(4,6)]);b=recording(p/'b.jsonl',[(6,4)])
        x=recording(p/'x.jsonl',[(4,6)]*130+[(7,3),(8,2),(9,1)]+[(4,6)]*130,126)
        y=recording(p/'y.jsonl',[(4,6)]*10)
        model=multi.learn([a,b],'R43-R2',3,0);mp=p/'model.json';multi.save(mp,model);raw=mp.read_bytes();model=multi.load(mp)
        self.root=tk.Tk();self.root.withdraw();self.addCleanup(self.root.destroy)
        for lang in ('TR','EN'):
            win=tk.Toplevel(self.root);app=StepTimingApp(win,lang,model,(a.path,b.path),x.path);errors=[];seen=[]
            try:
                self.assertEqual(str(app.report_button.cget('state')),'disabled')
                app.analyze_button.invoke();self.wait(app);self.assertIsNotNone(app.result,app.info.cget('text'))
                self.assertEqual(str(app.report_button.cget('state')),'normal');self.assertEqual(str(app.trend_button.cget('state')),'normal');win.grab_set()
                class Child(ReportTrendApp):
                    def __init__(child,*args):
                        super().__init__(*args);child.root.after(60,lambda:exercise(child))
                def exercise(child):
                    try:
                        self.assertEqual(child.tr,lang=='TR')
                        with patch('cycle_step_trend_gui.filedialog.askopenfilenames',return_value=(str(x.path),str(y.path))):child.choose_button.invoke()
                        child.run_button.invoke();self.wait(child);self.assertIsNotNone(child.result,child.info.cget('text'))
                        r=child.result['reports'][0];o=r['onset'];self.assertEqual((r['n'],len(r['points']),o['start']['occurrence'],o['confirmed']['occurrence']),(263,200,131,133))
                        self.assertEqual(o['start']['first'][1],1427);self.assertEqual(o['confirmed']['first'][1],1447)
                        self.assertFalse(child.report_controls.select_occurrence(131));self.assertTrue(child.graph.find_withtag('onset_marker'))
                        # Real click at retained rank 250, not a direct worker call.
                        item=next(k for k,v in child.point_items.items() if v==(0,250));x0,y0,x1,y1=child.graph.coords(item)
                        child.graph.event_generate('<Button-1>',x=round((x0+x1)/2),y=round((y0+y1)/2));self.wait(child)
                        row=next(v for v in r['points'] if v['occurrence']==250)
                        self.assertEqual(child.wave[:2],row['first']);self.assertTrue(child.canvas.find_all())
                        child.report_controls.which.current(1);child.report_controls.onset_buttons['start'].invoke();self.wait(child);self.assertEqual(child.wave[:2],o['start']['last'])
                        child.report_controls.onset_buttons['confirmed'].invoke();self.wait(child);self.assertEqual(child.wave[:2],o['confirmed']['last'])
                        out=p/(lang+'.csv')
                        with patch('cycle_step_report_gui.filedialog.asksaveasfilename',return_value=str(out)):child.report_controls.export_button.invoke()
                        self.wait(child);self.assertTrue(out.exists(),child.info.cget('text'));original=out.read_bytes()
                        with out.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
                        obs=[v for v in rows if v['kind']=='observation'];self.assertEqual(len(obs),273)
                        self.assertEqual([int(v['occurrence']) for v in obs if v['record']=='1'],list(range(1,264)))
                        self.assertEqual([v['first_tick'] for v in rows if v['kind']=='onset_start'],['1427'])
                        with patch('cycle_step_report_gui.filedialog.asksaveasfilename',return_value=str(out)):child.report_controls.export_button.invoke()
                        self.wait(child);self.assertEqual(out.read_bytes(),original)
                        self.assertFalse(list(p.glob('*.partial')));self.assertEqual(mp.read_bytes(),raw)
                        seen.append(lang)
                    except Exception as e:errors.append(e)
                    finally:child.close()
                with patch('cycle_step_report_gui.ReportTrendApp',Child):app.report_button.invoke()
                self.assertFalse(errors,errors);self.assertEqual(seen,[lang]);self.assertEqual(win.grab_current(),win)
            finally:app.close()


if __name__=='__main__':unittest.main()
