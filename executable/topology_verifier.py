"""Decode signal boundaries without assuming three bits per symbol.

This is a separate experimental decoder. Historical verifiers stay unchanged.
"""
from pathlib import Path
import numpy as np
from executable.verifiers import (VerificationError, expect_duration,
    visual_segments, audio_segments, frequency_label)
from executable.evaluation_contract import apply


def decode(segments, spec):
    inverse = {word: label for label, word in spec['codebook'].items()}
    if len(inverse) != len(spec['codebook']):
        raise VerificationError('Codebook words must be distinct')
    if not segments or len(segments) % 2:
        raise VerificationError('Every nonempty signal needs a following gap')
    if abs(spec['symbol_gap_ms'] - spec['bit_gap_ms']) <= 4.2:
        raise VerificationError('Gap duration classes overlap')
    previous = 0
    bits = ''
    decoded = []
    evidence = []
    cursor = 0
    for i in range(0, len(segments), 2):
        encoded, start, end = segments[i]
        silence, gap_start, gap_end = segments[i + 1]
        if encoded not in (0, 1) or silence != 2:
            raise VerificationError('Expected a carrier followed by silence')
        expect_duration(start, cursor, tolerance=.01)
        expect_duration(gap_start, end, tolerance=.01)
        expect_duration(end - start, spec['bit_ms'])
        duration = gap_end - gap_start
        boundary = abs(duration - spec['symbol_gap_ms']) <= 2.1
        expect_duration(duration, spec['symbol_gap_ms'] if boundary else spec['bit_gap_ms'])
        raw = encoded ^ previous
        previous = encoded
        bits += str(raw)
        evidence.append({'encoded': encoded, 'raw': raw, 'start_ms': start,
                         'end_ms': end, 'symbol_boundary': boundary})
        if boundary:
            if bits not in inverse:
                raise VerificationError('Observed symbol outside the codebook: ' + bits)
            decoded.append(inverse[bits])
            bits = ''
        cursor = gap_end
    if bits:
        raise VerificationError('Missing final symbol gap')
    return ''.join(decoded), evidence


def verify(directory, spec, expected, execution):
    try:
        if not execution.get('ok'):
            raise VerificationError('Execution failed: ' + execution.get('error', 'unknown'))
        if spec['modality'] == 'visual':
            segments = visual_segments(directory, spec)
        elif spec['modality'] == 'audio':
            rate = execution.get('sample_rate')
            if rate != spec['sample_rate']:
                raise VerificationError('Incorrect PCM rate')
            samples = np.fromfile(Path(directory) / 'audio.f32', dtype='<f4')
            segments = [(frequency_label(data, rate, spec['frequencies_hz']) if active else 2, a, b)
                        for active, a, b, data in audio_segments(samples, rate)]
        else:
            raise VerificationError('This experiment supports audio and visual only')
        recovered, evidence = decode(segments, spec)
        verdict = {'passed': recovered == expected, 'decoded': recovered, 'expected': expected,
                   'evidence': evidence, 'error': None if recovered == expected else 'Decoded message mismatch'}
    except (VerificationError, ValueError, OSError, KeyError) as error:
        verdict = {'passed': False, 'error': str(error), 'expected': expected}
    return apply(directory, verdict, {'text_exact': 'DONE'})
