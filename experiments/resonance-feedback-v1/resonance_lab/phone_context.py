"""Test one-sided phone context on unseen words with fixed recordings and timings."""
import argparse
from pathlib import Path

import mlx.core as mx
import numpy as np

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_say_timing as timing
from media_library import unified_speech_strategy as speech
from media_library import unified_speech_word_repair as repair

from .experiment import infer, save, train
from .phoneme_production import Controller, LEXICON, SEED, features
from .teacher_boundaries import prior_edges, teacher_donors, transferred_edges
from .word_production import AcousticProduction, BANK, frame_features, sentence


def masked_context(x, vocabulary, *, left, right):
    features = x.copy()
    if not left:
        features[..., :vocabulary] = 0
    if not right:
        features[..., 2*vocabulary:3*vocabulary] = 0
    return features


def prediction(model, design, vocabulary, mode):
    if mode == "center":
        return infer(model, masked_context(design,vocabulary,left=False,right=False))
    left = infer(model, masked_context(design,vocabulary,left=True,right=False))
    right = infer(model, masked_context(design,vocabulary,left=False,right=True))
    return (left + right) / 2


def run(out, lib):
    out.mkdir(parents=True,exist_ok=False)
    baseline = Path("artifacts/resonance/teacher-boundaries-1")
    upper = Path("artifacts/resonance/phoneme-highband-1")
    lexicon = speech.load(LEXICON)
    held = set(speech.load(baseline/"protocol.json")["held"])
    audit = speech.load(baseline/"donor-audit.json")
    prior = speech.load(baseline/"duration-prior.json")
    donors,rejected = teacher_donors(lib,lexicon,held)
    if sorted(donors) != audit["accepted"] or rejected != audit["rejected"] or held.intersection(donors):
        raise ValueError("Expected the frozen alignment donor set")
    bank = connected.samples(BANK/"connected-word-bank")
    voices = sorted(speech.load(BANK/"voices.json"))
    symbols = sorted({"#", *(phone for word in lexicon.values() for phone in word)})
    vocabulary = len(symbols)
    design, tracks = [], []
    for (voice,word),pcm in sorted(bank.items()):
        if word not in donors:
            continue
        measured = frame_features(timing.trim_unit(pcm))
        edges = transferred_edges(donors[word], measured)
        design.append(features(lexicon,symbols,voices,voice,("#",word,"#"),False,edges))
        tracks.append(measured)
    x,t = np.asarray(design), np.asarray(tracks)
    mean = t.mean(axis=(0,1))
    scale = t.std(axis=(0,1)).clip(min=.08)
    center = masked_context(x,vocabulary,left=False,right=False)
    left = masked_context(x,vocabulary,left=True,right=False)
    right = masked_context(x,vocabulary,left=False,right=True)
    models = {}
    for name, inputs, truth in (("center",center,t),
                                ("single-neighbor",np.concatenate([left,right]),np.concatenate([t,t]))):
        mx.random.seed(SEED)
        model = Controller(x.shape[-1],False)
        loss = train(model,inputs,(truth-mean)/scale,1600)
        model.save_weights(str(out/f"{name}.safetensors"))
        models[name] = model
        print(name,"normalized fit loss",loss,flush=True)
    np.savez(out/"normalization.npz",center=mean,scale=scale)
    specs = {row["uid"]:row for row in speech.load(BANK/"fresh-50/candidates.json")}
    highband = {row["uid"]:row["files"]["phone-highband"] for row in speech.load(upper/"audio.json")}
    engine = AcousticProduction()
    results = []
    for ordinal,row in enumerate(speech.load(baseline/"audio.json")):
        uid = row["uid"]
        spec = specs[uid]
        voice = spec["voice_index"]
        words = repair.tokenise(spec["text"])
        inputs = np.asarray([features(lexicon,symbols,voices,voice,("#",word,"#"),False,
                                     prior_edges(lexicon[word],prior)) for word in words])
        paths = {k:row["files"][k] for k in ("recorded","say","teacher-aligned")}
        paths["phone-highband"] = highband[uid]
        fixed_upper = speech.audio(highband[uid])-speech.audio(paths["teacher-aligned"])
        for name,model in models.items():
            controls = iter(prediction(model,inputs,vocabulary,name)*scale+mean)
            wave = sentence(engine,spec,lambda _:next(controls),ordinal)
            for arm,signal in ((name,wave),(f"{name}-fixed-upper",wave+fixed_upper)):
                if np.max(abs(signal)) >= .999:
                    raise ValueError(f"Clipping in {arm} {uid}")
                path = out/f"{uid}-{arm}.wav"
                repair.emit(path,signal)
                paths[arm] = str(path)
        results.append(dict(row,files=paths))
    save(out/"audio.json",results)
    save(out/"protocol.json",dict(held_word_types=sorted(held),training_word_types=sorted(donors),
         training_recordings=len(x),seed=SEED,updates=1600,base_controller="Same MLP and target controls as teacher-aligned",
         center="Remove both neighbor inputs at training and inference",
         single_neighbor="Train with each side separately masked. Average the left- and right-conditioned control predictions.",
         fixed_upper="Use the same generated upper-band difference waveform from the frozen phoneme-only comparison. "
                     "No carrier or human voice recording enters the rendered arms.",
         timing="Reuse frozen external word boundaries and phoneme-duration priors",
         inference_recording_lookups=0,inference_tts_calls=0))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--library",type=Path,required=True)
    args=parser.parse_args()
    run(args.out,args.library)
