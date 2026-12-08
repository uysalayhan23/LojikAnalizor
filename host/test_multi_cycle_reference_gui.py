import unittest
import tkinter as tk
from tkinter import ttk
from unittest.mock import patch
import test_la08_r41_integration as helper
from test_cycle_reference import recording
from multi_cycle_reference_gui import MultiReferenceApp
from multi_cycle_reference import load


class MultiGuiTests(unittest.TestCase):
    setUp=helper.IntegrationTests.setUp
    cleanup=helper.IntegrationTests.cleanup
    wait=helper.IntegrationTests.wait
    wb=helper.IntegrationTests.wb
    modal=helper.IntegrationTests.modal
    waveform=helper.IntegrationTests.waveform

    def fixtures(self):
        a=self.dir/'a';b=self.dir/'b';c=self.dir/'c';recording(a,[2,0,1,0,1,1,0,3,0,3,0,2]);recording(b,[2,0,1,1,1,0,2]);recording(c,[2]*127+[0,1,1,1,1,0,3,0,2]);return a,b,c

    def test_bilingual_real_menu_and_source_contributions(self):
        a,b,c=self.fixtures()
        for lang in ('TR','EN'):
            wb=self.wb(lang,c);label='Çoklu kayıt çevrim referansı' if lang=='TR' else 'Multi-record cycle reference'
            def exercise(child):
                self.assertEqual(child.title(),label);entries=[w for w in helper.widgets(child,ttk.Entry) if type(w) is ttk.Entry];self.assertIn(str(c),[e.get() for e in entries])
                chooses=[w for w in helper.widgets(child,ttk.Button) if w.cget('text')==('Seç' if lang=='TR' else 'Choose')]
                with patch('multi_cycle_reference_gui.filedialog.askopenfilenames',return_value=(str(a),str(b))):chooses[0].invoke()
                helper.button(child,'Öğren' if lang=='TR' else 'Learn').invoke();compare=helper.button(child,'Karşılaştır' if lang=='TR' else 'Compare');self.wait(lambda:str(compare['state'])=='normal')
                tables=helper.widgets(child,ttk.Treeview);variants=next(t for t in tables if 'quality' in t['columns']);self.assertIn('2/2',variants.item(variants.get_children()[0],'values')[-1]);self.assertIn('1/2',variants.item(variants.get_children()[1],'values')[-1])
                sources=next(t for t in tables if 'coverage' in t['columns']);self.assertEqual(len(sources.get_children()),2);self.assertEqual(len(sources.item(sources.get_children()[0],'values')[0]),64)
                contributions=next(t for t in tables if 'sha' in t['columns'] and 'mean' in t['columns']);self.assertEqual(len(contributions.get_children()),2)
                compare.invoke();rows=next(t for t in tables if 'closing' in t['columns']);self.wait(lambda:bool(rows.get_children()));self.assertEqual(rows.item('0','values')[2],'3 / 2');rows.selection_set('0');self.root.update();helper.button(child,'Kapanış' if lang=='TR' else 'Closing entry').invoke();self.waveform(child,'P2 | tick 133')
            control=helper.button(wb.window,label);self.assertIn(control,wb.controls);self.assertTrue(control.winfo_ismapped());self.assertLessEqual(control.winfo_rootx()+control.winfo_width(),wb.window.winfo_rootx()+wb.window.winfo_width())
            self.modal(wb,label,exercise);wb.close();self.wait(lambda:not wb.window.winfo_exists())

    def test_model_io_duplicate_rejection_and_target_mutation(self):
        a,b,c=self.fixtures();app=MultiReferenceApp(self.root,'EN',str(c));app.source_paths=(str(a),str(b));app.learn_button.invoke();self.wait(lambda:app.job is None);old=app.model;self.assertIsNotNone(old)
        p=self.dir/'model.json'
        with patch('multi_cycle_reference_gui.filedialog.asksaveasfilename',return_value=str(p)):app.save_button.invoke()
        self.assertEqual(load(p),old)
        with patch('multi_cycle_reference_gui.filedialog.askopenfilename',return_value=str(p)):app.load_button.invoke()
        self.assertIn('not verified',app.model_info['text']);app.source_paths=(str(a),str(a));app.learn_button.invoke();self.wait(lambda:app.job is None);self.assertIn('Duplicate',app.info['text']);self.assertEqual(app.model,old)
        app.compare_button.invoke();self.wait(lambda:app.job is None);app.rows.selection_set('0');self.root.update();app.nav['first'].invoke();self.wait(lambda:app.job is None);self.assertIsNotNone(app.wave)
        with c.open('a') as f:f.write(' ')
        app.nav['closing'].invoke();self.wait(lambda:app.job is None);self.assertIsNone(app.wave);self.assertFalse(app.canvas.find_all())
        app.filter.set(app.labels['unobserved']);app.render_rows();self.assertFalse(app.selected());self.assertEqual(str(app.nav['first']['state']),'disabled')
        # Test cleanup owns root; cancel the panel's polling before teardown.
        app.root.after_cancel(app.timer);app.timer=None
