"""Compare observable timing and signal identity to an invented signaling specification."""
import numpy as np
from executable.verifiers import audio_segments, frequency_label, visual_segments

def expected_segments(spec, message):
    events = []
    previous = 0
    for symbol in message:
        word = spec["codebook"][symbol]
        for pos, bit in enumerate(word):
            previous ^= int(bit)
            gap = spec["symbol_gap_ms"] if pos == len(word)-1 else spec["bit_gap_ms"]
            events.extend(((previous, spec["bit_ms"]), (2, gap)))
    return events

def observed_segments(directory, spec):
    if spec["modality"] == "visual":
        events = visual_segments(directory, spec)
    elif spec["modality"] == "audio":
        rate = spec["sample_rate"]
        samples = np.fromfile(directory/"audio.f32", dtype="<f4")
        events = [(frequency_label(chunk, rate, spec["frequencies_hz"]) if on else 2, start, end)
                  for on, start, end, chunk in audio_segments(samples, rate)]
    else:
        raise ValueError("Expected a visual or audio signal")
    return [(identity, end-start) for identity, start, end in events]

def edit_distance(expected, observed):
    previous = list(range(len(observed)+1))
    for index, (identity, duration) in enumerate(expected, 1):
        row = [index]
        for pos, (kind, length) in enumerate(observed, 1):
            cost = int(identity != kind or abs(duration-length) > 2.1)
            row.append(min(previous[pos]+1, row[-1]+1, previous[pos-1]+cost))
        previous = row
    return previous[-1]
