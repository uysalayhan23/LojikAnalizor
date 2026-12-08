"""R43-R12 source-verified bookmarks and inline native memory acceptance."""
import json
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from event_core import Event, BASE, CHANGE, HEART, STOP, event_row
from session_index import SessionIndex
from pulse_search import fingerprint, ScanCancelled
import diagnostic_jump
import gui_la05
import wave_bookmarks as memory
import test_la08_r43_root as helper


def recording(path):
    es=[Event(BASE,1,0),Event(CHANGE,4,1),Event(CHANGE,7,3),Event(CHANGE,10,0),Event(CHANGE,14,1),Event(CHANGE,17,3),Event(CHANGE,20,0),Event(HEART,30,0),Event(STOP,31,0)]
    path.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA04',period_us=100)]+[dict(event_row(e),sequence=i) for i,e in enumerate(es)]))+'\n')
    return SessionIndex(path)


class BookmarkTests(unittest.TestCase):
    wait=helper.RootChainTests.wait

    def test_core_roundtrip_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);idx=recording(p/'a.jsonl');segments=idx.page(0);original=idx.path.read_bytes()
            rows=[memory.capture(idx,0,segments,a,b,0,1,None,None) for a,b in ((4,7),(14,7),(10,10))]
            self.assertEqual([r['us'] for r in rows],[300,-700,0]);self.assertEqual(rows[2]['kind'],'same_tick')
            self.assertEqual(rows[0]['sha256'],fingerprint(idx,lambda:False))
            self.assertEqual(memory.merge(rows,rows),rows)
            out=p/'bookmarks.json';self.assertEqual(memory.export(rows,out),3);saved=out.read_bytes();self.assertEqual(memory.read(out),rows)
            with self.assertRaises(FileExistsError):memory.export(rows,out)
            self.assertEqual(saved,out.read_bytes());self.assertEqual(original,idx.path.read_bytes())
            for update in ({'us':301},{'pa':True},{'page':1},{'a':5,'ticks':2,'us':200},{'pa':0}):
                with self.assertRaises(ValueError):memory.restore(dict(rows[0],**update))
            with self.assertRaises(ValueError):memory.capture(idx,0,segments[:-1],4,7,0,1,1,1)
            with self.assertRaises(ScanCancelled):memory.export(rows,p/'cancel.json',lambda:True)
            self.assertFalse((p/'cancel.json').exists());self.assertFalse(list(p.glob('*.partial')))
            idx.path.write_bytes(original+b' ')
            with self.assertRaises(ValueError):memory.restore(rows[0])
            with self.assertRaises(ValueError):memory.read(out)
            with self.assertRaises(ValueError):memory.export(rows,p/'stale.json')
            self.assertFalse((p/'stale.json').exists())

    def test_native_memory_both_languages(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        x=recording(p/'x.jsonl');y=recording(p/'y.jsonl');original=x.path.read_bytes()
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
                        wb.load(str(x.path));self.root.update();self.assertEqual(str(wb.bookmark_buttons['add']['state']),'disabled')
                        j=diagnostic_jump.Jump(str(x.path.resolve()),fingerprint(SessionIndex(x.path),lambda:False),0,4,255,1,1,1,'first');wb.stage_jump(j);wb.jump_apply.invoke();idle()
                        select(wb.pair_mode,1);wb.cursors=[4,7];wb.draw();wb.bookmark_buttons['add'].invoke();idle();self.assertEqual(len(wb.bookmarks),1)
                        self.assertEqual(wb.bookmarks[0]['us'],300);self.assertEqual(wb.active_jump,j)
                        wb.cursors=[14,7];wb.draw();wb.bookmark_buttons['add'].invoke();idle();self.assertEqual(len(wb.bookmarks),2)
                        select(wb.bookmark_choice,0);wb.bookmark_buttons['restore'].invoke();idle();self.assertEqual(wb.cursors,[4,7]);self.assertEqual(wb.active_jump,j);self.assertIn('+300 µs',wb.pair_info['text'])
                        dest=p/(lang+'.json')
                        with patch('wave_bookmark_gui.filedialog.asksaveasfilename',return_value=str(dest)):wb.bookmark_buttons['export'].invoke();idle()
                        self.assertTrue(dest.exists());self.assertEqual(memory.read(dest),wb.bookmarks);saved=dest.read_bytes()
                        with patch('wave_bookmark_gui.filedialog.asksaveasfilename',return_value=str(dest)):wb.bookmark_buttons['export'].invoke();idle()
                        self.assertEqual(dest.read_bytes(),saved)
                        wb.load(str(y.path));view=(wb.index,wb.page_no,wb.segments,wb.cursors[:]);select(wb.bookmark_choice,1)
                        with patch('wave_bookmark_gui.messagebox.askyesno',return_value=False) as ask:wb.bookmark_buttons['restore'].invoke();ask.assert_called_once()
                        self.assertEqual((wb.index,wb.page_no,wb.segments,wb.cursors),view)
                        with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True):wb.bookmark_buttons['restore'].invoke();idle()
                        self.assertEqual(wb.cursors,[14,7]);self.assertIn('-700 µs',wb.pair_info['text']);self.assertIsNone(wb.active_jump)
                        # Import merges verified data without changing the current recording or duplicating entries.
                        with patch('wave_bookmark_gui.filedialog.askopenfilename',return_value=str(dest)):wb.bookmark_buttons['import'].invoke();idle()
                        self.assertEqual(len(wb.bookmarks),2)
                        view=(wb.index,wb.page_no,wb.segments,wb.cursors[:]);x.path.write_bytes(original+b' ')
                        try:
                            wb.bookmark_buttons['restore'].invoke();idle();self.assertEqual((wb.index,wb.page_no,wb.segments,wb.cursors),view);self.assertIn('differs',wb.status['text'])
                            with patch('wave_bookmark_gui.filedialog.askopenfilename',return_value=str(dest)):wb.bookmark_buttons['import'].invoke();idle()
                            self.assertEqual(len(wb.bookmarks),2)
                        finally:x.path.write_bytes(original)
                        self.assertEqual(x.path.read_bytes(),original);self.assertEqual(dest.read_bytes(),saved)
                    except BaseException as exc:errors.append(exc)
                    finally:wb.close()
                with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):self.root.nametowidget(self.root.cget('menu')).invoke(1)
                if errors:raise errors[0]
                self.assertFalse(callbacks,callbacks);self.assertIsNone(self.root.grab_current())
        finally:
            app.close();self.wait(lambda:not helper.exists(self.root))


if __name__=='__main__':unittest.main()
