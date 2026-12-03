"""Compare established recorded-unit pipelines and a tied-envelope resonance control."""
import argparse
from pathlib import Path

import numpy as np

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_say_timing as timing
from media_library import unified_speech_strategy as speech
from media_library import unified_speech_word_repair as repair

from .experiment import save
from .split_excitation import SplitProduction, measured_controls
from .word_production import BANK, WIDTH, sentence


def tie_envelopes(controls):
    tied = controls.copy()
    noise_start = WIDTH + 1
    harmonic = np.exp(controls[:, :WIDTH] + controls[:, WIDTH, None])
    noise = np.exp(controls[:, noise_start:noise_start + WIDTH]
                   + controls[:, noise_start + WIDTH, None])
    envelope = np.hypot(harmonic, noise)
    shared = np.log(np.maximum(envelope / envelope.mean(axis=1, keepdims=True), .03))
    tied[:, :WIDTH] = shared
    tied[:, noise_start:noise_start + WIDTH] = shared
    return tied


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    archive = BANK / "fresh-50"
    matched = Path("artifacts/resonance/matched-word-1")
    specs = {row["uid"]: row for row in speech.load(archive / "candidates.json")}
    automatic = {row["uid"]: row["files"]["automatic"]
                 for row in speech.load(archive / "selected-audio.json")}
    isolated = repair.units(BANK)
    carrier = connected.samples(BANK / "connected-word-bank")
    tied = {}
    engine = SplitProduction()
    results = []
    for ordinal, row in enumerate(speech.load(matched / "audio.json")):
        uid = row["uid"]
        spec = specs[uid]
        voice = spec["voice_index"]
        count = len(speech.audio(spec["reference"]))
        for word in repair.tokenise(spec["text"]):
            key = voice, word
            if key not in tied:
                tied[key] = tie_envelopes(measured_controls(timing.trim_unit(carrier[key])))

        recordings = timing.place(spec["text"], voice, isolated, spec["intervals"], count)
        resynthesis = sentence(engine, spec, lambda word: tied[voice, word], ordinal)
        files = {arm: row["files"][arm] for arm in ("recorded", "say")}
        files["recorded-automatic"] = automatic[uid]
        if len(speech.audio(automatic[uid])) != count:
            raise ValueError(f"Mismatched archived automatic timeline for {uid}")
        for name, signal in (("recorded-isolated", recordings), ("tied-measured", resynthesis)):
            if len(signal) != count:
                raise ValueError(f"Mismatched timeline for {uid} {name}")
            path = out / f"{uid}-{name}.wav"
            repair.emit(path, signal)
            files[name] = str(path)
        results.append(dict(row, files=files))
    save(out / "audio.json", results)
    save(out / "protocol.json", dict(
        cases=len(results), reference="Same frozen word intervals, voices, text, and sample count",
        recorded_isolated="Original saved isolated clips with full-sentence timing and short joins",
        recorded_automatic="Frozen selected carrier-word waveform joins from the previous two-ASR guard. "
                           "Held-back Whisper small scores were not used for selection.",
        tied_measured="Same split renderer, measured pitch, lane RMS, frame density and phase seeds. "
                      "Each envelope is replaced by a common normalized energy-combined envelope.",
        no_manual_repairs=True, online_tts_calls=0))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
