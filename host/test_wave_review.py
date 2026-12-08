"""R43-R14 verified tolerance review and inline native controls."""
import csv
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from test_wave_bookmarks import recording
import test_la08_r43_root as helper
import wave_bookmarks as base
import wave_service as service
import wave_review as review
import gui_la05
from pulse_search import ScanCancelled


def samples(idx):
    return [service.annotate(base.capture(idx,0,idx.page(0),a,b,0,1,None,None),label,'Nominal')
            for a,b,label in ((4,7,'Sensör'),(14,7,'Sensör'),(10,10,'Sensör'))]+[base.capture(idx,0,idx.page(0),4,17,0,1,None,None)]


class ReviewTests(unittest.TestCase):
    wait=helper.RootChainTests.wait

    def test_verified_groups_bounds_and_csv(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);idx=recording(p/'source.jsonl');rows=samples(idx);original=idx.path.read_bytes()
            key=review.group(rows[0]);self.assertEqual(review.group(rows[1]),key);self.assertNotEqual(review.group(rows[2]),key)
            policy={key:review.limits(-700,300)}
            self.assertEqual([r['status'] for r in review.review(rows,policy)],['PASS','PASS','NOT_CONFIGURED','NOT_CONFIGURED'])
            policy[key]=review.limits(0,300)
            self.assertEqual([r['status'] for r in review.review(rows,policy)],['PASS','OUTSIDE','NOT_CONFIGURED','NOT_CONFIGURED'])
            for lo,hi in ((1,-1),(True,10),(0,review.BOUND+1)):
                with self.assertRaises(ValueError):review.limits(lo,hi)
            out=p/'review.csv';self.assertEqual(review.report(rows,policy,out),4)
            with out.open(encoding='utf-8-sig',newline='') as f:table=list(csv.DictReader(f))
            self.assertEqual(tuple(table[0]),review.HEADER);self.assertEqual(len(table[0]),21)
            self.assertEqual([r['review_status'] for r in table],['PASS','OUTSIDE','NOT_CONFIGURED','NOT_CONFIGURED'])
            self.assertEqual((table[0]['min_nominal_us'],table[0]['max_nominal_us'],table[0]['source_sha256']),('0','300',rows[0]['sha256']))
            self.assertEqual(table[2]['min_nominal_us'],'');self.assertEqual(table[1]['nominal_us'],'-700')
            saved=out.read_bytes()
            with self.assertRaises(FileExistsError):review.report(rows,policy,out)
            with self.assertRaises(ScanCancelled):review.review(rows,policy,lambda:True)
            with self.assertRaises(ScanCancelled):review.report(rows,policy,p/'cancel.csv',lambda:True)
            idx.path.write_bytes(original+b' ')
            with self.assertRaises(ValueError):review.review(rows,policy)
            with self.assertRaises(ValueError):review.report(rows,policy,p/'stale.csv')
            self.assertEqual(out.read_bytes(),saved);self.assertFalse((p/'cancel.csv').exists());self.assertFalse((p/'stale.csv').exists());self.assertFalse(list(p.glob('*.partial')))

    def test_native_review_both_languages(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        idx=recording(p/'source.jsonl');rows=samples(idx);original=idx.path.read_bytes();source=p/'memory.json';service.export(rows,source)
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
                        wb.load(str(idx.path));self.root.update();view=(wb.index,wb.page_no,wb.segments,wb.cursors[:]);self.assertEqual(str(wb.bookmark_buttons['review']['state']),'disabled')
                        with patch('wave_bookmark_gui.filedialog.askopenfilename',return_value=str(source)):wb.bookmark_buttons['import'].invoke();idle()
                        select(0);self.assertIn('Sensör',wb.review_group['text']);self.assertIn('CH1↑→CH2↑',wb.review_group['text'])
                        wb.review_min.insert(0,'0');wb.review_max.insert(0,'300');wb.bookmark_buttons['limits'].invoke();self.assertEqual(wb.review_policies,{review.group(rows[0]):(0,300)})
                        wb.bookmark_buttons['review'].invoke();idle();self.assertEqual([r['status'] for r in wb.review_results],['PASS','OUTSIDE','NOT_CONFIGURED','NOT_CONFIGURED']);self.assertIn('PASS: 1',wb.review_info['text'])
                        select(1);self.assertIn('-700 µs: OUTSIDE',wb.review_info['text']);self.assertEqual(wb.review_min.get(),'0')
                        select(2);self.assertEqual(wb.review_min.get(),'');self.assertIn('0 µs: NOT_CONFIGURED',wb.review_info['text'])
                        select(3);self.assertEqual(str(wb.bookmark_buttons['limits']['state']),'disabled')
                        dest=p/(lang+'.csv')
                        with patch('wave_bookmark_gui.filedialog.asksaveasfilename',return_value=str(dest)):wb.bookmark_buttons['review_csv'].invoke();idle()
                        with dest.open(encoding='utf-8-sig',newline='') as f:self.assertEqual([r['review_status'] for r in csv.DictReader(f)],['PASS','OUTSIDE','NOT_CONFIGURED','NOT_CONFIGURED'])
                        select(0);wb.bookmark_buttons['clear_limits'].invoke();self.assertEqual(wb.review_results,[]);self.assertEqual(wb.review_policies,{})
                        wb.bookmark_buttons['review'].invoke();idle();self.assertEqual([r['status'] for r in wb.review_results],['NOT_CONFIGURED']*4)
                        wb.bookmark_note.delete(0,'end');wb.bookmark_note.insert(0,'Yeni not');wb.bookmark_buttons['annotate'].invoke();self.assertEqual(wb.review_results,[])
                        self.assertEqual((wb.index,wb.page_no,wb.segments,wb.cursors),view);self.assertEqual(idx.path.read_bytes(),original)
                    except BaseException as exc:errors.append(exc)
                    finally:wb.close()
                with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):self.root.nametowidget(self.root.cget('menu')).invoke(1)
                if errors:raise errors[0]
                self.assertFalse(callbacks,callbacks);self.assertIsNone(self.root.grab_current())
        finally:
            app.close();self.wait(lambda:not helper.exists(self.root))


if __name__=='__main__':unittest.main()
