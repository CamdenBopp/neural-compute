"""Baseline batch identity and one-update gradient checks for every curriculum."""
import io
from pathlib import Path
import tempfile
import unittest
import numpy as np
import mlx.core as mx
from mlx.utils import tree_flatten
from phase2.adaptive import AdaptiveController
from phase2.control_tasks import task_splits
from phase2.control_training import trace_batch
from phase2.exposure_training import batch, train


class ExposureTraining(unittest.TestCase):
    def test_random_batch_matches_original_training_batch(self):
        splits=task_splits('free')
        for seed in [101,202,303]:
            actual,_=batch(None,'random',splits,seed,3,2,io.StringIO())
            expected,_=trace_batch(seed,3,splits['training'],'free',splits['held_semantic_ids'],2)
            for a,b in zip(actual,expected):np.testing.assert_array_equal(a,b)

    def test_all_curricula_update_both_architectures_without_nonfinite_loss(self):
        splits=task_splits('free')
        for recurrent in [True,False]:
            for curriculum in ['clean','random','on_policy']:
                mx.random.seed(71001);model=AdaptiveController(recurrent)
                before=[np.array(v) for _,v in tree_flatten(model.parameters())]
                with tempfile.TemporaryDirectory() as tmp:
                    result=train(model,curriculum,splits,71001,1,Path(tmp),2)
                    self.assertTrue(np.isfinite(result['loss_curve'][0]['loss']))
                    self.assertGreater(result['statistics']['states'],0)
                    self.assertEqual(result['episodes'],2)
                    if curriculum=='on_policy':self.assertGreater(result['statistics']['policy_calls'],0)
                after=[np.array(v) for _,v in tree_flatten(model.parameters())]
                self.assertTrue(any(not np.array_equal(a,b) for a,b in zip(before,after)))
                del model;mx.clear_cache()


if __name__=='__main__':unittest.main()
