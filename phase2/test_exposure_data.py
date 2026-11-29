"""Baseline trace identity, strict exposure boundaries and actual policy states."""
import unittest
import numpy as np
from phase2.control_env import training_trace
from phase2.control_tasks import task_splits, legal_training_prefix
from phase2.exposure_data import collect_trace


class ExposureData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.splits=task_splits('free')

    def test_teacher_and_random_match_original_observations_and_labels(self):
        for curriculum,probability in [('clean',0.),('random',.35)]:
            for seed in [101,202,303]:
                for nodes in self.splits['training'][::10]:
                    points=np.random.default_rng(seed+7).uniform(-.75,.75,(16,2))
                    expected=training_trace(nodes,points,'free',self.splits['held_semantic_ids'],
                                            np.random.default_rng(seed),corruption_probability=probability)
                    actual=collect_trace(nodes,points,self.splits['held_semantic_ids'],
                                         np.random.default_rng(seed),curriculum)
                    self.assertEqual(actual[1],expected[1])
                    for before,after in zip(expected[0],actual[0]):
                        for a,b in zip(before,after):np.testing.assert_array_equal(a,b)
                    self.assertTrue(actual[2]['terminated'])

    def test_on_policy_rejects_forbidden_candidate_without_committing_it(self):
        class AlwaysPolicy:
            def random(self):return 1.
        nodes=((0,0,1),(2,2,0));points=np.random.default_rng(102).uniform(-.75,.75,(16,2))
        calls=[]
        def policy(state,hidden):
            calls.append((tuple(state.nodes),hidden))
            return ((0,0,1) if not state.nodes else (3,len(state.registers)-1,0)),len(calls)
        obs,labels,receipt=collect_trace(nodes,points,self.splits['held_semantic_ids'],AlwaysPolicy(),'on_policy',policy)
        self.assertEqual(len(calls),len(obs));self.assertEqual(len(obs),len(labels))
        self.assertGreater(receipt['statistics']['rejected_policy_choices'],0)
        self.assertTrue(any(e['source']=='policy' for e in receipt['events'] if e['kind']=='commit'))
        for event in receipt['events']:
            if event['kind']=='commit':
                self.assertTrue(legal_training_prefix(tuple(map(tuple,event['after'])),self.splits['held_semantic_ids']))
        self.assertEqual([h for _,h in calls],[None]+list(range(1,len(calls))))

    def test_early_stop_is_labeled_as_model_behavior_not_success(self):
        class AlwaysPolicy:
            def random(self):return 1.
        nodes=self.splits['training'][0];points=np.random.default_rng(103).uniform(-.75,.75,(16,2))
        _,labels,receipt=collect_trace(nodes,points,self.splits['held_semantic_ids'],AlwaysPolicy(),
                                       'on_policy',lambda state,hidden:((5,0,0),None))
        self.assertEqual(len(labels),1)
        self.assertNotEqual(labels[0][0],5)
        self.assertTrue(receipt['terminated'])
        self.assertEqual(receipt['events'][-1]['source'],'policy')


if __name__=='__main__':unittest.main()
