"""R43-R15 portable tolerance profiles and actual Workbench acceptance."""
import json
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from test_wave_bookmarks import recording
from test_wave_review import samples
import test_la08_r43_root as helper
import wave_policy as policy
import wave_review as review
import wave_service as service
import gui_la05
from pulse_search import ScanCancelled


class PolicyTests(unittest.TestCase):
    wait=helper.RootChainTests.wait

    def test_strict_profile_and_conflicts(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);k=('Sensör',0,1,1,1);other=('Sensör',0,0,1,0);pol={k:(-700,300),other:(0,0)}
            out=p/'profile.json';self.assertEqual(policy.export(pol,out),2);saved=out.read_bytes();self.assertEqual(policy.read(out),pol)
            self.assertEqual(policy.merge(pol,{k:(-700,300)}),pol)
            with self.assertRaises(ValueError):policy.merge(pol,{k:(0,300)})
            self.assertEqual(pol[k],(-700,300))
            with self.assertRaises(FileExistsError):policy.export(pol,out)
            self.assertEqual(out.read_bytes(),saved)
            with self.assertRaises(ScanCancelled):policy.export(pol,p/'cancel.json',lambda:True)
            self.assertFalse((p/'cancel.json').exists());self.assertFalse(list(p.glob('*.partial')))
            doc=json.loads(saved);bad=p/'bad.json'
            for changed in (dict(doc,period_us=True),dict(doc,schema='wrong'),dict(doc,groups=doc['groups']*2),dict(doc,groups=[dict(doc['groups'][0],ca=True)]),dict(doc,groups=[dict(doc['groups'][0],label=' ')]),dict(doc,groups=[dict(doc['groups'][0],min_us=999)]),dict(doc,groups=[dict(doc['groups'][0],extra=1)])):
                bad.write_text(json.dumps(changed));self.assertRaises(ValueError,policy.read,bad)
            bad.write_text('{"schema":"LA43-R15/1","schema":"LA43-R15/1","period_us":100,"groups":[]}');self.assertRaises(ValueError,policy.read,bad)
            bad.write_bytes(b' '* (policy.MAX_BYTES+1));self.assertRaises(ValueError,policy.read,bad)
            with self.assertRaises(ValueError):policy.merge({}, {(str(i),0,1,1,1):(0,0) for i in range(65)})
            idx=recording(p/'source.jsonl');rows=samples(idx);self.assertEqual([r['status'] for r in review.review(rows,policy.read(out))],['PASS','PASS','PASS','NOT_CONFIGURED'])
            idx.path.write_bytes(idx.path.read_bytes()+b' ')
            with self.assertRaises(ValueError):review.review(rows,policy.read(out))

    def test_native_profile_before_measurements_both_languages(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        idx=recording(p/'source.jsonl');rows=samples(idx);original=idx.path.read_bytes();source=p/'memory.json';service.export(rows,source)
        k=review.group(rows[0]);unused=('Other',7,1,6,0);pol={k:(0,300),unused:(-100,100)}
        prof=p/'profile.json';policy.export(pol,prof);conflict=p/'conflict.json';policy.export({k:(-700,300)},conflict)
        self.root=tk.Tk();app=gui_la05.LA05App(self.root);callbacks=[];self.root.report_callback_exception=lambda *a:callbacks.append(a[1])
        try:
            for lang in ('TR','EN'):
                app.lang.set(lang);app.rebuild();self.root.update();errors=[];real=gui_la05.ProtocolWorkbench
                def factory(*args):
                    wb=real(*args);wb.window.after(60,lambda:exercise(wb));return wb
                def exercise(wb):
                    try:
                        def idle():self.wait(lambda:wb.worker is None)
                        def select(i):wb.bookmark_choice.current(i);wb.bookmark_choice.event_generate('<<ComboboxSelected>>');self.root.update()
                        def load(path,key):
                            with patch('wave_bookmark_gui.filedialog.askopenfilename',return_value=str(path)):wb.bookmark_buttons[key].invoke();idle()
                        load(prof,'policy_import');self.assertEqual(wb.review_policies,pol);self.assertIn('2 / 0',wb.policy_info['text'])
                        load(source,'import');self.assertEqual(wb.review_policies,pol);self.assertIn('2 / 1',wb.policy_info['text'])
                        select(0);self.assertEqual(wb.review_min.get(),'0');self.assertEqual(wb.review_max.get(),'300')
                        wb.bookmark_buttons['review'].invoke();idle();self.assertEqual([r['status'] for r in wb.review_results],['PASS','OUTSIDE','NOT_CONFIGURED','NOT_CONFIGURED'])
                        snapshot=wb.review_results[:];load(conflict,'policy_import');self.assertEqual(wb.review_policies,pol);self.assertEqual(wb.review_results,snapshot)
                        wb.review_min.delete(0,'end');wb.review_min.insert(0,'-700')
                        with patch('wave_bookmark_gui.messagebox.askyesno',return_value=False):wb.bookmark_buttons['limits'].invoke()
                        self.assertEqual(wb.review_policies,pol)
                        with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True):wb.bookmark_buttons['limits'].invoke()
                        self.assertEqual(wb.review_policies[k],(-700,300));self.assertEqual(wb.review_results,[])
                        dest=p/(lang+'.json')
                        with patch('wave_bookmark_gui.filedialog.asksaveasfilename',return_value=str(dest)):wb.bookmark_buttons['policy_export'].invoke();idle()
                        self.assertEqual(policy.read(dest),wb.review_policies);saved=dest.read_bytes()
                        with patch('wave_bookmark_gui.filedialog.asksaveasfilename',return_value=str(dest)):wb.bookmark_buttons['policy_export'].invoke();idle()
                        self.assertEqual(dest.read_bytes(),saved)
                        with patch('wave_bookmark_gui.messagebox.askyesno',return_value=False):wb.bookmark_buttons['policy_clear'].invoke()
                        self.assertEqual(len(wb.review_policies),2)
                        with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True):wb.bookmark_buttons['policy_clear'].invoke()
                        self.assertEqual(wb.review_policies,{});load(dest,'policy_import');self.assertEqual(wb.review_policies[k],(-700,300));self.assertEqual(len(wb.bookmarks),4)
                        wb.bookmark_buttons['review'].invoke();idle();self.assertEqual([r['status'] for r in wb.review_results],['PASS','PASS','NOT_CONFIGURED','NOT_CONFIGURED']);self.assertEqual(idx.path.read_bytes(),original)
                    except BaseException as exc:errors.append(exc)
                    finally:wb.close()
                with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):self.root.nametowidget(self.root.cget('menu')).invoke(1)
                if errors:raise errors[0]
                self.assertFalse(callbacks,callbacks);self.assertIsNone(self.root.grab_current())
        finally:
            app.close();self.wait(lambda:not helper.exists(self.root))


if __name__=='__main__':unittest.main()
