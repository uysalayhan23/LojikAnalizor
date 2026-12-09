"""Isolated R35 component tests, not full LA05 or R34 acceptance."""
import copy
import tkinter as tk
import unittest
import wave_pair_cycle_focus as focus


def fixture():
    p = dict(row=dict(a=4, ca=0, cb=1, period_us=100),
             runs=((-200,0,0),(0,100,1),(100,200,3),(200,500,2),(500,700,3),(700,1000,2)),
             transitions=((0,4,1,1),(100,5,2,3),(200,6,1,2),(500,9,1,3),(700,11,1,2)))
    q = dict(row=dict(a=20, ca=0, cb=0, period_us=200),
             runs=((-200,0,0),(0,200,1),(200,400,0),(400,1000,1)),
             transitions=((0,20,1,1),(200,21,1,0),(400,22,1,1)))
    def ch(n, roles, cycles):
        return dict(channel=n,roles=roles,cycles=dict(count=len(cycles),cycles=tuple(cycles)))
    return dict(lo=-200,hi=1000,panels=(p,q),comparable=False), dict(panels=(
        dict(channels=(ch(1,'A',[(4,6,9,200,300,500)]),ch(2,'B',[]))),
        dict(channels=(ch(1,'AB',[(20,21,22,200,200,400)]),))))


def limits(width, role):
    half=(max(580,width)-24)/2
    offset=8+role*(half+8)
    return offset+64,offset+half-7


class FocusTests(unittest.TestCase):
    def setUp(self):
        self.model,self.interval=fixture()

    def select(self, selection=(0,1), ordinal=0):
        return focus.focus(self.model,self.interval,selection,ordinal)

    def test_explicit_channel_nominal_and_ab(self):
        self.assertIsNone(self.select(None))
        self.assertEqual(focus.choices(self.interval),((0,1,'A'),(0,2,'B'),(1,1,'AB')))
        x=self.select()
        self.assertEqual(x['ticks'],(4,6,9))
        self.assertEqual(x['times'],(0,200,500))
        self.assertEqual(x['segments'],((0,100,1),(100,200,1),(200,500,0)))
        self.assertEqual((x['high_us'],x['low_us'],x['total_us']),(200,300,500))
        self.assertIsNone(self.select((0,2)))
        self.assertIsNone(self.select((0,1),1))
        self.assertEqual(self.select((1,1))['ticks'],(20,21,22))
        self.assertEqual(self.select((1,1))['lane'],0)

    def test_gap_wrong_level_missing_edge_rejected(self):
        p=self.model['panels'][0]
        original=copy.deepcopy(p)
        p['runs']=((-200,0,0),(0,100,1),(101,200,3),(200,500,2),(500,700,3),(700,1000,2))
        self.assertIsNone(self.select())
        p.update(original);p['runs']=((-200,0,0),(0,100,1),(100,200,2),(200,500,2),(500,700,3),(700,1000,2))
        self.assertIsNone(self.select())
        p.update(original);p['transitions']=tuple(t for t in p['transitions'] if t[1]!=9)
        self.assertIsNone(self.select())

    def test_fit_common_and_immutable(self):
        original=copy.deepcopy((self.model,self.interval))
        chosen=self.select()
        lo,hi=focus.fit_bounds(self.model,chosen)
        self.assertLessEqual(lo,0);self.assertGreaterEqual(hi,500)
        self.assertLessEqual(self.model['lo'],lo);self.assertLessEqual(hi,self.model['hi'])
        self.assertGreaterEqual(hi-lo,200)
        self.assertEqual((self.model,self.interval),original)
        self.assertIsNone(focus.fit_bounds(self.model,None))

    def test_native_canvas_role_clip_edges_and_cursors(self):
        root=tk.Tk();root.withdraw()
        try:
            c=tk.Canvas(root,width=580,height=166)
            old=c.create_line(0,0,1,1,tags=('shared_cursor',))
            other=c.create_line(1,0,2,1,tags=('trace10',))
            focus.paint(c,(-200,1000),self.select(),limits)
            self.assertEqual(len(c.find_withtag('cycle_boundary')),3)
            self.assertEqual(len(c.find_withtag('cycle_level_1')),2)
            self.assertEqual(len(c.find_withtag('cycle_level_0')),1)
            self.assertEqual(c.find_all()[-1],old)
            self.assertIn(other,c.find_all())
            left,right=limits(c.winfo_width(),0)
            for item in c.find_withtag('cycle_level'):
                x1,y1,x2,y2=c.coords(item)
                self.assertTrue(left<=x1<x2<=right)
            focus.paint(c,(100,300),self.select(),limits)
            self.assertEqual(len(c.find_withtag('cycle_boundary')),1)
            self.assertEqual(len(c.find_withtag('cycle_level')),2)
            focus.paint(c,(-200,1000),self.select((1,1)),limits)
            left,right=limits(c.winfo_width(),1)
            for item in c.find_withtag('cycle_level'):
                x1,y1,x2,y2=c.coords(item)
                self.assertTrue(left<=x1<x2<=right)
            focus.paint(c,(-200,1000),None,limits)
            self.assertFalse(c.find_withtag('cycle_focus'))
            self.assertIn(old,c.find_all())
        finally:
            root.destroy()

if __name__=='__main__':
    unittest.main()
