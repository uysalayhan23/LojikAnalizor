"""P5 targeted acceptance on real P4 cores and native report panel.

The panel owner contract test deliberately does not claim a full LA05 root test.
"""
import copy
import hashlib
import json
import os
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from event_core import BASE, CHANGE, HEART, STOP, LOST, TIMEOUT, Event, event_row
from session_index import SessionIndex
from diagnostic_jump import prepare
from pulse_search import ScanCancelled
import service_report as report
import service_review as review
import service_report_gui as ui
import signal_triage as triage
import protocol_center as protocol
import industrial_timing as industrial


def events(path, rows, suffix=''):
    raw = [dict(type='session',version='LA04',period_us=100)]
    for seq, (kind, tick, state) in enumerate(rows):
        raw.append(dict(event_row(Event(kind,tick,state)),sequence=seq))
    path.write_text(''.join(json.dumps(row)+'\n' for row in raw)+suffix,encoding='utf-8')
    return SessionIndex(str(path))


def fixtures(d):
    a=events(d/'pulse.jsonl',[(BASE,1,0),(CHANGE,2,1),(CHANGE,4,0),(STOP,7,0)])
    b=events(d/'lost.jsonl',[(BASE,1,0),(CHANGE,2,3),(HEART,5,3),(LOST,9,3)])
    # UART at 500 baud: 20 ticks per bit, idle and observed stop sample.
    rows=[(BASE,1,1)];previous=1
    for i,v in enumerate([0]+[(0x55>>j)&1 for j in range(8)]+[1]):
        if v!=previous:rows.append((CHANGE,30+20*i,v));previous=v
    rows.append((STOP,240,previous));c=events(d/'uart.jsonl',rows)
    seg=a.page(0);args=(1,7,2,1,1,1);r=triage.inspect(seg,*args)
    items=[]
    report.add(items,report.triage_item(a,0,args,'channel',r['rows'][0]))
    report.add(items,report.triage_item(a,0,args,'finding',r['findings'][0]))
    p=protocol.scan_all(c,(('UART',(0,),0,False,500),))
    row=next(e for e in protocol.entries(p) if e['group']=='data')
    assert row['payload']==(0x55,)
    report.add(items,report.protocol_item(c,p,row))
    snap=industrial.scan(b,3,3,3,3,True,3,5)
    row=next(e for e in snap['rows'] if e['status']=='unknown')
    report.add(items,report.industrial_item(b,snap,row))
    return a,b,c,items


class ReviewTests(unittest.TestCase):
    def test_scope_and_actual_report_locations(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);a,b,c,items=fixtures(d)
            original={Path(i.path):Path(i.path).read_bytes() for i in (a,b,c)}
            sa=review.current(a);self.assertEqual((sa['coverage'],sa['observed_ticks'],sa['first_tick'],sa['end_exclusive_tick'],sa['nominal_observed_us']),('stopped',6,1,7,600))
            sb=review.selected(items[3]);self.assertEqual((sb['coverage'],sb['terminal'],sb['observed_ticks'],sb['end_exclusive_tick']),('lost','LOST',4,5))
            self.assertEqual(sb['outside_observed_extent'],'UNKNOWN');self.assertNotIn('response',[p['role'] for p in items[3]['points']])
            self.assertIsNone(items[3]['evidence']['nominal_delay_us'])
            self.assertEqual(review.selected(items[0]),sa)
            with self.assertRaises(ValueError):review.ticket(items[0],0,1)
            # Every real P1/P2/P3 saved point returns to its original observed sample.
            count=0
            for ordinal,item in enumerate(items[1:],2):
                for n,p in enumerate(item['points']):
                    jump=review.ticket(item,n,ordinal);idx,segments=prepare(jump)
                    self.assertEqual((jump.page,jump.tick,jump.mask,jump.state,jump.sha256),(p['page_1based']-1,p['tick'],p['mask'],p['state'],item['source']['sha256']))
                    self.assertTrue(any(x<=jump.tick<y and raw&jump.mask==jump.state for x,y,raw in segments));count+=1
            self.assertEqual(count,6)
            bad=copy.deepcopy(items[1]);bad['points'][0]['state']^=128
            with self.assertRaises(ValueError):review.ticket(bad,0,1)
            bad=copy.deepcopy(items[1]);bad['points'][0]['tick']=True
            with self.assertRaises(ValueError):review.ticket(bad,0,1)
            with self.assertRaises(ScanCancelled):review.current(a,lambda:True)
            with self.assertRaises(ScanCancelled):review.ticket(items[1],0,1,lambda:True)
            # An already staged ticket must not bypass actual R43 apply revalidation.
            jump=review.ticket(items[2],1,3);p=Path(c.path);p.write_bytes(original[p]+b'\n')
            try:
                with self.assertRaises(ValueError):review.selected(items[2])
                with self.assertRaises(ValueError):prepare(jump)
            finally:p.write_bytes(original[p])
            self.assertEqual({p:p.read_bytes() for p in original},original)
            # Independent LA02 blocks: no fictitious global first/end or interblock gap.
            p=d/'blocks.jsonl';head=dict(type='session',version='LA02');row=dict(type='frame',nominal_period_us=100,samples_hex='00'*1024)
            p.write_text('\n'.join(json.dumps(x) for x in (head,row,row))+'\n',encoding='utf-8')
            s=review.current(SessionIndex(str(p)));self.assertEqual((s['pages'],s['observed_ticks']), (2,2048));self.assertTrue(s['independent_blocks']);self.assertIsNone(s['first_tick']);self.assertIsNone(s['end_exclusive_tick']);self.assertIsNone(s['internal_gap_ticks'])
            self.assertIn('inter-block',review.describe(s));self.assertIn('bloklar arasında',review.describe(s,True))
            # Invalid suffix after STOP invalidates terminal but preserves observed prefix.
            bad=events(d/'bad.jsonl',[(BASE,1,0),(STOP,6,0)],'{bad\n');s=review.current(bad)
            self.assertEqual((s['coverage'],s['terminal'],s['observed_terminal'],s['observed_ticks']),('prefix','—','STOP',5));self.assertTrue(s['prefix_error'])
            self.assertEqual(s['sha256'],hashlib.sha256(Path(bad.path).read_bytes()).hexdigest())
            empty=events(d/'timeout.jsonl',[(TIMEOUT,5,0)]);s=review.current(empty);self.assertEqual(s['terminal'],'TIMEOUT');self.assertEqual(s['observed_ticks'],0);self.assertIsNone(s['first_tick'])
            rows=[(BASE,1,0)]+[(CHANGE,i,i%2^1) for i in range(2,132)];rows.append((STOP,132,rows[-1][2]))
            multi=events(d/'pages.jsonl',rows);s=review.current(multi);self.assertEqual((s['pages'],s['intervals'],s['observed_ticks'],s['internal_gap_ticks']),(2,131,131,0))

    def test_native_report_panel_contract_tr_en(self):
        class Owner:
            # Owning-workbench API contract only; actual full LA05 root NOT_RUN.
            def __init__(self,root,index,items,tr):
                self.window=root;self.index=index;self.service_findings=items;self.tr=tr
                self.worker=None;self.closing=False;self.pending_jump=None
            def t(self,a,b):return a if self.tr else b
            def stage_jump(self,jump):
                if self.worker or self.closing:return False
                self.pending_jump=jump;return True
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);a,b,c,items=fixtures(d)
            original={Path(i.path):Path(i.path).read_bytes() for i in (a,b,c)}
            root=tk.Tk();root.geometry('800x600+0+0');errors=[]
            root.report_callback_exception=lambda *exc:errors.append(exc[1])
            def wait(cond):
                end=time.monotonic()+6
                while not cond():
                    if time.monotonic()>end:raise AssertionError('Native panel timeout')
                    root.update();time.sleep(.01)
                root.update()
            try:
                for tr in (True,False):
                    owner=Owner(root,a,copy.deepcopy(items),tr);root.grab_set();panel=ui.open_report(owner);root.update()
                    panel.current_button.invoke();wait(lambda:panel.job is None)
                    self.assertIn(a.path,panel.details.get('1.0','end'));self.assertIn('600',panel.details.get('1.0','end'))
                    panel.table.selection_set('0');panel.detail();root.update()
                    self.assertEqual(str(panel.stage_button['state']),'disabled')
                    panel.source_button.invoke();wait(lambda:panel.job is None)
                    self.assertIn('SHA256',panel.details.get('1.0','end'))
                    panel.table.selection_set('3');panel.detail();root.update()
                    self.assertEqual(len(panel.point_choice['values']),2)
                    panel.source_button.invoke();wait(lambda:panel.job is None)
                    self.assertIn('LOST',panel.details.get('1.0','end'));self.assertIn('UNKNOWN',panel.details.get('1.0','end'))
                    if os.getenv('SERVICE_REVIEW_VISUAL_DIR'):
                        from PIL import ImageGrab
                        x,y=panel.window.winfo_rootx(),panel.window.winfo_rooty()
                        ImageGrab.grab(bbox=(x,y,x+panel.window.winfo_width(),y+panel.window.winfo_height())).save(Path(os.environ['SERVICE_REVIEW_VISUAL_DIR'])/('P5-TR.png' if tr else 'P5-EN.png'))
                    panel.point_choice.current(1);panel.detail()
                    pending=review.ticket(items[1],0,2);owner.pending_jump=pending
                    panel.stage_button.invoke();root.update();self.assertIs(owner.pending_jump,pending);self.assertTrue(panel.window.winfo_exists())
                    owner.pending_jump=None;panel.stage_button.invoke();wait(lambda:owner.pending_jump is not None)
                    self.assertEqual(owner.pending_jump.tick,4);self.assertEqual(owner.pending_jump.path,b.path)
                    self.assertIs(owner.index,a);self.assertFalse(panel.window.winfo_exists())
                    idx,segments=prepare(owner.pending_jump);self.assertEqual(idx.path,b.path);self.assertTrue(any(x<=4<y for x,y,s in segments))
                    owner.pending_jump=None
                    panel=ui.open_report(owner);root.update();panel.table.selection_set('2');panel.detail()
                    path=Path(c.path);path.write_bytes(original[path]+b'\n')
                    try:
                        panel.stage_button.invoke();wait(lambda:panel.job is None);self.assertIsNone(owner.pending_jump);self.assertTrue(panel.window.winfo_exists())
                    finally:path.write_bytes(original[path])
                    panel.close();root.update();self.assertEqual(owner.service_findings,items);self.assertFalse(errors,errors)
                self.assertEqual({p:p.read_bytes() for p in original},original)
            finally:root.destroy()


if __name__=='__main__':unittest.main()
