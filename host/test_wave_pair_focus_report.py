"""R35 real file-backed report + actual Tk panel. Owner is a synchronous test harness.
No AST rewriting, fake production identity gate, or hardware measurement.
LA05App/ProtocolWorkbench scheduling and actual main-wave navigation are not exercised.
"""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch
import sys
import shutil

ROOT=Path(__file__).resolve().parent.parent
from event_core import Event, BASE, CHANGE, STOP, LOST, event_row
from session_index import SessionIndex
import wave_bookmarks as memory
import wave_service as service
import wave_pair_compare as comparison
import wave_pair_report as reporting
import wave_pair_report_review as inspection
import wave_pair_preview as preview
import wave_pair_cycle_focus as focus
from wave_pair_report_review_gui import PairReportReviewPanel


def write_events(path, transitions, lost=False):
    lines=[dict(type='session',version='LA04',period_us=100)]
    for i,(tick,state) in enumerate(transitions):
        lines.append(dict(event_row(Event(BASE if i==0 else CHANGE,tick,state)),sequence=i))
    lines.append(dict(event_row(Event(LOST if lost else STOP,transitions[-1][0]+3,transitions[-1][1])),sequence=len(transitions)))
    path.write_text(''.join(json.dumps(row)+'\n' for row in lines),encoding='utf-8')


def write_block(path, transitions):
    data=bytearray(1024)
    for tick,state in transitions:
        data[tick:]=bytes([state])*(1024-tick)
    path.write_text(json.dumps(dict(type='session',version='LA02'))+'\n'+json.dumps(dict(type='frame',nominal_period_us=100,samples_hex=data.hex()))+'\n',encoding='utf-8')


def create_fixture(directory):
    a,b=directory/'ref.jsonl',directory/'candidate.jsonl'
    write_events(a,[(1,0),(4,1),(5,3),(6,2),(9,3),(14,2),(17,3)])
    write_block(b,[(20,1),(21,3),(22,2),(23,3),(24,2),(27,3)])
    ia,ib=SessionIndex(str(a)),SessionIndex(str(b))
    assert ia.error is None and ib.error is None
    rows=(service.annotate(memory.capture(ia,0,ia.page(0),4,17,0,0,1,1),'ref','synthetic LA04'),
          service.annotate(memory.capture(ib,0,ib.page(0),20,27,0,0,1,1),'candidate','synthetic LA02'))
    mem=directory/'memory.json';service.export(rows,mem)
    report=directory/'report.json';reporting.report(comparison.compare(*rows),report)
    return a,b,mem,report,rows


class Owner:
    """Only owner interface is a fixture; report, file operations and panel are production code."""
    def __init__(self,root,lang,rows):
        self.window=root;self.lang=lang;self.worker=False;self.closing=False
        self.bookmarks=list(rows);self.navigation=None
        self.section_frames={'memory':ttk.Frame(root,padding=6)}
        self.section_frames['memory'].pack(fill='both',expand=True)
        self.panel=PairReportReviewPanel(self)
    def t(self,tr,en):return tr if self.lang=='TR' else en
    def bookmark_start(self,kind,operation):
        # Real operation with synchronous dispatch; production worker NOT claimed.
        result=operation(lambda:False)
        if kind=='pair_report_review':self.panel.install(result)
        elif kind=='pair_report_open':self.panel.install_navigation(result)
        else:raise AssertionError(kind)
    def confirm_pair_record(self,row):return True
    def install_pair(self,row,index,segments):
        self.navigation=(row,index,segments)


def select(panel,key):
    panel.cycle_focus_combo.current(panel.cycle_focus_options.index(key))
    panel.cycle_focus_combo.event_generate('<<ComboboxSelected>>')
    panel.owner.window.update()


class RealReportAcceptance(unittest.TestCase):
    def test_actual_report_two_real_sources_and_byte_preservation(self):
        for lang in ('TR','EN'):
            with self.subTest(lang=lang), tempfile.TemporaryDirectory() as temp:
                a,b,mem,report,rows=create_fixture(Path(temp))
                original={p:p.read_bytes() for p in (a,b,mem,report)}
                root=tk.Tk();root.geometry('800x1600+0+0')
                try:
                    owner=Owner(root,lang,rows);p=owner.panel
                    with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(report)):
                        p.open_button.invoke()
                    root.update()
                    self.assertEqual(p.result['sha256'],hashlib.sha256(original[report]).hexdigest())
                    self.assertEqual(tuple(i.version for i in p.result['comparison']['indices']),('LA04','LA02'))
                    self.assertEqual(p.result['original_rows'],rows)
                    self.assertEqual(service.read(mem),list(rows))
                    original_bounds=p.preview_bounds
                    # Real R34 cycles, nominal coordinates relative to saved A edge.
                    p.set_cursor(-200,0);p.set_cursor(1500,1);root.update()
                    select(p,(0,1));self.assertEqual(p.cycle_focus_data['ticks'],(4,6,9))
                    self.assertEqual(len(p.preview_canvas.find_withtag('cycle_boundary')),3)
                    p.cycle_fit_button.invoke();root.update()
                    self.assertEqual(p.preview_bounds,focus.fit_bounds(p.result['preview'],p.cycle_focus_data))
                    self.assertEqual((p.cursor_us,p.cursor2_us),(-200,1500))
                    p.preview_buttons['fit'].invoke();root.update();self.assertEqual(p.preview_bounds,original_bounds)
                    p.cycle_buttons[1].invoke();root.update();self.assertEqual(p.cycle_focus_data['ticks'],(9,14,17))
                    select(p,(1,1));self.assertEqual(p.cycle_focus_data['ticks'],(23,24,27))
                    # Actual report navigation re-verifies both sources, preserves selection.
                    snapshot=(p.preview_bounds,p.cursor_us,p.cursor2_us,p.cycle_index,p.cycle_focus_key)
                    with patch.object(p,'confirm_main_neighbor',return_value=True):p.navigation_buttons[1].invoke();root.update()
                    self.assertEqual((p.preview_bounds,p.cursor_us,p.cursor2_us,p.cycle_index,p.cycle_focus_key),snapshot)
                    row,index,segments=owner.navigation
                    self.assertEqual(row,rows[1]);self.assertEqual(segments,index.page(0))
                    self.assertEqual(owner.bookmarks,list(rows))
                    self.assertEqual({x:x.read_bytes() for x in original},original)
                    if '--visual' in sys.argv:
                        from PIL import ImageGrab
                        p.cycle_buttons[-1].invoke();root.update();select(p,(0,1));p.cycle_fit_button.invoke();root.update()
                        x,y=root.winfo_rootx(),root.winfo_rooty()
                        ImageGrab.grab(bbox=(x,y,x+root.winfo_width(),y+root.winfo_height())).save(ROOT/'evidence'/f'R35-real-report-{lang}.png')
                finally:root.destroy()

    def test_actual_source_or_report_mutation_invalidates_focus(self):
        for changed in ('source','report'):
            with self.subTest(changed=changed), tempfile.TemporaryDirectory() as temp:
                a,b,mem,report,rows=create_fixture(Path(temp));root=tk.Tk()
                try:
                    owner=Owner(root,'EN',rows);p=owner.panel
                    with patch('wave_pair_report_review_gui.filedialog.askopenfilename',return_value=str(report)):
                        p.open_button.invoke()
                    p.set_cursor(-200,0);p.set_cursor(1500,1);root.update();select(p,(0,1))
                    self.assertIsNotNone(p.cycle_focus_data)
                    victim=a if changed=='source' else report
                    with victim.open('ab') as f:f.write(b'\n')
                    p.cycle_fit_button.invoke();root.update()
                    self.assertIsNone(p.result);self.assertIsNone(p.cycle_focus_key)
                    self.assertFalse(p.preview_canvas.find_withtag('cycle_focus'))
                    self.assertIn('verification failed',p.detail['text'])
                    self.assertEqual(owner.bookmarks,list(rows))
                finally:root.destroy()

    def test_actual_relocation_and_lost_terminal(self):
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp);a,b,mem,report,rows=create_fixture(d)
            moved=d/'moved.jsonl';shutil.copyfile(b,moved);b.unlink()
            digest=hashlib.sha256(report.read_bytes()).hexdigest()
            with self.assertRaises(ValueError):inspection.inspect_report(str(report))
            result=inspection.inspect_report(str(report),replacements=(None,str(moved)),expected_sha256=digest)
            self.assertEqual(result['effective_paths'],(str(a),str(moved)))
            self.assertEqual(result['original_rows'],rows)
            self.assertEqual(hashlib.sha256(report.read_bytes()).hexdigest(),digest)
            # Real LOST record: closing rising edge is not an observed interval.
            lost=d/'lost.jsonl';write_events(lost,[(1,0),(4,1),(6,0),(9,1),(14,0)],lost=True)
            i=SessionIndex(str(lost));self.assertEqual(i.observed_terminal,LOST)
            row=memory.capture(i,0,i.page(0),4,9,0,0,1,1)
            m=preview.build(comparison.compare(row,rows[0]))
            interval=preview.inspect_cycles(m,m['lo'],m['hi']-1)
            self.assertEqual(interval['panels'][0]['channels'][0]['cycles']['cycles'],((4,6,9,200,300,500),))
            self.assertGreater(interval['panels'][0]['lost_us'],0)
            self.assertIsNone(focus.focus(m,interval,(0,1),1))

if __name__=='__main__':
    unittest.main(argv=[sys.argv[0]],verbosity=2)
