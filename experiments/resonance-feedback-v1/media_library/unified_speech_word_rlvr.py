"""Learn when to invoke the word-level correction using whole-sentence verifier rewards."""
import argparse
from pathlib import Path
import json
from collections import Counter

import numpy as np
from scipy.signal import resample_poly

from . import unified_speech_strategy as pilot
from . import unified_speech_word_repair as repair

ACTIONS = ("baseline", "fixed-anchor")
OLDER = pilot.ROOT / "speech-strategy-pilot-2"


def candidates(folder):
    rows = pilot.load(folder/"train"/"cases.json")
    old = {r["uid"]:r for r in map(json.loads,(folder/"train"/"rollouts.jsonl").read_text().splitlines())}
    counts = Counter()
    for row in rows:
        voice = row["voice_index"]
        if counts[voice] == (1 if folder == OLDER else 2):
            continue
        counts[voice] += 1
        baseline = next(x for x in old[row["uid"]]["trials"] if x["strategy"]=="griffin-12")
        yield row, baseline


def grade(out, device):
    import torch
    import whisper

    from .unified_say_diagnostic_asr import edits, tokens

    vocab, voices = repair.inventory()
    anchors = repair.anchors(repair.units(out),vocab,voices)
    word_ids = {w:i for i,w in enumerate(vocab)}
    cases = [(kind,row,old) for kind,folder in (("short",OLDER),("long",repair.PRIOR))
             for row,old in candidates(folder)]
    assert len(cases) == 24
    trace = out/"rlvr-cases.jsonl"
    done = {r["uid"] for r in map(json.loads,trace.read_text().splitlines())} if trace.exists() else set()
    if len(done)==len(cases):
        return
    torch.set_num_threads(3)
    recognizer = whisper.load_model(str(Path.home()/".cache/whisper/base.en.pt"),device="cpu")
    if device=="mps":
        recognizer.alignment_heads = recognizer.alignment_heads.to_dense()
        recognizer.to(device)
    for kind,row,old in cases:
        if row["uid"] in done:
            continue
        text = tokens(row["text"])
        ref = pilot.audio(row["files"]["say"])
        feature = [pilot.log_mel(ref,n) for n in (256,512)]
        with np.load(row["input"]) as data:
            baseline, durations = data["spectra"], data["durations"]
        spoken = anchors[row["voice_index"],[word_ids[w] for w in text]]
        signal = repair.synthesize(.15*baseline+.85*spoken,durations,"griffin-12")[0]
        signal = np.rint(signal*32767).astype("<i2").astype(np.float64)/32768
        xin = resample_poly(signal.astype(np.float32),640,441)
        with torch.inference_mode():
            detected = recognizer.transcribe(xin,language="en",fp16=False,temperature=0,
                condition_on_previous_text=False,verbose=None)["text"].strip()
        score = edits(text,tokens(detected))
        score["distance"] = pilot.reference_distance(signal,ref,feature)
        def reward(errors, total, distance):
            return 1-min(errors/total,1.5) + .10*(errors==0) - .22*min(distance,2)
        result = dict(uid=row["uid"], text=row["text"], voice=row["voice"], group=kind,
                      input=row["input"], transcripts=[old["transcript"],detected],
                      errors=[old["errors"],score["errors"]], words=score["words"],
                      reward=[reward(old["errors"], old["words"], old["reference_distance"]),
                              reward(score["errors"],score["words"],score["distance"])])
        with trace.open("a") as handler:
            handler.write(json.dumps(result)+"\n")
        done.add(row["uid"])
        if len(done)%8==0:
            print(len(done),"/",len(cases),"training utterance rewards",flush=True)


def evaluate(out):
    from .unified_say_diagnostic_asr import summarize

    train_rows = [json.loads(line) for line in (out/"rlvr-cases.jsonl").read_text().splitlines()]
    assert len(train_rows)==24
    with_context = []
    for row in train_rows:
        with np.load(row["input"]) as data:
            with_context.append(data["context"])
    kinds = Counter(row["group"] for row in train_rows)
    weights = np.array([.5/kinds[r["group"]] for r in train_rows])
    checkpoint = out/"rlvr-policy"
    checkpoint.mkdir(exist_ok=True)
    values = np.array([r["reward"] for r in train_rows])
    params = pilot.train(np.array(with_context),values,checkpoint,weights=weights,strategies=ACTIONS)
    heldout = pilot.load(out/"audio.json")
    cases = {r["uid"]:r for r in heldout}
    choices = {}
    for uid,row in cases.items():
        with np.load(row["input"]) as data:
            choices[uid] = ACTIONS[pilot.routing_scores(data["context"],params).argmax()]
    raw = pilot.load(out/"whisper-utterances.json")
    chosen = [dict(row,arm="whisper-trained-selector",action=row["arm"])
              for row in raw if choices[row["uid"]]==row["arm"]]
    scores = summarize({"all":chosen,"other-sentences":[r for r in chosen if r["text"]!=heldout[0]["text"]]})
    independent = pilot.load(out/"ctc-utterances.json")
    cross = [dict(row,arm="whisper-trained-selector",action=row["arm"])
             for row in independent if choices[row["uid"]]==row["arm"]]
    check = summarize({"all":cross})
    result = dict(train_cases=len(train_rows),train_mean_reward=dict(zip(ACTIONS,weights@values)),
                  choices=choices, whisper=scores, wav2vec2=check)
    pilot.save(out/"rlvr-summary.json",result)
    w=scores["all"]["whisper-trained-selector"]
    c=check["all"]["whisper-trained-selector"]
    print("Choices",dict(Counter(choices.values())),"Whisper",w["errors"],"/",w["words"],
          "Wav2vec2",c["errors"],"/",c["words"],flush=True)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("mode",choices=("grade","evaluate"))
    parser.add_argument("--device",choices=("cpu","mps"),default="mps")
    args=parser.parse_args()
    if args.mode=="grade":
        grade(args.out,args.device)
    else:
        evaluate(args.out)
