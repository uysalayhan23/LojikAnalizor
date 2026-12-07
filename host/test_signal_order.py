import unittest
from signal_order import verify

STEPS=((1,True,0,0),(2,True,1,3),(3,True,1,4))


def wave(states):
    return [(i,i+1,s) for i,s in enumerate(states)]


class SignalOrderTests(unittest.TestCase):
    def check(self, states, status):
        r=verify([wave(states)],STEPS)
        self.assertEqual(sum(r['counts'].values()),1)
        self.assertEqual(r['counts'][status],1)
        return r['rows'][0]

    def test_success_and_navigation(self):
        intervals=wave([0,1,1,1,3,3,3,3,7,0])
        r=verify([intervals[:4],intervals[4:8],intervals[8:]],STEPS)
        self.assertEqual(r['counts']['passed'],1)
        self.assertEqual(r['rows'][0]['observed'],((0,1,1,True),(1,4,2,True),(2,8,3,True)))

    def test_wrong_order_and_same_tick(self):
        self.assertEqual(self.check([0,1,5,0],'wrong_order')['evidence'],(0,2,((3,True),)))
        self.check([0,1,7,0],'ambiguous')
        self.check([0,3,7,0],'ambiguous')

    def test_missing_vs_censored(self):
        self.check([0,1,1,1,1],'missing')
        self.check([0,1,1,1],'censored')
        self.check([0,1,3,3,3,3,3],'missing')
        self.check([0,1,3,3,3,3],'censored')

    def test_early(self):
        steps=(STEPS[0],(2,True,2,3),STEPS[2])
        self.assertEqual(verify([wave([0,1,3,7])],steps)['counts']['too_early'],1)

    def test_overlap_and_recovery(self):
        r=verify([wave([0,1,0,3,0,1]+[0]*8+[1,3,7])],STEPS)
        self.assertEqual(r['counts']['overlap'],3)
        self.assertEqual(r['counts']['passed'],1)

    def test_independent_and_initial_state(self):
        r=verify([wave([0,1]),wave([1,3,7])],STEPS,independent=True)
        self.assertEqual(r['counts']['censored'],1)
        self.assertEqual(r['counts']['passed'],0)
        self.assertEqual(sum(verify([wave([1,3,7])],STEPS)['counts'].values()),0)

    def test_falling_repeated_and_limit(self):
        steps=((8,False,0,0),(2,True,1,3),(2,False,1,3),(2,True,1,3))
        r=verify([wave([128,0,2,0,2]*1200)],steps,limit=3)
        self.assertEqual(r['counts']['passed'],1200)
        self.assertEqual(len(r['rows']),3)
        self.assertTrue(r['truncated'])

    def test_validation_and_cancel(self):
        for steps in ((),(STEPS[0],STEPS[0]),(STEPS[0],(9,True,1,2)),(STEPS[0],(2,1,1,2)),(STEPS[0],(2,True,0,2))):
            with self.assertRaises(ValueError):verify([],steps)
        with self.assertRaises(ValueError):verify([[(0,1,0),(2,3,1)]],STEPS)
        with self.assertRaises(InterruptedError):verify([wave([0,1,3])],STEPS,cancelled=lambda:True)


if __name__=='__main__':
    unittest.main()
