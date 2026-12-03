"""Train the same phone planner with small and large nested connected-speech samples."""
import argparse
from collections import Counter
from pathlib import Path

import mlx.core as mx
import numpy as np

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_say_timing as timing
from media_library import unified_speech_word_repair as repair
from media_library.unified_speech_strategy import load, save

from .context_training import examples
from .experiment import train
from .phone_text import PhoneText
from .phoneme_production import Controller, LEXICON, SEED, features
from .teacher_boundaries import teacher_donors, transferred_edges
from .word_production import BANK, frame_features

ROOT = Path("artifacts/resonance")


def run(out, archive, lib):
    out.mkdir(parents=True, exist_ok=False)
    lexicon = load(LEXICON)
    frozen = ROOT/"teacher-boundaries-1"
    donor_record = load(frozen/"donor-audit.json")
    held = set(donor_record["held"])
    donors, rejected = teacher_donors(lib, lexicon, held)
    if sorted(donors) != donor_record["accepted"] or rejected != donor_record["rejected"]:
        raise ValueError("Original phone supervision no longer matches")
    voices = sorted(load(BANK/"voices.json"))
    symbols = sorted({"#", *(p for seq in lexicon.values() for p in seq)})
    base_x, base_y = examples(connected.samples(BANK/"connected-word-bank"), lexicon, donors, symbols, voices)
    with np.load(frozen/"normalization.npz") as data:
        center, scale = data["center"], data["scale"]
    index = load(archive/"segment-index.json")
    more_x, more_y = [], []
    with np.load(archive/"local-segments.npz") as data:
        pcm, offsets = data["pcm"], data["offsets"]
    for i, row in enumerate(index):
        voice, word = row["voice"], row["word"]
        if word not in donors or word in held:
            raise ValueError(f"Unexpected training word: {word}")
        segment = timing.trim_unit(pcm[offsets[i]:offsets[i+1]])
        y = frame_features(segment)
        edges = transferred_edges(donors[word], y)
        x = features(lexicon, symbols, voices, voice, ("#",word,"#"),False,edges)
        more_x.append(x)
        more_y.append(y)
    more_x, more_y = np.asarray(more_x), np.asarray(more_y)
    size = base_x.shape[-1]
    small = np.array([row["small"] for row in index], dtype=bool)
    training = {}
    for arm, selected in (("archive-small",small),("archive-large",np.ones(len(index),dtype=bool))):
        mx.random.seed(SEED)
        model = Controller(size,False)
        x = np.concatenate([base_x,more_x[selected]])
        y = np.concatenate([base_y,more_y[selected]])
        loss = train(model,x,(y-center)/scale,1600)
        model.save_weights(str(out/f"{arm}.safetensors"))
        distribution = Counter(row["voice"] for row,include in zip(index,selected,strict=True) if include)
        training[arm] = dict(added_words=int(selected.sum()), per_voice=dict(distribution), normalized_loss=loss)
        print(arm, training[arm], flush=True)
    save(out/"training-summary.json",dict(base_words=len(base_x),training=training,held_word_types=sorted(held)))
    render(out)


def render(out):
    receipt = load(out/"training-summary.json")
    plan = ROOT/"prospective-plan-1"
    prompts = load(plan/"prompts.json")
    engine = PhoneText(ROOT/"prospective-clock-1",load(plan/"extra-pronunciations.json"))
    size = 3*len(engine.symbols)+len(engine.voices)+4
    models = {}
    for arm in receipt["training"]:
        model = Controller(size,False)
        model.load_weights(str(out/f"{arm}.safetensors"))
        models[arm] = model
    engine.low.update(models)
    baseline = {row["uid"]:row for row in load(ROOT/"prospective-scores-1/audio.json")}
    rows = []
    for ordinal, row in enumerate(prompts):
        uid = row["uid"]
        paths = baseline[uid]["files"].copy()
        for arm in models:
            wave, intervals = engine.render(row,ordinal,arm)
            if intervals != [tuple(span) for span in baseline[uid]["intervals"]]:
                raise ValueError("Clock changed during the data scale comparison")
            audio = out/f"{uid}-{arm}.wav"
            repair.emit(audio,wave)
            paths[arm] = str(audio)
        rows.append(dict(row,files=paths))
    save(out/"audio.json",rows)
    save(out/"protocol.json",dict(**receipt,new_spellings=sorted(load(plan/"extra-pronunciations.json")),
         seed=SEED,updates=1600,sample_design="Nested 45 and 180 source sentences, balanced across the same three voices. "
         "Both add to the same 392 base segments. Every extra utterance uses only accepted training words. "
         "Two models start from the same seed with the same update count and base normalization.",
         frozen="Text-only clock, within-word phone priors, upper-band model and numerical waveform generator. "
         "Only the low-band phone-to-controls planner is retrained.",
         reference_audio_used_in_generation=False))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--archive",type=Path)
    parser.add_argument("--library",type=Path)
    parser.add_argument("--render-existing",action="store_true")
    args=parser.parse_args()
    if args.render_existing:
        render(args.out)
    elif args.archive is not None and args.library is not None:
        run(args.out,args.archive,args.library)
    else:
        parser.error("Provide --archive and --library for training")
