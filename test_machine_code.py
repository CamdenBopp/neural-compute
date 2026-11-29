"""Leakage, masking, trace and native-label contract checks."""

import gzip
import json
import unittest
from pathlib import Path

import numpy as np

from machine_ablation import load_corpus, mask_inputs, training_batch
from trace_ablation import load_trace_targets


ROOT = Path(__file__).parent


class MachineCorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus, cls.codes, cls.outputs, cls.training, cls.testing = load_corpus(ROOT / 'artifacts/machine-code/corpus.json')

    def test_program_and_coefficient_splits_are_disjoint(self):
        self.assertEqual((len(self.training), len(self.testing)), (84, 24))
        self.assertFalse(set(self.training) & set(self.testing))
        records = self.corpus['programs']
        training = {(records[i]['a'], records[i]['b']) for i in self.training}
        testing = {(records[i]['a'], records[i]['b']) for i in self.testing}
        self.assertFalse(training & testing)

    def test_query_is_not_a_demonstration_and_odd_coordinates_never_train(self):
        support, codes, queries, targets = training_batch(
            np.random.default_rng(729), self.training, self.codes, self.outputs, 'code-and-io', batch_size=512)
        support_x = np.rint(support[..., 0] * 31).astype(int)
        query_x = np.rint(queries[:, 0] * 31).astype(int)
        self.assertTrue(np.all(support_x % 2 == 0))
        self.assertTrue(np.all(query_x % 2 == 0))
        self.assertFalse(np.any(support_x == query_x[:, None]))
        self.assertTrue(all(len(set(row)) == 4 for row in support_x))
        self.assertEqual(codes.shape, (512, 64))
        self.assertEqual(targets.shape, (512,))

    def test_ablations_mask_only_the_intended_input(self):
        support = np.ones((3, 4, 2), dtype=np.float32)
        codes = np.full((3, 64), 127, dtype=np.int32)
        io, hidden_code = mask_inputs(support, codes, 'io-only')
        hidden_io, code = mask_inputs(support, codes, 'code-only')
        np.testing.assert_array_equal(io, support)
        np.testing.assert_array_equal(code, codes)
        self.assertTrue(np.all(hidden_code == 0))
        self.assertTrue(np.all(hidden_io == 0))

    def test_every_trace_matches_native_labels_and_instruction_offsets(self):
        programs = {r['name']: r for r in self.corpus['programs']}
        count = 0
        with gzip.open(ROOT / 'artifacts/machine-code/execution-traces.jsonl.gz', 'rt') as source:
            for line in source:
                trace = json.loads(line)
                program = programs[trace['program']]
                self.assertEqual(trace['output'], program['outputs'][trace['input']])
                self.assertEqual([s['pc_offset'] for s in trace['states_before_instructions']],
                                 [i['offset'] for i in program['instructions']])
                final = trace['final_x0_to_x15'][0] & 0xffffffff
                final = final - 0x100000000 if final >= 0x80000000 else final
                self.assertEqual(final, trace['output'])
                count += 1
        self.assertEqual(count, 3456)

    def test_auxiliary_targets_preserve_signed_results_and_exclude_padding(self):
        targets, masks = load_trace_targets(self.corpus, ROOT / 'artifacts/machine-code/execution-traces.jsonl.gz')
        self.assertEqual(targets.shape, (108, 32, 8, 3))
        self.assertEqual(masks.shape, targets.shape)
        for i, record in enumerate(self.corpus['programs']):
            last = len(record['instructions'])
            np.testing.assert_allclose(targets[i, :, last, 0], self.outputs[i], atol=1e-7)
            self.assertTrue(np.all(masks[i, :, :last + 1] == 1))
            self.assertTrue(np.all(masks[i, :, last + 1:] == 0))


if __name__ == '__main__':
    unittest.main()
