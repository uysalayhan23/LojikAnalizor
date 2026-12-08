import unittest
from cycle_step_timing import complete_cycles, summarize, pool, compare, classify


def runs(states, start=0):
    """Synthetic maximal runs with explicit observed boundary coordinates."""
    for i, (state, ticks) in enumerate(states):
        yield dict(state=state, ticks=ticks, first=(start//128,start),
                   last=((start+ticks-1)//128,start+ticks-1), left=i==0,
                   right=i==len(states)-1)
        start += ticks


def cycles(*pairs):
    states = [(2,1)] + [(s,d) for a,b in pairs for s,d in ((0,a),(1,b))] + [(0,1),(2,1)]
    return complete_cycles(runs(states), 0)


class StepTimingTests(unittest.TestCase):
    def setUp(self):
        self.stats = pool({'A':summarize(cycles((2,8),(4,6))), 'B':summarize(cycles((6,4)))})

    def test_distribution_and_source_contribution(self):
        first, second = self.stats[(0,1)]
        self.assertEqual((first['n'],first['min'],first['max'],first['sum'],first['mean']), (3,2,6,12,4))
        self.assertAlmostEqual(first['stddev'], (8/3)**.5)
        self.assertEqual(second['mean'],6)
        self.assertEqual(first['sources']['A']['n'],2)
        self.assertEqual(first['sources']['B']['n'],1)

    def test_equal_total_opposite_step_deviations(self):
        result = compare(cycles((1,9)),self.stats,2,2)
        self.assertEqual(result['counts']['short'],1)
        self.assertEqual(result['counts']['long'],1)
        self.assertEqual(result['rows']['long'][0]['ordinal'],2)
        self.assertEqual(result['rows']['long'][0]['first'],(0,2))
        self.assertEqual(result['rows']['long'][0]['last'],(0,10))

    def test_gap_weak_and_insufficient(self):
        first=self.stats[(0,1)][0]
        self.assertEqual(classify(5,first,2,2),('gap',()))
        self.assertEqual(classify(4,first,2,2),('weak',('A',)))
        self.assertEqual(classify(1,first,4,2),('insufficient',()))

    def test_fragments_independent_and_oversize(self):
        incomplete = list(runs([(0,1),(1,1),(0,1),(1,1)]))
        self.assertEqual(list(complete_cycles(incomplete,0)),[])
        combined = list(runs([(2,1),(0,1),(1,1)]))+list(runs([(0,1),(1,1),(0,1)]))
        self.assertEqual(list(complete_cycles(combined,0)),[])
        long = [(2,1),(0,1)]+[(1+i%2,1) for i in range(65)]+[(0,1),(2,1)]
        self.assertEqual(list(complete_cycles(runs(long),0)),[])

    def test_repeated_state_distinct_ordinals(self):
        c = complete_cycles(runs([(3,1),(0,2),(1,3),(2,4),(1,8),(0,1),(3,1)]),0)
        stats=pool({'A':summarize(c)})[(0,1,2,1)]
        self.assertEqual((stats[1]['mean'],stats[3]['mean']),(3,8))

    def test_counts_beyond_retained_and_novel(self):
        result=compare(cycles(*[(1,9)]*10),self.stats,2,2,1)
        self.assertEqual((result['counts']['long'],len(result['rows']['long'])),(10,1))
        result=compare(cycles((1,9)),{},2,2)
        self.assertEqual(result['counts']['novel'],2)

    def test_huge_exact_variance_and_page_coordinates(self):
        stats=pool({'A':summarize(cycles((10**18,1),(10**18+2,1)))})[(0,1)]
        self.assertEqual(stats[0]['stddev'],1)
        c=complete_cycles(runs([(2,127),(0,3),(1,2),(0,1),(2,1)]),0)
        result=compare(c,{},1,1)
        self.assertEqual(result['rows']['novel'][0]['first'],(0,127))
        self.assertEqual(result['rows']['novel'][0]['last'],(1,129))


if __name__=='__main__':
    unittest.main()
