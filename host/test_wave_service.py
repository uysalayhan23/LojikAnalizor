"""R43-R13 annotated service memory, explicit relocation and report acceptance."""
import csv
import json
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from test_wave_bookmarks import recording
import test_la08_r43_root as helper
import wave_bookmarks as base
import wave_service as service
import gui_la05
from pulse_search import ScanCancelled


class ServiceTests(unittest.TestCase):
    wait=helper.RootChainTests.wait

    def test_service_roundtrip_and_relocation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);idx=recording(p/'original.jsonl');original=idx.path.read_bytes()
            rows=[base.capture(idx,0,idx.page(0),a,b,0,1,None,None) for a,b in ((4,7),(14,7),(10,10))]
            old=p/'old.json';base.export(rows,old);self.assertEqual(service.read(old),rows)
            named=service.annotate(rows[0],'=1+1','Sensör, “giriş”');self.assertEqual(service.measurement(named),rows[0])
            self.assertEqual(service.merge([named],rows),[named,*rows[1:]])
            with self.assertRaises(ValueError):service.merge([named],[service.annotate(rows[0],'other','')])
            with self.assertRaises(ValueError):service.annotate(rows[0],'x'*81,'')
            with self.assertRaises(ValueError):service.annotate(rows[0],'','x\n')
            modern=p/'new.json';service.export([named,*rows[1:]],modern)
            self.assertEqual(json.loads(modern.read_text())['schema'],service.SCHEMA)
            self.assertEqual(service.read(modern),[named,*rows[1:]])
            moved=p/'moved.jsonl';idx.path.rename(moved)
            with self.assertRaises(OSError):service.read(modern)
            wrong=p/'wrong.jsonl';wrong.write_bytes(original+b' ')
            with self.assertRaises(ValueError):service.relocate(named,wrong)
            with self.assertRaises(ValueError):service.read(modern,replacement=wrong)
            relocated=service.read(modern,replacement=moved)
            self.assertEqual(relocated[0],dict(named,path=str(moved)))
            self.assertEqual(service.relocate(named,moved),relocated[0]);self.assertEqual([r['us'] for r in relocated],[300,-700,0])
            out=p/'service.csv';self.assertEqual(service.report(relocated,out),3)
            with out.open(encoding='utf-8-sig',newline='') as f:table=list(csv.DictReader(f))
            self.assertEqual(tuple(table[0]),service.HEADER);self.assertEqual(table[0]['label'],"'=1+1");self.assertEqual(table[0]['note'],'Sensör, “giriş”')
            self.assertEqual([r['nominal_us'] for r in table],['300','-700','0']);self.assertEqual(table[0]['source_sha256'],named['sha256']);self.assertEqual(table[0]['page_1based'],'1');self.assertEqual(table[2]['relation'],'same_tick')
            saved=out.read_bytes()
            with self.assertRaises(FileExistsError):service.report(relocated,out)
            with self.assertRaises(ScanCancelled):service.report(relocated,p/'cancel.csv',lambda:True)
            moved.write_bytes(original+b' ')
            with self.assertRaises(ValueError):service.report(relocated,p/'stale.csv')
            self.assertEqual(out.read_bytes(),saved);self.assertFalse((p/'cancel.csv').exists());self.assertFalse((p/'stale.csv').exists());self.assertFalse(list(p.glob('*.partial')))

    def test_native_service_both_languages(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        self.root=tk.Tk();app=gui_la05.LA05App(self.root);callbacks=[];self.root.report_callback_exception=lambda *a:callbacks.append(a[1])
        try:
            for lang in ('TR','EN'):
                idx=recording(p/(lang+'.jsonl'));original=idx.path.read_bytes();moved=p/(lang+'-moved.jsonl');wrong=p/(lang+'-wrong.jsonl');wrong.write_bytes(original+b' ')
                legacy=p/(lang+'-old.json');row=base.capture(idx,0,idx.page(0),4,7,0,1,None,None);base.export([row],legacy)
                app.lang.set(lang);app.rebuild();self.root.update();errors=[];real=gui_la05.ProtocolWorkbench
                def factory(*args):
                    wb=real(*args);wb.window.after(60,lambda:exercise(wb));return wb
                def exercise(wb):
                    try:
                        def idle():self.wait(lambda:wb.worker is None)
                        def click_file(key,path):
                            with patch('wave_bookmark_gui.filedialog.askopenfilename',return_value=str(path)):wb.bookmark_buttons[key].invoke();idle()
                        wb.load(str(idx.path));self.root.update();view=(wb.index,wb.page_no,wb.segments,wb.cursors[:])
                        click_file('import',legacy);self.assertEqual(wb.bookmarks,[row]);self.assertEqual((wb.index,wb.page_no,wb.segments,wb.cursors),view)
                        wb.bookmark_label.insert(0,'Sensör');wb.bookmark_note.insert(0,'Gecikme, nominal');wb.bookmark_buttons['annotate'].invoke();self.assertEqual(wb.bookmarks[0]['label'],'Sensör');self.assertEqual(service.measurement(wb.bookmarks[0]),row)
                        modern=p/(lang+'-new.json')
                        with patch('wave_bookmark_gui.filedialog.asksaveasfilename',return_value=str(modern)):wb.bookmark_buttons['export'].invoke();idle()
                        self.assertEqual(service.read(modern),wb.bookmarks)
                        idx.path.rename(moved);saved=list(wb.bookmarks)
                        click_file('relocate',wrong);self.assertEqual(wb.bookmarks,saved)
                        click_file('relocate',moved);self.assertEqual(wb.bookmarks,[dict(saved[0],path=str(moved))]);self.assertEqual((wb.index,wb.page_no,wb.segments,wb.cursors),view)
                        with patch('wave_bookmark_gui.messagebox.askyesno',return_value=True):wb.bookmark_buttons['restore'].invoke();idle()
                        self.assertEqual(Path(wb.index.path),moved);self.assertEqual(wb.cursors,[4,7]);self.assertIn('+300 µs',wb.pair_info['text'])
                        with patch('wave_bookmark_gui.filedialog.askopenfilename',side_effect=[str(modern),str(moved)]):wb.bookmark_buttons['import_moved'].invoke();idle()
                        self.assertEqual(len(wb.bookmarks),1);self.assertEqual(wb.bookmark_note.get(),'Gecikme, nominal')
                        dest=p/(lang+'.csv')
                        with patch('wave_bookmark_gui.filedialog.asksaveasfilename',return_value=str(dest)):wb.bookmark_buttons['report'].invoke();idle()
                        with dest.open(encoding='utf-8-sig',newline='') as f:report=list(csv.DictReader(f))
                        self.assertEqual(len(report),1);self.assertEqual(report[0]['source_sha256'],row['sha256']);self.assertEqual(report[0]['label'],'Sensör');self.assertEqual(moved.read_bytes(),original)
                    except BaseException as exc:errors.append(exc)
                    finally:wb.close()
                with patch.object(gui_la05,'ProtocolWorkbench',side_effect=factory):self.root.nametowidget(self.root.cget('menu')).invoke(1)
                if errors:raise errors[0]
                self.assertFalse(callbacks,callbacks);self.assertIsNone(self.root.grab_current())
        finally:
            app.close();self.wait(lambda:not helper.exists(self.root))


if __name__=='__main__':unittest.main()
