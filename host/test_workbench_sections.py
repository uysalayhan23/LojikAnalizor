"""R43-R19 actual bounded native layout, preserved controls and review navigation."""
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from test_wave_record_review import sources
import test_la08_r43_root as helper
import wave_service as service
import wave_review as review
import wave_policy as policy
import gui_la05


class SectionTests(unittest.TestCase):
    wait=helper.RootChainTests.wait

    def test_native_collapsible_sections_and_resize(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        a,b,c,rows=sources(p);source=p/'memory.json';service.export(rows,source)
        key=review.group(rows[0]);prof=p/'profile.json';policy.export({key:(0,300)},prof)
        self.root=tk.Tk();app=gui_la05.LA05App(self.root);callbacks=[];self.root.report_callback_exception=lambda *a:callbacks.append(a[1])
        try:
            for lang in ('TR','EN'):
                app.lang.set(lang);app.rebuild();self.root.update();errors=[];real=gui_la05.ProtocolWorkbench
                def factory(*args):
                    wb=real(*args);wb.window.after(60,lambda:exercise(wb));return wb
                def exercise(wb):
                    try:
                        def idle():self.wait(lambda:wb.worker is None)
                        def select(w,i):w.current(i);w.event_generate('<<ComboboxSelected>>');self.root.update()
                        def show(k):
                            if wb.section_active!=k:wb.section_buttons[k].invoke();self.root.update()
                            self.assertEqual(wb.section_active,k);self.assertTrue(wb.section_frames[k].winfo_ismapped())
                            self.assertEqual(sum(f.winfo_ismapped() for f in wb.section_frames.values()),1)
                        def load(path,k):
                            with patch('wave_bookmark_gui.filedialog.askopenfilename',return_value=str(path)):wb.bookmark_buttons[k].invoke();idle()
                        wb.window.geometry('800x600');wb.load(str(a.path));self.root.update()
                        self.assertIsNone(wb.section_active);self.assertFalse(wb.section_panel.winfo_ismapped())
                        closed=wb.canvas.winfo_height();self.assertGreaterEqual(closed,300)
                        show('diagnostics');self.assertGreaterEqual(wb.canvas.winfo_height(),150)
                        self.assertTrue(wb.page_count.winfo_ismapped());self.assertTrue(all(w.winfo_ismapped() for w in wb.section_buttons.values()))
                        # Reach the last diagnostic row and right-hand controls through actual scrollbars.
                        wb.section_view.yview_moveto(1);wb.section_view.xview_moveto(1);self.root.update()
                        self.assertAlmostEqual(wb.section_view.yview()[1],1);self.assertAlmostEqual(wb.section_view.xview()[1],1)
                        show('edges');select(wb.pair_mode,1);select(wb.pair_channels[0],0);select(wb.pair_channels[1],1)
                        wb.cursors=[4,7];wb.draw();self.root.update();self.assertIn('+300 µs',wb.pair_info['text'])
                        wb.wave_buttons['in'].invoke();v=wb.current_view();saved=(wb.segments,wb.cursors[:],v.lo,v.hi)
                        show('memory');load(source,'import');show('review');load(prof,'policy_import');wb.bookmark_buttons['review'].invoke();idle()
                        show('evidence');select(wb.group_choice,next(i for i,g in enumerate(wb.group_rows) if g['key']==key));select(wb.record_choice,1)
                        self.assertEqual(wb.selected_record()['identity'][0],str(b.path));self.assertTrue(wb.record_bar.winfo_ismapped());pair=wb.selected_record_pair()
                        show('edges');self.assertEqual((wb.segments,wb.cursors,v.lo,v.hi),saved);self.assertEqual(wb.pair_mode.current(),1)
                        show('evidence');self.assertEqual(wb.selected_record_pair(),pair)
                        wb.section_buttons['evidence'].invoke();self.root.update();self.assertIsNone(wb.section_active);self.assertGreaterEqual(wb.canvas.winfo_height(),300)
                        show('evidence');self.assertEqual(wb.selected_record_pair(),pair)
                        with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True):wb.bookmark_buttons['record_open'].invoke();idle()
                        self.assertEqual(Path(wb.index.path),b.path);self.assertEqual(wb.cursors,[4,17]);self.assertIn('+1300 µs',wb.pair_info['text'])
                        for width,height in ((1024,720),(800,600)):
                            wb.window.geometry(f'{width}x{height}');self.root.update()
                            for k in wb.section_frames:
                                show(k);self.assertGreaterEqual(wb.canvas.winfo_height(),150,(lang,k,wb.canvas.winfo_height()))
                                self.assertTrue(all(w.winfo_ismapped() for w in (wb.status,wb.info,wb.pair_info,wb.wave_scroll)))
                                self.assertLessEqual(wb.section_view.winfo_height(),min(200,height//3));self.assertTrue(wb.canvas.winfo_ismapped())
                                for i in range(1,9):self.assertTrue(wb.canvas.find_withtag(f'channel_{i}'))
                        self.assertEqual(wb.bookmarks,rows);self.assertEqual(wb.selected_record_pair(),pair)
                    except BaseException as exc:errors.append(exc)
                    finally:wb.close()
                with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):self.root.nametowidget(self.root.cget('menu')).invoke(1)
                if errors:raise errors[0]
                self.assertFalse(callbacks,callbacks);self.assertIsNone(self.root.grab_current())
        finally:
            app.close();self.wait(lambda:not helper.exists(self.root))


if __name__=='__main__':unittest.main()
