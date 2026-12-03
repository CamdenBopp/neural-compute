"""Test targeted phonetic coverage against the same amount of matched donor data."""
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


def examples(recordings, pronunciation, donors, symbols, voices):
    design, targets = [], []
    for (voice,word),audio in sorted(recordings.items()):
        if word in donors:
            measured = frame_features(timing.trim_unit(audio))
            edges = transferred_edges(donors[word],measured)
            design.append(features(pronunciation,symbols,voices,voice,("#",word,"#"),False,edges))
            targets.append(measured)
    return np.asarray(design), np.asarray(targets)


def run(out, plan_path, recordings, library):
    out.mkdir(parents=True,exist_ok=False)
    baseline = Path("artifacts/resonance/teacher-boundaries-1")
    upper = Path("artifacts/resonance/phoneme-highband-1")
    lexicon = speech.load(LEXICON)
    held = set(speech.load(baseline/"protocol.json")["held"])
    plan = speech.load(plan_path)
    if held != set(plan["held"]):
        raise ValueError("The donor plan uses a different evaluation split")
    prior = speech.load(baseline/"duration-prior.json")
    voices = sorted(speech.load(BANK/"voices.json"))
    symbols = sorted({"#", *(phone for phones in lexicon.values() for phone in phones)})
    archive = speech.load(baseline/"donor-audit.json")
    donors,rejected = teacher_donors(library,lexicon,held)
    if sorted(donors) != archive["accepted"] or rejected != archive["rejected"]:
        raise ValueError("Original alignment donors differ from the frozen experiment")
    base_x,base_y = examples(connected.samples(BANK/"connected-word-bank"),lexicon,donors,symbols,voices)
    with np.load(baseline/"normalization.npz") as stats:
        mean,scale = stats["center"],stats["scale"]
    captured = connected.samples(recordings/"connected-word-bank")
    fitted = {}
    cell_counts = {}
    losses = {}
    for name,role in (("targeted-contexts","target"),("matched-control","control")):
        new = {pair[role]:pair[f"{role}_phones"] for pair in plan["pairs"]}
        if set(new)&set(lexicon) or any(not set(phones)<=set(symbols) for phones in new.values()):
            raise ValueError("New words must be disjoint and use already observed phones")
        templates,mismatches = teacher_donors(library,new,held)
        if set(templates)!=set(new) or mismatches:
            raise ValueError(f"Unverified pronunciation for {name}: {mismatches}")
        training,target = examples(captured,new,templates,symbols,voices)
        if len(training) != len(new) * len(voices):
            raise ValueError(f"Incomplete matching for {name}")
        cell_counts[name] = len(training)
        x = np.concatenate([base_x,training])
        y = np.concatenate([base_y,target])
        mx.random.seed(SEED)
        model = Controller(x.shape[-1],False)
        losses[name] = train(model,x,(y-mean)/scale,1600)
        model.save_weights(str(out/f"{name}.safetensors"))
        fitted[name] = model
        print(name,"added",len(training),"recordings; normalized fit loss",losses[name],flush=True)
    if len(set(cell_counts.values()))!=1:
        raise ValueError("Training recording counts are not matched")
    specs = {row["uid"]:row for row in speech.load(BANK/"fresh-50/candidates.json")}
    highband = {row["uid"]:row["files"]["phone-highband"] for row in speech.load(upper/"audio.json")}
    engine = AcousticProduction()
    rows = []
    for ordinal,row in enumerate(speech.load(baseline/"audio.json")):
        uid = row["uid"]
        spec = specs[uid]
        words = repair.tokenise(spec["text"])
        voice = spec["voice_index"]
        x = np.asarray([features(lexicon,symbols,voices,voice,("#",word,"#"),False,
                                prior_edges(lexicon[word],prior)) for word in words])
        paths = {name:row["files"][name] for name in ("recorded","say","teacher-aligned")}
        paths["phone-highband"] = highband[uid]
        fixed_upper = speech.audio(highband[uid])-speech.audio(paths["teacher-aligned"])
        for name,model in fitted.items():
            values = iter(infer(model,x)*scale+mean)
            wave = sentence(engine,spec,lambda _:next(values),ordinal)
            for arm,signal in ((name,wave),(f"{name}-fixed-upper",wave+fixed_upper)):
                if np.max(abs(signal))>=.999:
                    raise ValueError(f"Clipping in {uid} {arm}")
                path = out/f"{uid}-{arm}.wav"
                repair.emit(path,signal)
                paths[arm] = str(path)
        rows.append(dict(row,files=paths))
    save(out/"audio.json",rows)
    save(out/"protocol.json",dict(held_word_types=sorted(held),known_base_recordings=len(base_x),
         added_recordings=cell_counts,fit_loss=losses,seed=SEED,updates=1600,
         matches="Both arms use the same macOS voices, scaffold, exact per-word phone counts and reference schedules.",
         coverage="eSpeak supports the planned phone strings. Native word boundaries use grapheme forced alignment. "
                  "Native phone strings have not been independently verified and remain a limitation.",
         duration_and_upper_band="Frozen independently estimated phone duration prior and same generated high-band residual.",
         no_runtime_tts=True,no_recording_lookup_at_runtime=True))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--plan",type=Path,required=True)
    parser.add_argument("--recordings",type=Path,required=True)
    parser.add_argument("--library",type=Path,required=True)
    args = parser.parse_args()
    run(args.out,args.plan,args.recordings,args.library)
