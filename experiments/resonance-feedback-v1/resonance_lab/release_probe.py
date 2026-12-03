"""Local diagnostic for the ambiguously heard map and gate consonant releases."""
import argparse
from pathlib import Path

import numpy as np
from scipy.signal import periodogram

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_say_timing as timing
from media_library import unified_speech_strategy as speech
from media_library import unified_speech_word_repair as repair

from .experiment import save
from .word_production import BANK

UID = "new-17"
RELEASE_MS = {"map": 32, "gate": 48}


def select(rows):
    return next(row for row in rows if row["uid"] == UID)


def patch(signal, carrier, first, stop, duration):
    width = round(duration * repair.RATE / 1000)
    donor = repair.time_scale(timing.trim_unit(carrier), stop-first)[-width:]
    fade = round(.002 * repair.RATE)
    ramp = .5 - .5*np.cos(np.linspace(0, np.pi, fade))
    blend = np.ones(width)
    blend[:fade], blend[-fade:] = ramp, ramp[::-1]
    start = stop-width
    signal[start:stop] = signal[start:stop] * (1-blend) + donor * blend
    return start, stop


def release_energy(wave):
    frequency, power = periodogram(wave, fs=repair.RATE, window="hann")
    return [float(10*np.log10(max(np.sum(power[(frequency>=low)&(frequency<high)]), 1e-15)))
            for low, high in ((300, 1500), (1500, 3000), (3000, 4000), (4000, 5300))]


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    archive = BANK/"fresh-50"
    specs = select(speech.load(archive/"candidates.json"))
    source = select(speech.load(Path("artifacts/resonance/noise-recurrence-2/audio.json")))
    carrier = connected.samples(BANK/"connected-word-bank")
    candidate = speech.audio(source["files"]["structured-jitter"])
    reference = speech.audio(source["files"]["say"])
    words = repair.tokenise(specs["text"])
    files = {"original":source["files"]["structured-jitter"], "full-sentence-reference":source["files"]["say"]}
    positions = {}
    for arm, targets in (("map-release", ("map",)), ("gate-release", ("gate",)),
                         ("both-releases", ("map", "gate"))):
        wave = candidate.copy()
        for word in targets:
            first, stop = specs["intervals"][words.index(word)]
            positions[word] = patch(wave, carrier[specs["voice_index"], word], first, stop, RELEASE_MS[word])
        path = out/f"{arm}.wav"
        repair.emit(path, wave)
        files[arm] = str(path)
    profiles = {word: {"generated":release_energy(candidate[a:b]), "reference":release_energy(reference[a:b])}
                for word, (a,b) in positions.items()}
    save(out/"audio.json", [dict(uid=UID,text=source["text"],voice=source["voice"],group=source["group"],files=files)])
    donor_records = speech.load(BANK/"connected-word-bank/manifest.json")["word_carriers"]
    save(out/"protocol.json", dict(positions=positions, durations_ms=RELEASE_MS, profiles_db=profiles,
         carriers={word:donor_records[word][0] for word in RELEASE_MS},
         purpose="Single utterance diagnostic using separately recorded same-voice releases. "
                 "The reference waveform is used for measurements and scoring only. "
                 "This explicit waveform patch does not belong to the learned synthesis path."))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
