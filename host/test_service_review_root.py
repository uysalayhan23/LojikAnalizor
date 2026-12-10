"""Remaining P5 native LA05 acceptance; no simulated application dependencies.

Run only against the complete original host checkout plus P5 candidate.
The factory intercepts the window reference for test scheduling, not behavior.
"""
import copy
import os
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from test_service_review import fixtures
import service_report_gui


def exercise(case, root, wb, lang, a, b, c, items, capture=None, full=True):
    def wait(predicate):
        deadline = time.monotonic() + 7
        while not predicate():
            if time.monotonic() > deadline:
                raise AssertionError('P5 native navigation timeout')
            root.update()
            time.sleep(.01)
        root.update()

    def stage(index, point):
        panel = wb.service_report()
        root.update()
        case.assertIsNotNone(panel)
        panel.table.selection_set(str(index)); panel.detail(); root.update()
        panel.point_choice.current(point); panel.detail()
        previous = (wb.index, wb.page_no, tuple(wb.cursors), tuple(wb.segments))
        panel.stage_button.invoke()
        wait(lambda: wb.pending_jump is not None)
        case.assertFalse(panel.window.winfo_exists())
        case.assertEqual((wb.index, wb.page_no, tuple(wb.cursors), tuple(wb.segments)), previous)
        case.assertEqual(wb.window.grab_current(), wb.window)
        jump = wb.pending_jump
        p = items[index]['points'][point]
        case.assertEqual((jump.path, jump.sha256, jump.page, jump.tick, jump.mask, jump.state),
                         (items[index]['source']['path'], items[index]['source']['sha256'],
                          p['page_1based']-1, p['tick'], p['mask'], p['state']))
        return jump

    def applied(jump):
        case.assertIsNone(wb.pending_jump)
        case.assertIs(wb.active_jump, jump)
        case.assertEqual((str(Path(wb.index.path).resolve()), wb.page_no, tuple(wb.cursors)),
                         (jump.path, jump.page, (jump.tick, jump.tick+1)))
        case.assertTrue(any(x <= jump.tick < y and raw & jump.mask == jump.state
                            for x, y, raw in wb.segments))
        case.assertIn(jump.sha256, wb.status.cget('text'))
        case.assertTrue(wb.canvas.find_all())
        if full:
            case.assertTrue(wb.canvas.find_withtag('diagnostic_jump'))
        if capture:
            capture(wb, lang)

    original = {Path(i.path): Path(i.path).read_bytes() for i in (a,b,c)}
    wb.window.geometry('800x600+0+0'); wb.load(str(a.path)); root.update()
    if full:
        wb.section_buttons['diagnostics'].invoke(); root.update()
        case.assertTrue(wb.service_report_button.winfo_ismapped())
    for item in items:
        case.assertTrue(service_report_gui.collect(wb, item))
    basket = copy.deepcopy(wb.service_findings)
    if full:
        from wave_bookmarks import capture as capture_pair
        from wave_service import annotate
        row = capture_pair(wb.index, 0, wb.segments, 2, 4, 0, 0, 1, 0)
        wb.show_bookmarks([annotate(row, "P5 control", "Preserve measured pair")])
        saved_pairs = copy.deepcopy(wb.bookmarks)
        case.assertTrue(saved_pairs)
        pair_config = (wb.pair_mode.current(), wb.edge_mode.current(),
                       tuple(w.current() for w in wb.pair_channels),
                       tuple(w.current() for w in wb.pair_polarities))
    # Same-source apply uses the real controller, no cross-source dialog.
    j = stage(1, 1)
    with patch('tkinter.messagebox.askyesno', side_effect=AssertionError('same-source prompt')):
        wb.jump_apply.invoke(); wait(lambda: wb.worker is None)
    applied(j)
    # Cross-source decline must preserve pending ticket and current wave.
    j = stage(2, 1)
    before = (wb.index, wb.page_no, tuple(wb.cursors), wb.active_jump)
    with patch('tkinter.messagebox.askyesno', return_value=False) as confirm:
        wb.jump_apply.invoke(); root.update(); confirm.assert_called_once()
    case.assertIs(wb.pending_jump, j)
    case.assertEqual((wb.index, wb.page_no, tuple(wb.cursors), wb.active_jump), before)
    # Explicit cross-source acceptance performs real prepare and real poll.
    with patch('tkinter.messagebox.askyesno', return_value=True) as confirm:
        wb.jump_apply.invoke(); wait(lambda: wb.worker is None); confirm.assert_called_once()
    applied(j)
    # A source changed after successful staging must not move the wave.
    j = stage(3, 1); source = Path(j.path)
    before = (wb.index, wb.page_no, tuple(wb.cursors), tuple(wb.segments), wb.active_jump)
    source.write_bytes(original[source] + b'\n')
    try:
        with patch('tkinter.messagebox.askyesno', return_value=True):
            wb.jump_apply.invoke(); wait(lambda: wb.worker is None)
        case.assertIs(wb.pending_jump, j)
        case.assertEqual((wb.index, wb.page_no, tuple(wb.cursors), tuple(wb.segments), wb.active_jump), before)
        case.assertIn('differs', wb.status.cget('text').lower())
        wb.jump_discard.invoke(); root.update(); case.assertIsNone(wb.pending_jump)
    finally:
        source.write_bytes(original[source])
    case.assertEqual(wb.service_findings, basket)
    case.assertEqual({p:p.read_bytes() for p in original}, original)
    if full:
        case.assertEqual(wb.bookmarks, saved_pairs)
        case.assertEqual((wb.pair_mode.current(), wb.edge_mode.current(),
                          tuple(w.current() for w in wb.pair_channels),
                          tuple(w.current() for w in wb.pair_polarities)), pair_config)


class FullRootTests(unittest.TestCase):
    def test_real_la05_root_tr_en(self):
        import gui_la05  # Missing dependencies are an error, not skip/pass.
        from PIL import ImageGrab
        for lang in ('TR','EN'):
            with self.subTest(language=lang), tempfile.TemporaryDirectory() as tmp:
                a,b,c,items=fixtures(Path(tmp)); root=tk.Tk(); app=gui_la05.LA05App(root)
                errors=[]; callbacks=[]
                root.report_callback_exception=lambda *args:callbacks.append(args[1])
                real=gui_la05.ProtocolWorkbench
                def capture(wb, language):
                    dest=os.getenv('P5_ROOT_VISUAL_DIR')
                    if dest:
                        x,y=wb.window.winfo_rootx(),wb.window.winfo_rooty()
                        ImageGrab.grab(bbox=(x,y,x+wb.window.winfo_width(),y+wb.window.winfo_height())).save(Path(dest)/f'P5-root-{language}.png')
                def run(wb):
                    try:exercise(self,root,wb,lang,a,b,c,items,capture)
                    except BaseException as exc:errors.append(exc)
                    finally:wb.close()
                def factory(*args):
                    wb=real(*args);wb.window.after(50,lambda:run(wb));return wb
                try:
                    app.lang.set(lang);app.rebuild();root.update()
                    with patch('gui_la05.ProtocolWorkbench',side_effect=factory):
                        app.events_window()
                    if errors:raise errors[0]
                    self.assertFalse(callbacks,callbacks)
                finally:
                    for token in root.tk.splitlist(root.tk.call("after", "info")):
                        root.after_cancel(token)
                    root.destroy()


if __name__=='__main__':unittest.main()
