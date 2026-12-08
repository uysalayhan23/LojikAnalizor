import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import multi_cycle_reference as multi
import cycle_step_timing as step
import cycle_step_trend as trend
from test_cycle_step_recordings import recording, signal
from pulse_search import ScanCancelled
from event_core import LOST


class TrendTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.p=Path(tmp.name)
        self.a=recording(self.p/'a',signal([(2,8),(4,6)]))
        self.b=recording(self.p/'b',signal([(6,4)]))
        self.model=multi.learn([self.a,self.b],'Trend',3,0)
        self.e=step.learn([self.a,self.b],self.model)
    def target(self,name,pairs,prefix=1):
        return recording(self.p/name,signal(pairs,prefix))
    def test_gradual_delay_first_location_and_comparison(self):
        a=self.target('ramp',[(i,10) for i in range(1,11)],126)
        b=self.target('flat',[(4,10)]*10)
        r=trend.compare([a,b],self.e,(0,1),1)['reports'];x,y=r
        self.assertEqual((x['n'],x['min'],x['max'],x['mean'],x['slope'],x['window_change']),(10,1,10,5.5,1,5))
        self.assertEqual((y['slope'],y['window_change'],y['mean']),(0,0,4))
        self.assertEqual(x['longest_long'],4)
        self.assertEqual(x['first_selected']['ordinal'],1)
        self.assertEqual(trend.locate(a,x,x['first_selected'])[:2],(0,127))
        self.assertEqual(y['first_deviation']['ordinal'],2)
        self.assertIsNone(y['first_selected'])
        self.assertEqual(sum(x['counts'].values()),10)
    def test_bounded_plot_all_counts_and_short_windows(self):
        a=self.target('large',[(7,4)]*250);b=self.target('small',[(4,6)]*3)
        x,y=trend.compare([a,b],self.e,(0,1),1)['reports']
        self.assertEqual((x['n'],x['counts']['long'],len(x['points']),x['longest_long']),(250,250,200,250))
        self.assertEqual([r['occurrence'] for r in x['points']][99:101],[100,151])
        self.assertIsNone(y['window_change'])
    def test_absent_variant_lost_and_stale_identity(self):
        a=recording(self.p/'lost',[2,0,1,0,1,1],LOST)
        b=recording(self.p/'other',[2,0,3,0,3,0,2])
        x,y=trend.compare([a,b],self.e,(0,1),1)['reports']
        self.assertEqual((x['n'],x['coverage'],y['n'],y['mean']),(1,'lost',0,None))
        self.assertIsNone(x['slope']);self.assertIsNone(y['first_deviation'])
        with open(a.path,'a') as f:f.write(' ')
        with self.assertRaises(ValueError):trend.locate(a,x,x['first_selected'])
    def test_duplicate_reference_and_cancel(self):
        a=self.target('ramp',[(7,4)]);b=self.target('flat',[(4,10)])
        for indexes in ([a,a],[a,self.a]):
            with self.assertRaises(ValueError):trend.compare(indexes,self.e,(0,1),1)
        with self.assertRaises(ScanCancelled):trend.compare([a,b],self.e,(0,1),1,lambda:True)
        with self.assertRaises(ValueError):trend.compare([a,b],self.e,(0,1),3)
    def test_streak_does_not_cross_independent_blocks_or_variant(self):
        def cycle(page,start,state=1):
            return [dict(state=0,ticks=7,first=(page,start),last=(page,start+6)),dict(state=state,ticks=4,first=(page,start+7),last=(page,start+10))]
        c=[cycle(0,0),cycle(0,11),cycle(1,22),cycle(1,33,3),cycle(1,44)]
        r=trend.trend(c,self.e,(0,1),1,True)
        self.assertEqual((r['n'],r['longest_long']),(4,2))
