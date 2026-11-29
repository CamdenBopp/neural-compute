"""Audit must detect stale/corrupt records, including false learned stopping."""
import copy
import unittest
import numpy as np
from phase2.rollout_state_audit import replay_case


class RecordedTrajectoryAudit(unittest.TestCase):
    def setUp(self):
        self.points = np.array([[.2,.6],[-.4,.8]])
        self.case = {'target_nodes': [[0,0,1]], 'nodes': [[0,0,1]],
                     'actions': [[0,0,1],[5,2,0]], 'output_register': 2,
                     'learned_stop': True, 'steps': 2, 'undos': 0,
                     'native_operations': 1, 'external_stop': False,
                     'budget_exhausted': False, 'query': {'max_absolute_error': 0},
                     'query_success': True, 'false_stop': False}

    def test_reproduces_trace_and_rejects_modified_terminal_record(self):
        self.assertTrue(replay_case(self.case, self.points, self.points, 'free', set())['query_success'])
        changed = copy.deepcopy(self.case)
        changed['output_register'] = 0
        with self.assertRaisesRegex(ValueError, 'terminal state'):
            replay_case(changed, self.points, self.points, 'free', set())
        changed = copy.deepcopy(self.case)
        changed['query']['max_absolute_error'] = .01
        with self.assertRaisesRegex(ValueError, 'query error'):
            replay_case(changed, self.points, self.points, 'free', set())

    def test_false_stop_and_canonical_disagreement(self):
        case = dict(self.case, actions=[[5,0,0]], nodes=[], output_register=0,
                    steps=1, native_operations=0, query={'max_absolute_error': .6},
                    query_success=False, false_stop=True)
        result = replay_case(case, self.points, self.points, 'free', set())
        self.assertFalse(result['query_success'])
        self.assertEqual(result['first_disagreement']['disagreement'], 'action_head')
        self.assertEqual(result['first_disagreement']['training_state_exclusions'], [])


if __name__ == '__main__':
    unittest.main()
