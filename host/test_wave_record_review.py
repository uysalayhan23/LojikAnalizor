"""R43-R18 source-separated group comparison and verified record-pair navigation."""
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from test_wave_bookmarks import recording
from test_wave_group_evidence import fixture,read_csv
import test_la08_r43_root as helper
import wave_service as service
import wave_review as review
import wave_policy as policy
import wave_record_review as records
import gui_la05
from pulse_search import ScanCancelled
from session_index import SessionIndex


def sources(p):
    for name in ('a','b','c'):(p/name).mkdir()
    a,b,c=(recording(p/name/'capture.jsonl') for name in ('a','b','c'))
    # A and B are byte-identical but distinct recording paths; C is a distinct valid source.
    c.path.write_bytes(c.path.read_bytes().replace(b'{"type": "session"',b'{ "type": "session"',1));c=SessionIndex(c.path)
    ra,rb,rc=fixture(a),fixture(b),fixture(c)
    rows=ra[:3]+[rb[3],rc[0]]
    return a,b,c,rows


class RecordTests(unittest.TestCase):
    wait=helper.RootChainTests.wait

    def test_distinct_sources_and_summary_csv(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a,b,c,rows=sources(p);key=review.group(rows[0]);unused=('Unused',7,1,6,0)
            pol={key:(0,300),unused:(-100,100)};snapshot=review.review(rows,pol)
            summary=records.compare(snapshot,pol,key)
            self.assertEqual(len(summary),3);self.assertEqual(summary[0]['identity'][1],summary[1]['identity'][1]);self.assertNotEqual(summary[0]['identity'][1],summary[2]['identity'][1])
            self.assertEqual([(g['count'],g['PASS'],g['OUTSIDE'],g['min'],g['max'],g['deviation']) for g in summary],[(2,1,1,-700,300,-700),(1,0,1,1300,1300,1000),(1,1,0,300,300,None)])
            self.assertEqual(summary[0]['worst'],rows[1]);self.assertEqual(summary[1]['worst'],rows[3]);self.assertIsNone(summary[2]['worst'])
            self.assertEqual(records.compare(snapshot,pol,unused),[])
            unconfigured=records.compare(snapshot,pol,review.group(rows[2]))[0];self.assertEqual((unconfigured['count'],unconfigured['NOT_CONFIGURED'],unconfigured['deviation']),(1,1,None))
            with self.assertRaises(ValueError):records.compare(snapshot,{key:(-700,300)},key)
            out=p/'records.csv';self.assertEqual(records.report(rows,pol,key,out),3);table=read_csv(out)
            self.assertEqual(tuple(table[0]),records.HEADER);self.assertEqual(len(table[0]),23)
            self.assertEqual([(r['count'],r['pass_count'],r['outside_count'],r['worst_signed_deviation_us']) for r in table],[('2','1','1','-700'),('1','0','1','1000'),('1','1','0','')])
            self.assertEqual([r['source_path'] for r in table],[str(x.path) for x in (a,b,c)])
            self.assertEqual([r['source_sha256'] for r in table],[g['identity'][1] for g in summary]);self.assertEqual((table[1]['worst_a_tick'],table[1]['worst_b_tick']),('4','17'))
            saved=out.read_bytes()
            with self.assertRaises(FileExistsError):records.report(rows,pol,key,out)
            with self.assertRaises(ValueError):records.report(rows,pol,unused,p/'empty.csv')
            with self.assertRaises(ScanCancelled):records.report(rows,pol,key,p/'cancel.csv',lambda:True)
            b.path.write_bytes(b.path.read_bytes()+b' ')
            with self.assertRaises(ValueError):records.report(rows,pol,key,p/'stale.csv')
            self.assertEqual(saved,out.read_bytes());self.assertFalse(any((p/n).exists() for n in ('empty.csv','cancel.csv','stale.csv')));self.assertFalse(list(p.glob('*.partial')))

    def test_native_record_comparison_both_languages(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        a,b,c,rows=sources(p);original=b.path.read_bytes();key=review.group(rows[0]);unused=('Unused',7,1,6,0)
        source=p/'memory.json';service.export(rows,source);prof=p/'profile.json';policy.export({key:(0,300),unused:(-100,100)},prof)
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
                        load(prof,'policy_import');load(source,'import');self.assertEqual(wb.record_rows,[]);self.assertFalse(wb.record_bar.winfo_manager())
                        wb.load(str(a.path));wb.bookmark_buttons['review'].invoke();idle();group_select(unused)
                        self.assertEqual(wb.record_rows,[]);self.assertFalse(wb.record_bar.winfo_manager());group_select(key)
                        self.assertEqual(len(wb.record_rows),3);self.assertTrue(wb.record_bar.winfo_manager());self.assertIn('P/O/N=1/1/0',wb.record_detail['text']);self.assertIn(str(a.path),wb.record_identity.get())
                        self.assertEqual(wb.selected_record_pair()['row'],rows[1]);select(wb.record_pair,0);wb.bookmark_buttons['record_open'].invoke();idle()
                        self.assertEqual(wb.cursors,[4,7]);self.assertEqual(wb.bookmark_selection(),rows[0]);select(wb.record_choice,1)
                        self.assertIn('Δ=+1000 µs',wb.record_detail['text']);self.assertIn(str(b.path),wb.record_identity.get());self.assertIn(rows[3]['sha256'],wb.record_identity.get())
                        view=(wb.index,wb.page_no,wb.segments,wb.cursors[:])
                        with patch('wave_bookmark_gui.messagebox.askyesno',return_value=False):wb.bookmark_buttons['record_open'].invoke()
                        self.assertEqual((wb.index,wb.page_no,wb.segments,wb.cursors),view)
                        with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True):wb.bookmark_buttons['record_open'].invoke();idle()
                        self.assertEqual(Path(wb.index.path),b.path);self.assertEqual(wb.cursors,[4,17]);self.assertEqual(wb.bookmark_selection(),rows[3]);self.assertEqual(wb.selected_record()['identity'][0],str(b.path))
                        dest=p/(lang+'.csv')
                        with patch('wave_bookmark_gui.filedialog.asksaveasfilename',return_value=str(dest)):wb.bookmark_buttons['record_csv'].invoke();idle()
                        self.assertEqual(len(read_csv(dest)),3);self.assertEqual(wb.bookmarks,rows)
                        view=(wb.index,wb.page_no,wb.segments,wb.cursors[:]);b.path.write_bytes(original+b' ')
                        try:
                            wb.bookmark_buttons['record_open'].invoke();idle();self.assertEqual((wb.index,wb.page_no,wb.segments,wb.cursors),view);self.assertEqual(wb.record_rows,[]);self.assertFalse(wb.record_bar.winfo_manager())
                        finally:b.path.write_bytes(original)
                        self.assertEqual(b.path.read_bytes(),original);wb.bookmark_buttons['review'].invoke();idle();group_select(key);self.assertEqual(len(wb.record_rows),3)
                        select(wb.bookmark_choice,0);wb.bookmark_buttons['clear_limits'].invoke();self.assertEqual(wb.record_rows,[])
                    except BaseException as exc:errors.append(exc)
                    finally:wb.close()
                with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):self.root.nametowidget(self.root.cget('menu')).invoke(1)
                if errors:raise errors[0]
                self.assertFalse(callbacks,callbacks);self.assertIsNone(self.root.grab_current())
        finally:
            app.close();self.wait(lambda:not helper.exists(self.root))


if __name__=='__main__':unittest.main()
