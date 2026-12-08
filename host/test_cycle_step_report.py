import csv
import tempfile
import unittest
from pathlib import Path
from cycle_step_report import DelayOnset, track, point_at, csv_row, HEADER, publish_csv


def cycles(values):
    tick = 0
    for v in values:
        n, page, state = v if isinstance(v,tuple) else (v,0,1)
        yield (dict(state=0,ticks=n,first=(page,tick),last=(page,tick+n-1)),
               dict(state=state,ticks=1,first=(page,tick+n),last=(page,tick+n)))
        tick += n+1


def classify(ticks):
    return ('long' if ticks>5 else 'within', ())


class ReportTests(unittest.TestCase):
    def test_onset_middle_not_retained(self):
        d=DelayOnset(); rows=[]
        c=list(cycles([4]*130+[6,7,8]+[4]*130))
        self.assertEqual(list(track(iter(c),(0,1),1,classify,d,on_point=rows.append)),c)
        self.assertEqual(len(rows),263)
        self.assertEqual([d.result[k]['occurrence'] for k in ('before','start','confirmed')],[130,131,133])
        self.assertEqual(d.result['start']['first'],(0,650))
    def test_breaks_variant_and_independent_page(self):
        d=DelayOnset()
        list(track(cycles([6,6,(6,0,3),6,(6,1,1),(6,1,1),(6,1,1)]),(0,1),1,classify,d,True))
        self.assertEqual(d.result['start']['cycle'],5)
        self.assertIsNone(d.result['before'])
        self.assertEqual(d.result['confirmed']['cycle'],7)
    def test_nonlong_and_discontinuity(self):
        d=DelayOnset(3)
        list(track(cycles([6,6,4,6,6]),(0,1),1,classify,d))
        self.assertIsNone(d.result)
        with self.assertRaises(ValueError):DelayOnset(True)
        d=DelayOnset(2)
        list(track(cycles([6,6]),(0,1),1,classify,d))
        self.assertIsNone(d.result['before'])
    def test_point_identity_and_csv_coordinates(self):
        row=dict(occurrence=201,cycle=205,status='long',ticks=7,first=(1,128),last=(1,134))
        r=dict(source_sha256='a'*64,coverage='lost',counts={'long':1},n=1,min=7,max=7,mean=7,slope=None,window_change=None,longest_long=1,points=[row])
        s=dict(reports=[r],reference=dict(min=2,max=5,mean=4),model_sha256='b'*64,sequence=(0,1),ordinal=1,threshold=3)
        self.assertIs(point_at(s,0,201),row)
        for record,rank in [(0,200),(1,201),(True,201)]:
            with self.assertRaises(ValueError):point_at(s,record,rank)
        fields=dict(zip(HEADER,csv_row(s,0,'observation',row)))
        self.assertEqual((fields['first_page'],fields['first_tick'],fields['nominal_us'],fields['coverage']),(2,128,700,'lost'))
        self.assertEqual(len(csv_row(s,0,'summary')),len(HEADER))
    def test_exclusive_publish_and_race(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'report.csv'
            def write(w):w.writerow(['data']);return 1
            self.assertEqual(publish_csv(p,write,lambda:None),1)
            with p.open(encoding='utf-8-sig',newline='') as f:self.assertEqual(list(csv.reader(f)),[list(HEADER),['data']])
            with self.assertRaises(FileExistsError):publish_csv(p,write,lambda:None)
            q=Path(t)/'race.csv'
            with self.assertRaises(FileExistsError):publish_csv(q,write,lambda:q.write_bytes(b'original'))
            self.assertEqual(q.read_bytes(),b'original')
            self.assertFalse(list(Path(t).glob('*.partial')))
    def test_failed_verification_and_cancel_cleanup(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'bad.csv'; src=Path(t)/'source';src.write_bytes(b'old')
            def write(w):w.writerow(['data']);src.write_bytes(b'new');return 1
            def verify():
                if src.read_bytes()!=b'old':raise ValueError('changed')
            with self.assertRaises(ValueError):publish_csv(p,write,verify)
            self.assertFalse(p.exists())
            flag=[False]
            with self.assertRaises(InterruptedError):publish_csv(p,write,lambda:flag.__setitem__(0,True),lambda:flag[0])
            self.assertFalse(p.exists());self.assertFalse(list(Path(t).glob('*.partial')))


if __name__=='__main__':unittest.main()
