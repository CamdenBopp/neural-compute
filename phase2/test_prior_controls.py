"""Check fixed-prior provenance and its lack of task-conditioned inputs."""
import unittest
from types import SimpleNamespace
import numpy as np
from phase2.prior_controls import FrequencyPrior
from phase2.guided_search import actions, search
from phase2.control_tasks import execute


class FrequencyControl(unittest.TestCase):
    def test_counts_smoothing_and_normalization(self):
        prior=FrequencyPrior([((0,0,1),(2,2,0)),((0,0,1),)])
        self.assertEqual(prior.inventory()['2'],[{'action':[0,0,1],'count':2}])
        probabilities,hidden=prior.score(SimpleNamespace(registers=[None,None]),object())
        self.assertEqual(set(probabilities),set(actions(2)))
        self.assertAlmostEqual(sum(probabilities.values()),1.)
        self.assertAlmostEqual(probabilities[(0,0,1)]/probabilities[(0,0,0)],3.)
        self.assertIsNone(hidden);self.assertEqual(prior.encodes,0)

    def test_values_targets_and_prefix_do_not_affect_frequency_prior(self):
        class RegisterCountOnly:
            registers=[None,None,None]
            def __getattr__(self,name):raise AssertionError('Read task information: '+name)
        prior=FrequencyPrior([((0,0,1),(2,2,0))])
        a,_=prior.score(RegisterCountOnly(),None)
        b,_=prior.score(SimpleNamespace(registers=[123,-456,np.nan],desired='different',nodes=[]),object())
        self.assertEqual(a,b)

    def test_search_uses_identical_native_cost_and_no_encoder(self):
        points=np.random.default_rng(32001).uniform(-.75,.75,(16,2));target=((0,0,1),)
        trace=[];prior=FrequencyPrior([target])
        result=search(points,execute(target,points),'neural',prior=prior,budgets=(64,256),trace=trace.append)
        self.assertEqual(len(trace),1)
        self.assertEqual(result['budgets'][64]['native_primitive_calls'],1)
        self.assertEqual(result['budgets'][256]['neural_state_encodes'],0)
        self.assertTrue(result['budgets'][256]['support_match'])


if __name__=='__main__':unittest.main()
