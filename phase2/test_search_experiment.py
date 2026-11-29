"""Protocol tests without loading a neural model or changing historical data."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np

from phase2 import search_experiment as study


class SearchProtocol(unittest.TestCase):
    def test_historical_coordinate_rule_and_family_sizes(self):
        support, query = study.coordinates(202, 2, 3)
        rng = np.random.default_rng(np.random.SeedSequence([29001, 202, 2, 3]))
        np.testing.assert_array_equal(support, rng.uniform(-.75, .75, (16, 2)))
        np.testing.assert_array_equal(query, rng.uniform(-.75, .75, (512, 2)))
        self.assertEqual({k:len(v) for k,v in study.groups().items()},
                         {'iid':110,'combinations':58,'balanced':14,'long_4':16,'long_6':16})

    def test_native_actor_records_once_and_reuses_without_sampling(self):
        actor = {'id':'uniform-101','method':'uniform','seed':101,'checkpoint':None}
        plan = {'budgets':[64,256],'max_operations':3,'support_max_tolerance':1e-7,
                'query_max_tolerance':1e-5,'scope':'native protocol fixture'}
        tasks = {'iid':[((0,0,1),)], 'balanced':[((1,0,1),)]}
        with tempfile.TemporaryDirectory() as tmp, patch.object(study,'checked',return_value=plan), \
                patch.object(study,'groups',return_value=tasks):
            root = Path(tmp)
            study.evaluate(root,actor)
            record = json.loads((root/actor['id']/'complete.json').read_text())
            self.assertEqual(record['cases'],2)
            for family in tasks:
                case=json.loads((root/actor['id']/f'{family}-0.json').read_text())
                self.assertEqual(case['independent_query_programs'],1)
                for row in case['budgets'].values():
                    self.assertTrue(row['query_success'])
                    self.assertEqual(row['neural_state_encodes'],0)
            with patch.object(study,'search',side_effect=AssertionError('completed actor rerun')):
                study.evaluate(root,actor)

    def test_partial_actor_stops_and_full_run_requires_smoke(self):
        actor={'id':'uniform-101','method':'uniform','seed':101,'checkpoint':None}
        with tempfile.TemporaryDirectory() as tmp, patch.object(study,'checked',return_value={'actors':[actor]}):
            root=Path(tmp)
            with self.assertRaisesRegex(RuntimeError,'smoke'):
                study.run(root)
            (root/actor['id']).mkdir()
            with self.assertRaises(FileExistsError):
                study.run(root,native_only=True)
            self.assertEqual(json.loads((root/'status.json').read_text())['state'],'stopped_for_inspection')


if __name__=='__main__':unittest.main()
