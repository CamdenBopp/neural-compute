"""Extract a nested sample of training words from the connected-speech archive."""
import argparse
from collections import defaultdict
from math import gcd
from pathlib import Path

import numpy as np
from scipy.io.wavfile import read
from scipy.signal import resample_poly

from media_library import unified_speech_say_timing as timing
from media_library import unified_speech_word_repair as repair
from media_library.unified_speech_strategy import load, save

SOURCE = Path("artifacts/source_filter/six-thousand")
STUDY = Path("artifacts/resonance")
VOICES = {1: 5, 2: 38, 3: 12}
SEED = 39117


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    vocabulary = set(load(STUDY/"teacher-boundaries-1/donor-audit.json")["accepted"])
    holdout = load(STUDY/"prospective-plan-1/prompts.json")
    holdout += load(STUDY/"teacher-boundaries-1/audio.json")
    protected = {tuple(repair.tokenise(r["text"])) for r in holdout}
    grouped = defaultdict(list)
    for row in load(SOURCE/"manifest.json"):
        words = tuple(repair.tokenise(row["text"]))
        if row["split"] == "train" and row["voice"] in VOICES and set(words) <= vocabulary and words not in protected:
            grouped[row["voice"]].append(row)
    rng = np.random.default_rng(SEED)
    selection = []
    for voice in sorted(VOICES):
        for rank, index in enumerate(rng.permutation(len(grouped[voice]))[:60]):
            selection.append(dict(grouped[voice][index], small=rank < 15))
    if len(selection) != 180:
        raise ValueError("The archive no longer has enough eligible source utterances")
    save(out/"selected-utterances.json", selection)
    aligner = timing.Aligner()
    pcm, index, offsets = [], [], [0]
    for i, row in enumerate(selection, 1):
        source = SOURCE/"teachers"/f"{row['id']}.wav"
        rate, signal = read(source)
        if signal.ndim != 1 or signal.dtype != np.int16:
            raise ValueError(f"Unexpected source audio format in {source}")
        divisor = gcd(rate, repair.RATE)
        active = resample_poly(signal.astype(np.float64)/32768, repair.RATE//divisor, rate//divisor)
        words = repair.tokenise(row["text"])
        spans = timing.timeline(active, aligner.boundaries(source, words))
        for word, (first, last) in zip(words, spans, strict=True):
            clip = np.rint(32767*repair.normalized(active[first:last])).astype(np.int16)
            pcm.append(clip)
            index.append(dict(word=word, voice=VOICES[row["voice"]], small=row["small"], utterance=row["id"]))
            offsets.append(offsets[-1]+len(clip))
        if i % 30 == 0:
            print(i, "/ 180 aligned", flush=True)
    np.savez_compressed(out/"local-segments.npz", pcm=np.concatenate(pcm), offsets=offsets)
    save(out/"segment-index.json", index)
    save(out/"protocol.json", dict(seed=SEED, source="Existing 6,000-sentence teacher archive", voices=VOICES,
         fixed_exclusion="Every labeled word must belong to the original accepted training vocabulary. "
                         "Exact evaluation sentence texts are excluded.",
         small_sentences=sum(r["small"] for r in selection), large_sentences=len(selection),
         small_words=sum(r["small"] for r in index), large_words=len(index),
         waveforms_distributed=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
