"""R43-R17 actual saved-pair ranking, group CSV and native navigation."""
import csv
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from test_wave_bookmarks import recording
from test_wave_review import samples
import test_la08_r43_root as helper
import wave_service as service
import wave_review as review
import wave_policy as policy
import wave_group_evidence as evidence
import gui_la05
from pulse_search import ScanCancelled


def fixture(idx):
    rows=samples(idx);rows[3]=service.annotate(rows[3],'Sensör','Extra observed pair')
    return rows


def read_csv(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))


class EvidenceTests(unittest.TestCase):
    wait=helper.RootChainTests.wait

    def test_ranked_group_csv_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);idx=recording(p/'source.jsonl');rows=fixture(idx);original=idx.path.read_bytes()
            key=review.group(rows[0]);unused=('Other',7,1,6,0);pol={key:(0,300),unused:(-100,100)}
            results=review.review(rows,pol);rank=evidence.rank(results,pol,key)
            self.assertEqual([(r['rank'],r['ordinal'],r['deviation']) for r in rank],[(1,3,1000),(2,1,-700)])
            self.assertEqual(evidence.rank(results,pol,unused),[])
            ties={key:(-200,-200)}
            self.assertEqual([r['ordinal'] for r in evidence.rank(review.review(rows,ties),ties,key)],[3,0,1])
            with self.assertRaises(ValueError):evidence.rank(results,ties,key)
            out=p/'group.csv';self.assertEqual(evidence.report(rows,pol,key,out),4);table=read_csv(out)
            self.assertEqual(tuple(table[0]),evidence.HEADER);self.assertEqual(len(table[0]),30)
            self.assertEqual([r['row_type'] for r in table],['SUMMARY','OUTSIDE','OUTSIDE','OBSERVED'])
            self.assertEqual((table[0]['count'],table[0]['pass_count'],table[0]['outside_count'],table[0]['observed_min_us'],table[0]['observed_max_us']),('3','1','2','-700','1300'))
            self.assertEqual([(r['outside_rank'],r['signed_deviation_us'],r['nominal_us']) for r in table[1:]], [('1','1000','1300'),('2','-700','-700'),('','','300')])
            self.assertTrue(all(r['source_sha256']==rows[0]['sha256'] and r['page_1based']=='1' for r in table[1:]))
            empty=p/'empty.csv';self.assertEqual(evidence.report(rows,pol,unused,empty),1);r=read_csv(empty)[0];self.assertEqual((r['count'],r['observed_min_us'],r['source_sha256']),('0','',''))
            saved=out.read_bytes()
            with self.assertRaises(FileExistsError):evidence.report(rows,pol,key,out)
            with self.assertRaises(ScanCancelled):evidence.report(rows,pol,key,p/'cancel.csv',lambda:True)
            idx.path.write_bytes(original+b' ')
            with self.assertRaises(ValueError):evidence.report(rows,pol,key,p/'stale.csv')
            self.assertEqual(out.read_bytes(),saved);self.assertFalse((p/'cancel.csv').exists());self.assertFalse((p/'stale.csv').exists());self.assertFalse(list(p.glob('*.partial')))

    def test_native_ranked_navigation_both_languages(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        idx=recording(p/'source.jsonl');other=recording(p/'other.jsonl');rows=fixture(idx);original=idx.path.read_bytes()
        source=p/'memory.json';service.export(rows,source);key=review.group(rows[0]);unused=('Other',7,1,6,0);prof=p/'profile.json';policy.export({key:(0,300),unused:(-100,100)},prof)
        self.root=tk.Tk();app=gui_la05.LA05App(self.root);callbacks=[];self.root.report_callback_exception=lambda *a:callbacks.append(a[1])
        try:
            for lang in ('TR','EN'):
                app.lang.set(lang);app.rebuild();self.root.update();errors=[];real=gui_la05.ProtocolWorkbench
                def factory(*args):
                    wb=real(*args);wb.window.after(60,lambda:exercise(wb));return wb
                def exercise(wb):
                    try:
                        def idle():self.wait(lambda:wb.worker is None)
                        def load(path,k):
                            with patch('wave_bookmark_gui.filedialog.askopenfilename',return_value=str(path)):wb.bookmark_buttons[k].invoke();idle()
                        def select(w,i):w.current(i);w.event_generate('<<ComboboxSelected>>');self.root.update()
                        def group_select(k):select(wb.group_choice,next(i for i,g in enumerate(wb.group_rows) if g['key']==k))
                        load(prof,'policy_import');load(source,'import');self.assertEqual(wb.outside_rows,[])
                        wb.load(str(other.path));wb.bookmark_buttons['review'].invoke();idle();group_select(unused)
                        self.assertEqual(wb.outside_rows,[]);self.assertEqual(str(wb.bookmark_buttons['ranked']['state']),'disabled')
                        group_select(key);self.assertEqual([r['deviation'] for r in wb.outside_rows],[1000,-700]);select(wb.outside_choice,1)
                        view=(wb.index,wb.page_no,wb.segments,wb.cursors[:])
                        with patch('wave_bookmark_gui.messagebox.askyesno',return_value=False):wb.bookmark_buttons['ranked'].invoke()
                        self.assertEqual((wb.index,wb.page_no,wb.segments,wb.cursors),view)
                        with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True):wb.bookmark_buttons['ranked'].invoke();idle()
                        self.assertEqual(Path(wb.index.path),idx.path);self.assertEqual(wb.cursors,[14,7]);self.assertEqual(wb.bookmark_selection(),rows[1]);self.assertEqual(wb.selected_outside()['rank'],2)
                        select(wb.outside_choice,0);wb.bookmark_buttons['ranked'].invoke();idle();self.assertEqual(wb.cursors,[4,17]);self.assertIn('+1300 µs',wb.pair_info['text'])
                        dest=p/(lang+'.csv')
                        with patch('wave_bookmark_gui.filedialog.asksaveasfilename',return_value=str(dest)):wb.bookmark_buttons['group_csv'].invoke();idle()
                        self.assertEqual([r['row_type'] for r in read_csv(dest)],['SUMMARY','OUTSIDE','OUTSIDE','OBSERVED'])
                        self.assertEqual(wb.bookmarks,rows);view=(wb.index,wb.page_no,wb.segments,wb.cursors[:]);idx.path.write_bytes(original+b' ')
                        try:
                            wb.bookmark_buttons['ranked'].invoke();idle();self.assertEqual((wb.index,wb.page_no,wb.segments,wb.cursors),view);self.assertEqual(wb.outside_rows,[]);self.assertEqual(wb.group_rows,[])
                        finally:idx.path.write_bytes(original)
                        self.assertEqual(idx.path.read_bytes(),original);wb.bookmark_buttons['review'].invoke();idle();group_select(key);self.assertEqual(len(wb.outside_rows),2)
                        select(wb.bookmark_choice,0);wb.bookmark_buttons['clear_limits'].invoke();self.assertEqual(wb.outside_rows,[])
                    except BaseException as exc:errors.append(exc)
                    finally:wb.close()
                with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):self.root.nametowidget(self.root.cget('menu')).invoke(1)
                if errors:raise errors[0]
                self.assertFalse(callbacks,callbacks);self.assertIsNone(self.root.grab_current())
        finally:
            app.close();self.wait(lambda:not helper.exists(self.root))


if __name__=='__main__':unittest.main()
