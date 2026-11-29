"""Boundary inversion, matched prompts and real guest-media decoder checks."""
import itertools
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np

from executable.tasks import task
from executable.controller_transfer import prompt
from executable.topology_transfer import variants, messages, acceptance, label_capacity, compile_candidate
from executable.topology_verifier import decode, verify
from executable.verifiers import decode_invented, VerificationError


def signal_segments(message, spec, reset=False):
    previous = 0
    cursor = 0
    segments = []
    for label in message:
        if reset:
            previous = 0
        word = spec['codebook'][label]
        for index, raw in enumerate(word):
            encoded = int(raw) ^ previous
            previous = encoded
            end = cursor + spec['bit_ms']
            gap = spec['symbol_gap_ms'] if index == len(word) - 1 else spec['bit_gap_ms']
            segments += [(encoded, cursor, end), (2, end, end + gap)]
            cursor = end + gap
    return segments


def fixture_source(spec):
    words = ','.join(json.dumps(spec['codebook'][label]) for label in 'ABCD')
    return '''void run(void) {
    char message[4096];
    int n=input_read(message,4096), cursor=0, previous=0;
    const char *words[]={''' + words + '''};
    for(int i=0;i<n;i++) {
        const char *word=words[message[i]-'A'];
        for(int j=0;word[j];j++) {
            int encoded=(word[j]-'0')^previous;
            previous=encoded;
            int gap=word[j+1]?''' + str(spec['bit_gap_ms']) + ':' + str(spec['symbol_gap_ms']) + ''';
            cursor=nc_bit_pulse(encoded,cursor,''' + str(spec['bit_ms']) + ''',gap);
        }
    }
    nc_finish_sequence(cursor);
}'''


class Topology(unittest.TestCase):
    def setUp(self):
        self.base = task('invented', 42001, 'visual')
        self.specs = variants(self.base)

    def test_exhaustive_short_messages_and_persistent_state(self):
        for condition, spec in self.specs.items():
            for length in range(1, 5):
                for letters in itertools.product('ABCD', repeat=length):
                    message = ''.join(letters)
                    recovered, _ = decode(signal_segments(message, spec), spec)
                    self.assertEqual(recovered, message, condition)
        spec = dict(self.base, codebook={'A':'001', 'B':'0100', 'C':'11101', 'D':'101'})
        with self.assertRaises(VerificationError):
            decode(signal_segments('AB', spec, reset=True), spec)

    def test_three_bit_compatibility_and_rejected_timing(self):
        rng = np.random.default_rng(191)
        for _ in range(100):
            message = ''.join(rng.choice(list('ABCD'), 17))
            segments = signal_segments(message, self.base)
            self.assertEqual(decode(segments, self.base)[0], decode_invented(segments, self.base)[0])
        segments = signal_segments('AB', self.specs['neutral-four'])
        # A long gap after only three bits is not a valid four-bit symbol.
        label, a, b = segments[5]
        segments[5] = (label, a, a + self.base['symbol_gap_ms'])
        with self.assertRaises(VerificationError):
            decode(segments, self.specs['neutral-four'])
        with self.assertRaises(VerificationError):
            decode(signal_segments('A', self.base)[:-1], self.base)

    def test_neutral_requests_only_differ_in_public_codebook(self):
        self.assertEqual(messages(self.base, 'original-three'), prompt(self.base))
        normal = None
        for condition in ['neutral-three', 'neutral-four', 'neutral-variable']:
            spec = self.specs[condition]
            chat = messages(spec, condition)
            content = chat[1]['content'].replace(json.dumps(spec['codebook']), '<CODEBOOK>')
            normalized = [chat[0], {'role':'user', 'content':content}]
            if normal is not None:
                self.assertEqual(normalized, normal)
            normal = normalized
        self.assertEqual(set(map(len, self.specs['neutral-four']['codebook'].values())), {4})
        self.assertEqual(set(map(len, self.specs['neutral-variable']['codebook'].values())), {3,4,5})

    def test_common_acceptance_domain(self):
        development, sealed, bound = acceptance(self.base, self.specs)
        self.assertEqual(len(set(development + sealed)), 6)
        self.assertFalse(set(development) & set(sealed))
        self.assertEqual(bound, min(label_capacity(s) for s in self.specs.values()))
        self.assertTrue(all(len(m) <= bound for m in development + sealed))

    def test_real_audio_and_framebuffer_outputs(self):
        from executable.runtime import execute
        parent = Path('artifacts/executable/request-diversity/prospective-1/single-7101')
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for condition in ['neutral-three', 'neutral-four', 'neutral-variable']:
                for modality in ['visual','audio']:
                    spec = dict(self.specs[condition], modality=modality)
                    target = root / (condition + '-' + modality)
                    backend = (parent / f'{modality}-instrumented.c').read_text()
                    result = compile_candidate(fixture_source(spec), 'c', target, spec, backend)
                    self.assertTrue(result['ok'], result)
                    for index, message in enumerate(['ABCD', 'DCBAABCD']):
                        output = target / ('case-' + str(index))
                        execution = execute(target / 'program.wasm', message, output)
                        verdict = verify(output, spec, message, execution)
                        self.assertTrue(verdict['passed'], verdict)
                        # The marker and observed message remain independent requirements.
                        self.assertFalse(verify(output, spec, message + 'A', execution)['passed'])
                        (output / 'text.txt').write_text('DONEDONE')
                        self.assertFalse(verify(output, spec, message, execution)['passed'])


if __name__ == '__main__':
    unittest.main()
