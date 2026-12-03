"""Learn generated high-band envelopes from phones with word identities held out."""
import argparse
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import numpy as np

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_say_timing as timing
from media_library import unified_speech_strategy as speech
from media_library import unified_speech_word_repair as repair

from .experiment import infer, save, train
from .highband_release import POSITIONS, RANGES, controls, extend
from .phoneme_production import LEXICON, SEED, features
from .teacher_boundaries import prior_edges, teacher_donors, transferred_edges
from .word_production import BANK, TIMES, frame_features


def interpolate(tracks, source, target):
    return np.column_stack([np.interp(target, source, track) for track in tracks.T]).astype(np.float32)


def context_audit(lexicon, training, held):
    def triples(word):
        padded = ["#", *lexicon[word], "#"]
        return list(zip(padded,padded[1:],padded[2:]))

    observed = {context for word in training for context in triples(word)}
    bigrams = {(a,b) for a,b,_ in observed} | {(b,c) for _,b,c in observed}
    return {word:dict(observed_triples=sum(context in observed for context in triples(word)),
                      phone_count=len(lexicon[word]),phonemes=lexicon[word],
                      observed_left_bigrams=sum((a,b) in bigrams for a,b,_ in triples(word)),
                      observed_right_bigrams=sum((b,c) in bigrams for _,b,c in triples(word)))
            for word in sorted(held)}


def fit(examples, targets, emphasis):
    mx.random.seed(SEED)
    x = examples.reshape(-1, examples.shape[-1])
    y = targets.reshape(-1, targets.shape[-1])
    center, scale = y.mean(axis=0), y.std(axis=0).clip(min=.08)
    model = nn.Sequential(nn.Linear(x.shape[-1],64), nn.GELU(), nn.Linear(64,64),
                          nn.GELU(), nn.Linear(64,len(RANGES)))
    if emphasis:
        # Append one extra copy of the upper third of frames by measured high-band energy.
        energy = np.mean(np.exp(2*y), axis=1)
        emphasis_frames = np.flatnonzero(energy >= np.quantile(energy, 2/3))
        x = np.concatenate([x, x[emphasis_frames]])
        y = np.concatenate([y, y[emphasis_frames]])
    loss = train(model, x, (y-center)/scale, 1600)
    return model, center, scale, loss


def run(out, lib):
    out.mkdir(parents=True, exist_ok=False)
    baseline = Path("artifacts/resonance/teacher-boundaries-1")
    lexicon = speech.load(LEXICON)
    held = set(speech.load(baseline/"protocol.json")["held"])
    audit = speech.load(baseline/"donor-audit.json")
    priors = speech.load(baseline/"duration-prior.json")
    donors, rejected = teacher_donors(lib, lexicon, held)
    if sorted(donors) != audit["accepted"] or rejected != audit["rejected"] or held.intersection(donors):
        raise ValueError("The donor set differs from the frozen low-band experiment")
    save(out/"phone-context-audit.json", context_audit(lexicon, donors, held))
    bank = connected.samples(BANK/"connected-word-bank")
    voices = sorted(speech.load(BANK/"voices.json"))
    symbols = sorted({"#", *(phone for word in lexicon.values() for phone in word)})
    x, y = [], []
    for (voice, word), pcm in sorted(bank.items()):
        if word not in donors:
            continue
        clip = timing.trim_unit(pcm)
        edges = transferred_edges(donors[word], frame_features(clip))
        x.append(features(lexicon,symbols,voices,voice,("#",word,"#"),False,edges))
        y.append(interpolate(controls(clip), POSITIONS, TIMES))
    x, y = np.asarray(x), np.asarray(y)
    models = {name:fit(x, y, emphasis) for name, emphasis in (("phone-highband",False),
                                                            ("phone-release-emphasis",True))}
    for name, (model, center, scale, loss) in models.items():
        model.save_weights(str(out/f"{name}.safetensors"))
        np.savez(out/f"{name}-normalization.npz", center=center, scale=scale)
        print(name, "fit loss", loss, flush=True)
    specs = {r["uid"]:r for r in speech.load(BANK/"fresh-50/candidates.json")}
    carrier_upper = {}
    rows = []
    for ordinal, row in enumerate(speech.load(baseline/"audio.json")):
        uid = row["uid"]
        words = repair.tokenise(row["text"])
        voice = specs[uid]["voice_index"]
        base = speech.audio(row["files"]["teacher-aligned"])
        tokens = sorted(set(words))
        design = []
        for word in tokens:
            edges = prior_edges(lexicon[word], priors)
            design.append(features(lexicon,symbols,voices,voice,("#",word,"#"),False,edges))
        paths = {name:row["files"][name] for name in ("say","recorded","teacher-aligned")}
        for name, (model, center, scale, _) in models.items():
            raw = infer(model, np.asarray(design))*scale+center
            raw = np.clip(raw, np.log(1e-4), 0)
            tracks = {(voice, word):interpolate(value, TIMES, POSITIONS) for word, value in zip(tokens, raw, strict=True)}
            signal = extend(base, row["intervals"], words, voice, tracks, ordinal)
            path = out/f"{uid}-{name}.wav"
            repair.emit(path, signal)
            paths[name] = str(path)
        # Score the representation ceiling only after all learned renders for this utterance are saved.
        for word in tokens:
            key = voice, word
            if key not in carrier_upper:
                carrier_upper[key] = controls(timing.trim_unit(bank[key]))
        signal = extend(base, row["intervals"], words, voice, carrier_upper, ordinal)
        path = out/f"{uid}-measured-highband-ceiling.wav"
        repair.emit(path, signal)
        paths["measured-highband-ceiling"] = str(path)
        rows.append(dict(row, files=paths))
    save(out/"audio.json", rows)
    save(out/"protocol.json", dict(held_word_types=sorted(held),training_word_types=sorted(donors),
         training_recordings=len(x), test_sentences=len(rows), seed=SEED, bands_hz=RANGES,
         inherited_timing="Same frozen utterance word timing and trained low-band phone durations",
         learned_inputs="Neighboring phones within the word, voice ID, and normalized time. No word ID or held-out audio.",
         emphasis="Same optimizer, step count, seed and normalizer. Double sample the top-energy third of training frames.",
         ceiling="Measured high-band envelopes from independent carriers, including withheld types, added only for diagnostic scoring.",
         learned_inference_tts_calls=0, learned_inference_recording_lookups=0))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--library", type=Path, required=True)
    args = parser.parse_args()
    run(args.out, args.library)
