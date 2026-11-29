"""Native accounting, grammar, independent query separation and prior math."""
import unittest
import numpy as np
from phase2.control_tasks import execute
from phase2.guided_search import actions, canonical_probabilities, search


class GuidedSearch(unittest.TestCase):
    def setUp(self):
        self.points = np.random.default_rng(801).uniform(-.75,.75,(16,2))

    def test_complete_three_step_grammar_and_exact_native_budget(self):
        trace = []
        result = search(self.points,np.full(16,2.),budgets=(64,256,5230),trace=trace.append)
        self.assertEqual(len(trace),5230)
        self.assertEqual(len({tuple(map(tuple,x['nodes'])) for x in trace}),5230)
        self.assertTrue(result['frontier_exhausted'])
        self.assertEqual([result['budgets'][b]['native_primitive_calls'] for b in [64,256,5230]],[64,256,5230])
        self.assertTrue(all(not row['support_match'] for row in result['budgets'].values()))

    def test_first_match_and_uncharged_input_registers(self):
        target=((0,0,1),(2,2,0))
        result=search(self.points,execute(target,self.points),budgets=(10,256))
        final=result['budgets'][256]
        self.assertTrue(final['support_match'])
        query=np.random.default_rng(802).uniform(-.75,.75,(512,2))
        np.testing.assert_allclose(execute(final['nodes'],query,final['output_register']),execute(target,query),atol=1e-7)
        direct=search(self.points,self.points[:,1],budgets=(1,256))
        self.assertEqual(direct['budgets'][1]['native_primitive_calls'],0)
        self.assertEqual(direct['budgets'][256]['output_register'],1)

    def test_conditional_prior_canonicalizes_ordered_operands(self):
        operation=np.array([.1,.2,.3,.4]);left=np.full((4,2),.5);right=np.full((2,2,2),.5)
        values=canonical_probabilities(operation,left,right)
        self.assertEqual(set(values),set(actions(2)))
        self.assertAlmostEqual(sum(values.values()),1.)
        self.assertAlmostEqual(values[(0,0,1)],.05)
        self.assertAlmostEqual(values[(0,0,0)],.025)
        self.assertAlmostEqual(values[(3,1,0)],.2)

    def test_native_residual_order_and_invalid_budgets(self):
        target=((1,0,1),(2,2,0))
        result=search(self.points,execute(target,self.points),'residual',budgets=(64,256))
        self.assertLessEqual(result['budgets'][256]['native_primitive_calls'],256)
        with self.assertRaises(ValueError):search(self.points,self.points[:,0],budgets=(256,64))
        with self.assertRaises(ValueError):search(self.points,self.points[:,0],'neural')


if __name__=='__main__':unittest.main()
