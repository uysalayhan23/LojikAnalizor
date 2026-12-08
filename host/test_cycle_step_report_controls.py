"""Native view-only acceptance; not an LA04 or R42 adapter test."""
import tkinter as tk
import unittest
from cycle_step_report_controls import ReportControls


class ReportControlTests(unittest.TestCase):
    def test_native_bilingual_selection_and_actions(self):
        root=tk.Tk();root.withdraw();self.addCleanup(root.destroy)
        for tr in (True,False):
            actions=[];view=ReportControls(root,tr,lambda *a:actions.append(a),lambda:actions.append('export'),lambda:actions.append('reset'));view.pack()
            row=lambda n:dict(occurrence=n,ticks=7,status='long',first=(1,n),last=(1,n+6))
            start,confirmed=row(131),row(133)
            self.assertEqual(str(view.export_button.cget('state')),'disabled')
            view.set_snapshot({'reports':[dict(points=[row(1),row(250)],onset=dict(before=None,start=start,confirmed=confirmed,threshold=3)),dict(points=[],onset=None)]})
            view.set_record(0);root.update_idletasks()
            self.assertIn('#131',view.summary.cget('text'));self.assertIn('#133',view.summary.cget('text'))
            self.assertFalse(view.select_occurrence(131));self.assertTrue(view.select_occurrence(250))
            view.which.current(1);view.point_button.invoke();view.onset_buttons['start'].invoke();view.onset_buttons['confirmed'].invoke();view.export_button.invoke()
            self.assertEqual(actions,[(0,'point',250,'last'),(0,'onset','start','last'),(0,'onset','confirmed','last'),'export'])
            self.assertEqual(str(view.onset_buttons['before'].cget('state')),'disabled')
            view.set_busy(True);view.export_button.invoke();self.assertEqual(len(actions),4)
            view.set_busy(False);view.set_record(1);self.assertEqual(str(view.point_button.cget('state')),'disabled');self.assertEqual(str(view.onset_buttons['start'].cget('state')),'disabled')
            view.set_snapshot(None);view.threshold.set('5');view.threshold.event_generate('<<ComboboxSelected>>');root.update();self.assertEqual(actions[-1],'reset')
            view.destroy()


if __name__=='__main__':unittest.main()
