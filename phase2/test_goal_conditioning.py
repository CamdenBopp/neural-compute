"""The counterfactual reaches the prior, never native task verification."""
import unittest
import numpy as np
from phase2.control_env import ComputationState
from phase2.control_tasks import execute
from phase2.goal_conditioning import permutation, ScrambledGoal
from phase2.guided_search import actions, search
from phase2.prior_controls import FrequencyPrior


class GoalConditioning(unittest.TestCase):
    def test_frozen_derangement_preserves_marginal(self):
        p=permutation(101,2,4)
        np.testing.assert_array_equal(np.sort(p),np.arange(16))
        self.assertTrue(np.all(p!=np.arange(16)))
        np.testing.assert_array_equal(p,permutation(101,2,4))
        with self.assertRaises(ValueError):ScrambledGoal(None,np.arange(16))

    def test_only_prior_desired_and_derived_features_change(self):
        points=np.random.default_rng(12).uniform(-.75,.75,(16,2));desired=np.arange(16.)
        state=ComputationState(points,desired,'free');state.act(0,0,1)
        original=state.observation();order=permutation(101,0,0);hidden=object()
        class Spy:
            encodes=0
            def score(self,view,memory):
                self.encodes+=1
                self.assertions(view,memory)
                return {'example':1.},memory
        spy=Spy()
        def assertions(view,memory):
            self.assertIs(memory,hidden);self.assertIsNot(view,state)
            self.assertIs(view.registers,state.registers);self.assertIs(view.coordinates,state.coordinates)
            self.assertEqual(view.nodes,state.nodes)
            np.testing.assert_array_equal(view.desired,desired[order])
            obs=view.observation()
            np.testing.assert_array_equal(obs[0][...,:3],original[0][...,:3])
            np.testing.assert_array_equal(obs[1],original[1]);np.testing.assert_array_equal(obs[2],original[2])
            np.testing.assert_array_equal(obs[0][0,:,3],desired[order])
        spy.assertions=assertions
        wrapper=ScrambledGoal(spy,order);wrapper.score(state,hidden)
        self.assertEqual(wrapper.encodes,1)
        np.testing.assert_array_equal(state.desired,desired)
        for a,b in zip(state.observation(),original):np.testing.assert_array_equal(a,b)

    def test_search_stopping_still_uses_correct_native_goal(self):
        points=np.random.default_rng(13).uniform(-.75,.75,(16,2));target=((0,0,1),)
        prior=FrequencyPrior([target]);scrambled=ScrambledGoal(prior,permutation(101,0,0))
        result=search(points,execute(target,points),'neural',prior=scrambled,budgets=(64,256))
        self.assertTrue(result['budgets'][64]['support_match'])
        self.assertEqual(result['budgets'][64]['nodes'],[[0,0,1]])
        direct=search(points,execute(target,points),'neural',prior=FrequencyPrior([target]),budgets=(64,256))
        self.assertEqual(result,direct)


if __name__=='__main__':unittest.main()
