"""R22: real recorded source comparison and inline Tk component acceptance."""
import hashlib
import json
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch
from event_core import Event, BASE, CHANGE, HEART, STOP, event_row
from pulse_search import ScanCancelled
from session_index import SessionIndex
import wave_bookmarks as memory
import wave_service as service
import wave_pair_compare as compare
from wave_pair_compare_gui import PairComparisonPanel


def recording(path):
    events = [Event(BASE,1,0), Event(CHANGE,4,1), Event(CHANGE,7,129),
              Event(CHANGE,10,0), Event(CHANGE,14,1), Event(CHANGE,17,129),
              Event(CHANGE,20,0), Event(HEART,30,0), Event(STOP,31,0)]
    path.write_text('\n'.join(map(json.dumps, [dict(type='session', version='LA04', period_us=100)]
        + [dict(event_row(e), sequence=i) for i,e in enumerate(events)]))+'\n', encoding='utf-8')
    return SessionIndex(path)


def rows(base):
    a = recording(base/'ref.jsonl'); b = recording(base/'candidate.jsonl')
    def capture(index, x, y, ca=0, cb=7, pa=1, pb=1):
        return memory.capture(index, 0, index.page(0), x, y, ca, cb, pa, pb)
    return [capture(a,4,7), capture(b,14,7), capture(b,4,17), capture(b,10,10,0,7,0,0)]


class ComparisonTests(unittest.TestCase):
    def test_signed_and_distinct_source_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); a,b,c,d = rows(base)
            original = {p:p.read_bytes() for p in base.iterdir()}
            for ref, target, delta in ((a,b,-1000),(b,a,1000),(a,c,1000),(b,c,2000)):
                result = compare.compare(ref,target)
                self.assertEqual(result['delta_us'],delta)
                self.assertTrue(result['comparable']); self.assertEqual(result['rows'],(ref,target))
                self.assertEqual([r['sha256'] for r in result['rows']], [hashlib.sha256(original[Path(r['path'])]).hexdigest() for r in (ref,target)])
            self.assertEqual(a['sha256'],b['sha256']); self.assertNotEqual(a['path'],b['path'])
            mismatch = compare.compare(a,d)
            self.assertFalse(mismatch['comparable']); self.assertIsNone(mismatch['delta_us'])
            with self.assertRaises(ValueError): compare.compare(a,service.annotate(a,'Name','Note'))
            self.assertEqual({p:p.read_bytes() for p in base.iterdir()},original)

    def test_fail_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            a,b,_,_ = rows(Path(folder)); p = Path(a['path']); raw = p.read_bytes()
            with self.assertRaises(ScanCancelled): compare.compare(a,b,lambda:True)
            with self.assertRaises(ValueError): compare.compare(a,dict(b,us=0))
            result = compare.compare(a,b); p.write_bytes(raw+b' ')
            with self.assertRaises(ValueError): compare.check_live(result)
            with self.assertRaises(ValueError): compare.compare(a,b)
            p.write_bytes(raw)
            real = service.restore; n = 0
            def change_during_restore(row, stop):
                nonlocal n
                value = real(row,stop); n += 1
                if n == 2: p.write_bytes(raw+b' ')
                return value
            with patch('wave_service.restore', side_effect=change_during_restore):
                with self.assertRaises(ValueError): compare.compare(a,b)

    def test_inline_tk_component_both_languages(self):
        # Only the host lifecycle is a fixture; real panel, real source engines.
        with tempfile.TemporaryDirectory() as folder:
            observations = rows(Path(folder)); root = tk.Tk()
            try:
                for lang in ('TR','EN'):
                    class Owner:
                        worker=None; closing=False
                        def __init__(self):
                            self.bookmarks=list(observations); self.opened=[]
                            self.section_frames={'memory':ttk.Frame(root)}
                            self.section_frames['memory'].pack()
                            self.status=ttk.Label(root)
                        def t(self,tr,en): return tr if lang=='TR' else en
                        def bookmark_start(self,kind,fn): self.job=(kind,fn); self.worker=True; panel.refresh()
                        def open_group_pair(self,row,kind): self.opened.append((row,kind)); service.restore(row)
                    owner=Owner(); panel=PairComparisonPanel(owner); root.update()
                    self.assertIn('disabled',str(panel.run['state']))
                    for w,i in zip(panel.choices,(0,1)):
                        w.current(i); w.event_generate('<<ComboboxSelected>>'); root.update()
                    self.assertEqual(panel.selected(),tuple(observations[:2]))
                    for w,r in zip(panel.identities,observations): self.assertIn(r['sha256'],w.get()); self.assertIn(r['path'],w.get())
                    panel.run.invoke(); self.assertEqual(owner.job[0],'pair_compare'); self.assertIn('disabled',str(panel.run['state']))
                    result=owner.job[1](lambda:False); owner.worker=None; panel.install(result)
                    self.assertIn('-1000 µs',panel.detail['text']); panel.open_buttons[1].invoke()
                    self.assertEqual(owner.opened,[(observations[1],'pair_compare_open')])
                    panel.choices[1].current(3); panel.choices[1].event_generate('<<ComboboxSelected>>'); root.update()
                    self.assertIsNone(panel.result); self.assertIn('disabled',str(panel.open_buttons[0]['state']))
                    panel.run.invoke(); result=owner.job[1](lambda:False); owner.worker=None; panel.install(result)
                    self.assertIsNone(result['delta_us']); self.assertIn('hesaplanmadı' if lang=='TR' else 'not computed',panel.detail['text'])
                    # List edits invalidate, even if chosen indices are still usable.
                    owner.bookmarks[0]=service.annotate(observations[0],'new','note'); panel.refresh(); self.assertIsNone(panel.result)
                    self.assertIn('disabled',str(panel.open_buttons[0]['state']))
                    owner.section_frames['memory'].destroy(); owner.status.destroy()
            finally: root.destroy()


if __name__=='__main__': unittest.main()
