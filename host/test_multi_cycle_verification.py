"""Original-source proof for saved R42 models and actual LA05 UI."""
import copy
import tempfile
import unittest
from pathlib import Path
from tkinter import ttk
from unittest.mock import patch
import test_la08_r41_integration as helper
from test_cycle_reference import recording
from session_index import SessionIndex
from pulse_search import ScanCancelled
from multi_cycle_reference import learn, verify_sources, encode, save


class VerificationTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.dir=Path(d.name)
        self.a=recording(self.dir/'a',[2,0,1,0,1,1,0,3,0,3,0,2])
        self.b=recording(self.dir/'b',[2,0,1,1,1,0,2]);self.model=learn([self.a,self.b],'Proof',3,0)

    def test_exact_recompute_reordered_and_renamed(self):
        p=self.dir/'renamed';p.write_bytes(Path(self.a.path).read_bytes())
        self.assertEqual(encode(verify_sources([self.b,SessionIndex(p)],self.model)),encode(self.model))

    def test_internally_valid_forged_statistics(self):
        m=copy.deepcopy(self.model);r=m['records'][0];v=r['variants'][0]
        v['min']+=1;v['max']+=1;v['sum']+=v['n'];r['observed_ticks']+=v['n']
        self.assertNotEqual(encode(m),encode(self.model))
        with self.assertRaisesRegex(ValueError,'statistics differ'):verify_sources([self.a,self.b],m)

    def test_wrong_missing_duplicate_and_cancel(self):
        c=recording(self.dir/'c',[2,0,1,0,3]);
        with self.assertRaisesRegex(ValueError,'hashes differ'):verify_sources([self.a,c],self.model)
        with self.assertRaisesRegex(ValueError,'every original'):verify_sources([self.a],self.model)
        with self.assertRaisesRegex(ValueError,'Duplicate'):verify_sources([self.a,self.a],self.model)
        with self.assertRaises(ScanCancelled):verify_sources([self.a,self.b],self.model,cancelled=lambda:True)


class VerificationGuiTests(unittest.TestCase):
    setUp=helper.IntegrationTests.setUp
    cleanup=helper.IntegrationTests.cleanup
    wait=helper.IntegrationTests.wait
    wb=helper.IntegrationTests.wb
    modal=helper.IntegrationTests.modal

    def test_actual_menu_loaded_source_verification_bilingual(self):
        a=self.dir/'a';b=self.dir/'b';c=self.dir/'target';p=self.dir/'model.json'
        ia=recording(a,[2,0,1,0,1,1,0,3,0,3,0,2]);ib=recording(b,[2,0,1,1,1,0,2]);recording(c,[2,0,1,1,1,1,0,2]);save(p,learn([ia,ib],'Proof',3,0))
        for lang in ('TR','EN'):
            tr=lang=='TR';wb=self.wb(lang,c)
            def exercise(child):
                verify=helper.button(child,'Kaynakları doğrula' if tr else 'Verify sources');self.assertEqual(str(verify['state']),'disabled')
                with patch('multi_cycle_reference_gui.filedialog.askopenfilename',return_value=str(p)):helper.button(child,'Yükle' if tr else 'Load').invoke()
                self.assertEqual(str(verify['state']),'normal');child.update_idletasks();self.assertTrue(verify.winfo_ismapped());self.assertLessEqual(verify.winfo_rootx()+verify.winfo_width(),child.winfo_rootx()+child.winfo_width())
                labels=helper.widgets(child,ttk.Label)
                def has(s):return any(s in w.cget('text') for w in labels)
                self.assertTrue(has('özgün kayıtlar doğrulanmadı' if tr else 'original recordings not verified'))
                verify.invoke();self.assertTrue(has('Tüm özgün' if tr else 'Select all original'))
                choose=helper.button(child,'Seç' if tr else 'Choose')
                with patch('multi_cycle_reference_gui.filedialog.askopenfilenames',return_value=(str(b),str(a))):choose.invoke()
                verify.invoke();self.wait(lambda:str(verify['state'])=='normal');self.assertTrue(has('anlık doğrulama' if tr else 'snapshot verification'))
                with patch('multi_cycle_reference_gui.filedialog.askopenfilenames',return_value=(str(a),str(a))):choose.invoke()
                verify.invoke();self.wait(lambda:str(verify['state'])=='normal');self.assertTrue(has('Duplicate'))
                compare=helper.button(child,'Karşılaştır' if tr else 'Compare');compare.invoke();rows=next(t for t in helper.widgets(child,ttk.Treeview) if 'closing' in t['columns']);self.wait(lambda:bool(rows.get_children()));self.assertEqual(rows.item('0','values')[2],'3 / 2')
            self.modal(wb,'Çoklu kayıt çevrim referansı' if tr else 'Multi-record cycle reference',exercise);wb.close();self.wait(lambda:not wb.window.winfo_exists())
