"""R21: real LA05 root, source-verified memory and display-only I/O."""
import hashlib
import json
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from event_core import Event, BASE, CHANGE, HEART, STOP, event_row
from session_index import SessionIndex
from pulse_search import fingerprint
from wave_display_profile import DisplayProfile, load_profile
from gui import COLORS
import diagnostic_jump
import gui_la05
import wave_bookmarks as memory
import wave_service as service
import wave_policy as policy
import wave_review as review
import wave_group_evidence as evidence
import wave_record_review as records


class DisplayIntegrationTests(unittest.TestCase):
    def wait(self, predicate):
        deadline = time.monotonic() + 5
        while not predicate():
            if time.monotonic() >= deadline: self.fail('native worker/window timeout')
            self.root.update()
            time.sleep(0.01)

    def root_exists(self):
        try: return bool(self.root.winfo_exists())
        except tk.TclError: return False

    def test_real_root_display_profiles_preserve_measurement_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            source = base / 'source.jsonl'
            events = [Event(BASE,1,0), Event(CHANGE,4,1), Event(CHANGE,7,129),
                      Event(CHANGE,10,0), Event(CHANGE,14,1), Event(CHANGE,17,129),
                      Event(CHANGE,20,0), Event(HEART,30,0), Event(STOP,31,0)]
            source.write_text('\n'.join(map(json.dumps,[dict(type='session',version='LA04',period_us=100)]+[dict(event_row(e),sequence=i) for i,e in enumerate(events)]))+'\n',encoding='utf-8')
            raw = source.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            self.root = tk.Tk()
            app = gui_la05.LA05App(self.root)
            callbacks = []
            self.root.report_callback_exception = lambda *a: callbacks.append(a[1])
            try:
                for lang in ('TR','EN'):
                    app.lang.set(lang); app.rebuild(); self.root.update()
                    folder = base / lang; folder.mkdir()
                    errors = []; real = gui_la05.ProtocolWorkbench
                    def factory(*args):
                        wb = real(*args)
                        wb.window.after(60, lambda: exercise(wb))
                        return wb
                    def exercise(wb):
                        try:
                            def idle():
                                self.wait(lambda: wb.worker is None)
                            def select(widget,index):
                                widget.current(index); widget.event_generate('<<ComboboxSelected>>'); self.root.update()
                            def set_name(bit,name):
                                select(wb.display_channel,bit)
                                wb.display_name.set(name); wb.display_apply.invoke(); self.root.update()
                            def export_snapshot(prefix):
                                row = wb.bookmark_selection()
                                rows = list(wb.bookmarks); policies = dict(wb.review_policies)
                                key = review.group(row)
                                writers = {
                                    'r12.json': lambda p: memory.export([service.measurement(r) for r in rows],p),
                                    'r13.json': lambda p: service.export(rows,p),
                                    'r15.json': lambda p: policy.export(policies,p),
                                    'r13.csv': lambda p: service.report(rows,p),
                                    'r14.csv': lambda p: review.report(rows,policies,p),
                                    'r17.csv': lambda p: evidence.report(rows,policies,key,p),
                                    'r18.csv': lambda p: records.report(rows,policies,key,p),
                                }
                                output = {}
                                for name,write in writers.items():
                                    target = folder / (prefix+'-'+name)
                                    write(target); output[name] = target.read_bytes()
                                return output
                            wb.window.geometry('800x600'); wb.load(str(source)); self.root.update()
                            j = diagnostic_jump.Jump(str(source.resolve()),fingerprint(SessionIndex(source),lambda:False),0,4,255,1,1,1,'first')
                            wb.stage_jump(j); wb.jump_apply.invoke(); idle()
                            select(wb.pair_mode,1); select(wb.pair_channels[1],7)
                            select(wb.pair_polarities[0],1); select(wb.pair_polarities[1],1)
                            wb.target.set(8); wb.cursors=[4,7]; wb.draw()
                            wb.bookmark_buttons['add'].invoke(); idle()
                            self.assertEqual(len(wb.bookmarks),1)
                            self.assertEqual(wb.bookmarks[0]['sha256'],digest)
                            wb.bookmark_label.delete(0,'end'); wb.bookmark_label.insert(0,'Machine timing')
                            wb.bookmark_note.delete(0,'end'); wb.bookmark_note.insert(0,'Original note')
                            wb.bookmark_buttons['annotate'].invoke()
                            wb.review_min.delete(0,'end'); wb.review_min.insert(0,'0')
                            wb.review_max.delete(0,'end'); wb.review_max.insert(0,'500')
                            wb.bookmark_buttons['limits'].invoke()
                            original_row = dict(wb.bookmarks[0]); original_policy = dict(wb.review_policies)
                            self.assertEqual(original_policy[review.group(original_row)],(0,500))
                            before = export_snapshot('before')
                            self.assertEqual(json.loads(before['r12.json'])['schema'],'LA43-R12/1')
                            self.assertEqual(json.loads(before['r13.json'])['schema'],'LA43-R13/1')
                            self.assertEqual(json.loads(before['r15.json'])['schema'],'LA43-R15/1')
                            wb.section_buttons['edges'].invoke(); self.root.update()
                            wb.wave_buttons['in'].invoke(); v = wb.current_view()
                            span = (v.lo,v.hi); segments = wb.segments; edge_index = wb.edge_index
                            set_name(0,'Saat'); set_name(7,'Çıkış')
                            for bit in range(1,8): wb.visibility_buttons[bit].invoke()
                            self.root.update()
                            self.assertEqual(wb.visible_bits(),(0,))
                            self.assertIn('CH1 (Saat)',wb.pair_info['text'])
                            self.assertIn('CH8 (Çıkış)',wb.pair_info['text'])
                            self.assertIn('+300 µs',wb.pair_info['text'])
                            for alias in ('CH1 (Saat)','CH8 (Çıkış)'):
                                self.assertEqual(wb.info['text'].count(alias),1)
                                self.assertEqual(wb.pair_info['text'].count(alias),1)
                            self.assertIn('Gizli:' if wb.tr else 'Hidden:',wb.pair_info['text'])
                            self.assertEqual((v.lo,v.hi),span)
                            self.assertIs(wb.segments,segments); self.assertIs(wb.edge_index,edge_index)
                            self.assertEqual((wb.channel.get(),wb.target.get()),(1,8))
                            self.assertEqual(wb.edge_channel(1),7)
                            self.assertEqual(wb.active_jump,j)
                            label = next(i for i in wb.canvas.find_withtag('channel_1') if wb.canvas.type(i)=='text')
                            self.assertTrue(wb.canvas.itemcget(label,'text').startswith('CH1'))
                            self.assertEqual(wb.canvas.itemcget(label,'fill'),COLORS[0])
                            self.assertFalse(wb.canvas.find_withtag('channel_8'))
                            saved = folder / 'display.json'
                            with patch('wave_display_controls.filedialog.asksaveasfilename',return_value=str(saved)):
                                wb.display_save.invoke()
                                self.assertTrue(saved.exists()); data = saved.read_bytes()
                                with patch('wave_display_controls.messagebox.showerror') as err:
                                    wb.display_save.invoke(); err.assert_called_once()
                            self.assertEqual(saved.read_bytes(),data)
                            profile = load_profile(saved); self.assertEqual(profile.names[7],'Çıkış')
                            self.assertEqual(profile.visible,(True,False,False,False,False,False,False,False))
                            wb.apply_display_profile(DisplayProfile())
                            with patch('wave_display_controls.filedialog.askopenfilename',return_value=str(saved)):
                                wb.display_load.invoke()
                            self.assertEqual(wb.display_profile(),profile)
                            # An R15 tolerance profile is not a display profile, and vice versa.
                            with patch('wave_display_controls.filedialog.askopenfilename',return_value=str(folder/'before-r15.json')), patch('wave_display_controls.messagebox.showerror') as err:
                                wb.display_load.invoke(); err.assert_called_once()
                            self.assertEqual(wb.display_profile(),profile)
                            with self.assertRaises(ValueError): policy.read(saved)
                            with self.assertRaises(ValueError): service.read(saved)
                            self.assertEqual(wb.bookmarks,[original_row]); self.assertEqual(wb.review_policies,original_policy)
                            self.assertEqual(export_snapshot('after'),before)
                            wb.bookmark_buttons['restore'].invoke(); idle()
                            self.assertEqual(wb.cursors,[4,7]); self.assertEqual(wb.display_profile(),profile)
                            self.assertEqual(wb.active_jump,j); self.assertEqual(source.read_bytes(),raw)
                            self.assertEqual(fingerprint(wb.index,lambda:False),digest)
                            self.assertEqual(wb.bookmark_selection(),original_row)
                        except BaseException as exc:
                            errors.append(exc)
                        finally:
                            wb.close()
                    with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):
                        self.root.nametowidget(self.root.cget('menu')).invoke(1)
                    if errors: raise errors[0]
                    self.assertFalse(callbacks,callbacks); self.assertIsNone(self.root.grab_current())
            finally:
                app.close(); self.wait(lambda:not self.root_exists())


if __name__ == '__main__': unittest.main()
