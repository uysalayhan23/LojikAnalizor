"""R43-R16 verified group summaries and source-safe worst-pair navigation."""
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
import wave_group_review as groups
import gui_la05


class GroupTests(unittest.TestCase):
    wait=helper.RootChainTests.wait

    def test_summary_exact_groups_and_signed_deviation(self):
        with tempfile.TemporaryDirectory() as d:
            idx=recording(Path(d)/'source.jsonl');rows=samples(idx)
            key=review.group(rows[0]);unused=('Other',7,1,6,0)
            pol={key:(0,300),unused:(-100,100)}
            results=review.review(rows,pol);summary={g['key']:g for g in groups.summarize(results,pol)}
            g=summary[key]
            self.assertEqual((g['count'],g['PASS'],g['OUTSIDE'],g['NOT_CONFIGURED'],g['min'],g['max'],g['deviation']),(2,1,1,0,-700,300,-700))
            self.assertEqual(g['worst'],rows[1]);self.assertEqual(summary[unused]['count'],0);self.assertIsNone(summary[unused]['min']);self.assertIsNone(summary[unused]['worst'])
            for row in rows[2:]:
                g=summary[review.group(row)];self.assertEqual(g['NOT_CONFIGURED'],1);self.assertIsNone(g['deviation'])
            pol[key]=(-700,0);g=next(g for g in groups.summarize(review.review(rows,pol),pol) if g['key']==key)
            self.assertEqual(g['deviation'],300);self.assertEqual(g['worst'],rows[0])
            pol[key]=(-200,-200);g=next(g for g in groups.summarize(review.review(rows,pol),pol) if g['key']==key)
            self.assertEqual(g['deviation'],500);self.assertEqual(g['worst'],rows[0])
            with self.assertRaises(ValueError):groups.summarize(results,pol)
            idx.path.write_bytes(idx.path.read_bytes()+b' ')
            with self.assertRaises(ValueError):review.review(rows,pol)

    def test_native_summary_and_worst_navigation(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        idx=recording(p/'source.jsonl');other=recording(p/'other.jsonl');rows=samples(idx);original=idx.path.read_bytes()
        source=p/'memory.json';service.export(rows,source)
        key=review.group(rows[0]);unused=('Other',7,1,6,0);prof=p/'profile.json';policy.export({key:(0,300),unused:(-100,100)},prof)
        self.root=tk.Tk();app=gui_la05.LA05App(self.root);callbacks=[];self.root.report_callback_exception=lambda *a:callbacks.append(a[1])
        try:
            for lang in ('TR','EN'):
                app.lang.set(lang);app.rebuild();self.root.update();errors=[];real=gui_la05.ProtocolWorkbench
                def factory(*args):
                    wb=real(*args);wb.window.after(60,lambda:exercise(wb));return wb
                def exercise(wb):
                    try:
                        def idle():self.wait(lambda:wb.worker is None)
                        def load(path,key):
                            with patch('wave_bookmark_gui.filedialog.askopenfilename',return_value=str(path)):wb.bookmark_buttons[key].invoke();idle()
                        def group_select(key):
                            i=next(i for i,g in enumerate(wb.group_rows) if g['key']==key);wb.group_choice.current(i);wb.group_choice.event_generate('<<ComboboxSelected>>');self.root.update()
                        load(prof,'policy_import');load(source,'import');self.assertEqual(wb.group_rows,[])
                        wb.load(str(other.path));self.root.update();wb.bookmark_buttons['review'].invoke();idle();self.assertEqual(len(wb.group_rows),4)
                        group_select(unused);self.assertEqual(str(wb.bookmark_buttons['worst']['state']),'disabled');self.assertIn('Gözlenen ölçüm yok' if wb.tr else 'No observed pairs',wb.group_detail['text'])
                        group_select(key);self.assertIn('P/O/N=1/1/0',wb.group_detail['text']);self.assertIn('Δ=-700 µs',wb.group_detail['text'])
                        view=(wb.index,wb.page_no,wb.segments,wb.cursors[:])
                        with patch('wave_bookmark_gui.messagebox.askyesno',return_value=False):wb.bookmark_buttons['worst'].invoke()
                        self.assertEqual((wb.index,wb.page_no,wb.segments,wb.cursors),view)
                        with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True):wb.bookmark_buttons['worst'].invoke();idle()
                        self.assertEqual(Path(wb.index.path),idx.path);self.assertEqual(wb.cursors,[14,7]);self.assertEqual(wb.bookmark_selection(),rows[1]);self.assertIn('-700 µs',wb.pair_info['text'])
                        self.assertEqual(wb.selected_group()['key'],key)
                        view=(wb.index,wb.page_no,wb.segments,wb.cursors[:]);idx.path.write_bytes(original+b' ')
                        try:
                            wb.bookmark_buttons['worst'].invoke();idle();self.assertEqual((wb.index,wb.page_no,wb.segments,wb.cursors),view);self.assertEqual(wb.group_rows,[]);self.assertEqual(str(wb.bookmark_buttons['worst']['state']),'disabled')
                        finally:idx.path.write_bytes(original)
                        self.assertEqual(wb.bookmarks,rows);self.assertEqual(idx.path.read_bytes(),original)
                        wb.bookmark_buttons['review'].invoke();idle();group_select(key);wb.bookmark_buttons['clear_limits'].invoke();self.assertEqual(wb.group_rows,[])
                    except BaseException as exc:errors.append(exc)
                    finally:wb.close()
                with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):self.root.nametowidget(self.root.cget('menu')).invoke(1)
                if errors:raise errors[0]
                self.assertFalse(callbacks,callbacks);self.assertIsNone(self.root.grab_current())
        finally:
            app.close();self.wait(lambda:not helper.exists(self.root))


if __name__=='__main__':unittest.main()
