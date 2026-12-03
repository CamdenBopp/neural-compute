"""Localize target-word intelligibility with a matched carrier/target swap."""
import argparse
from pathlib import Path

import numpy as np

from media_library.unified_speech_strategy import audio, load, save
from media_library import unified_speech_word_repair as repair

RATE = repair.RATE
SPLICE_MS = 6
GAPS_MS = (0, 50)


def freeze_clock(bank, anchors, out):
    from .phone_text import PhoneText, ROOT
    from .vot_text import PAIRS

    extra = {word:[phone,*tail] for p,b,tail,_ in PAIRS
             for word,phone in ((p,"p"),(b,"b")) if word!="pack"}
    engine = PhoneText(ROOT/"prospective-clock-1",extra)
    identifiers = {row["uid"] for row in load(anchors/"audio.json")}
    rows = []
    for row in load(bank/"audio.json"):
        if row["uid"] not in identifiers:
            continue
        ordinal = 100*row["pair_id"]+row["voice_index"]
        wave,intervals = engine.render(row,ordinal,"phone-targeted")
        pcm = np.rint(np.clip(wave,-1,1)*32767)
        recorded = audio(row["files"]["base"])*32768
        if not np.array_equal(pcm,recorded):
            raise ValueError(f"The rebuilt clock does not reproduce {row['uid']}")
        rows.append(dict(uid=row["uid"],carrier_end=intervals[-2][1],target=intervals[-1],
                         source=row["files"]["base"],pcm_verified=True))
    out.mkdir(parents=True,exist_ok=False)
    save(out/"generated-boundaries.json",rows)


def leveled(signal):
    signal = signal.copy()
    level = np.sqrt(np.mean(signal**2))
    peak = np.max(abs(signal))
    signal *= min(.062/max(level,1e-8),.9/max(peak,1e-8))
    return signal


def join(carrier, target, gap_ms):
    front = leveled(carrier)
    back = leveled(target)
    n = min(round(SPLICE_MS*RATE/1000),len(front)//4,len(back)//4)
    ramp = .5-.5*np.cos(np.linspace(0,np.pi,n))
    front[-n:] *= ramp[::-1]
    back[:n] *= ramp
    return np.concatenate((front,np.zeros(round(RATE*gap_ms/1000)),back))


def swap(bank, anchors, clock, out):
    from media_library import unified_speech_say_timing as timing

    stock = {r["uid"]:r for r in load(anchors/"audio.json")}
    generated = {r["uid"]:r for r in load(clock/"generated-boundaries.json")}
    if set(stock)!=set(generated):
        raise ValueError("Stock and rebuilt clock ids differ")
    aligner = timing.Aligner()
    output, measurements = [], []
    out.mkdir(parents=True,exist_ok=False)
    for row in load(bank/"audio.json"):
        uid = row["uid"]
        if uid not in stock:
            continue
        native_file = stock[uid]["files"]["stock"]
        native = audio(native_file)
        generated_plan = generated[uid]
        synthetic = audio(generated_plan["source"])
        native_spans = timing.timeline(native,aligner.boundaries(native_file,repair.tokenise(row["text"])))
        native_carrier_start = native_spans[0][0]
        native_carrier_end = native_spans[-2][1]
        a,b = native_spans[-1]
        x,y = generated_plan["target"]
        carriers = {"stock":native[native_carrier_start:native_carrier_end],
                    "generated":synthetic[:generated_plan["carrier_end"]]}
        targets = {"stock":native[a:b],"generated":synthetic[x:y]}
        files = {}
        for first,carrier in carriers.items():
            for second,target in targets.items():
                for gap_ms in GAPS_MS:
                    key = f"{first}_{second}_{gap_ms}"
                    path = out/f"{uid}-{key}.wav"
                    repair.emit(path,join(carrier,target,gap_ms))
                    files[key] = str(path)
        output.append(dict(row,group="word-boundary-swap",voice=stock[uid]["voice"],files=files))
        measurements.append(dict(uid=uid,stock_intervals=native_spans,
             generated_target_samples=[x,y],generated_carrier_end=generated_plan["carrier_end"],
             carrier_samples={key:len(value) for key,value in carriers.items()},
             target_samples={key:len(value) for key,value in targets.items()}))
    save(out/"audio.json",output)
    save(out/"boundaries.json",measurements)
    save(out/"protocol.json",dict(cases=len(output),gaps_ms=list(GAPS_MS),splice_ms=SPLICE_MS,
        condition_order="Names list carrier first, target second, then the inserted gap in ms.",
        controls="Every splice source is frozen and undergoes the same edge fades and level matching. "
                 "The stock boundaries are forced aligned. Generated boundaries come from the reproduced clock. "
                 "This diagnostic uses stock recordings in hybrid arms only."))


def evaluate(out, bank_grades, stock_grades, contrast=None):
    from media_library.unified_say_diagnostic_asr import tokens

    audio_rows = {r["uid"]:r for r in load(out/"audio.json")}
    bank = [dict(r,arm="generated_original") for r in load(bank_grades) if r["arm"]=="base" and r["uid"] in audio_rows]
    anchors = [dict(r,arm="stock_original") for r in load(stock_grades) if r["arm"]=="stock" and r["uid"] in audio_rows]
    scores = []
    for grade in load(out/"whisper.json")+bank+anchors:
        row = audio_rows[grade["uid"]]
        last = tokens(grade["transcript"])[-1:]
        scores.append(dict(uid=grade["uid"], arm=grade["arm"], expected=row["word"], other=row["alternate"],
                           transcript=grade["transcript"],target_correct=last==[row["word"]],
                           target_other=last==[row["alternate"]],exact=grade["errors"]==0))
    summary = {}
    for arm in sorted({r["arm"] for r in scores}):
        subset = [r for r in scores if r["arm"]==arm]
        if len(subset)!=len(audio_rows):
            raise ValueError(f"Missing control receipts for {arm}")
        summary[arm] = dict(cases=len(subset),**{key:sum(r[key] for r in subset)
                    for key in ("target_correct","target_other","exact")})
    labels = {(r["uid"],r["arm"]):r["target_correct"] for r in scores}
    differences = {}
    for gap in GAPS_MS:
        for fixed in ("generated","stock"):
            contrasts = {
                f"carrier_with_{fixed}_target":(f"generated_{fixed}_{gap}",f"stock_{fixed}_{gap}"),
                f"target_with_{fixed}_carrier":(f"{fixed}_generated_{gap}",f"{fixed}_stock_{gap}"),
            }
            for name,(before,after) in contrasts.items():
                pairs = [(labels[uid,before],labels[uid,after]) for uid in audio_rows]
                differences[f"{gap}ms_{name}"] = dict(
                    rescued=sum(not a and b for a,b in pairs),regressed=sum(a and not b for a,b in pairs))
    forced = {}
    if contrast is not None:
        independent = load(contrast)
        for arm in sorted({r["arm"] for r in independent}):
            subset = [r["margin"] for r in independent if r["arm"]==arm]
            forced[arm] = dict(cases=len(subset),correct=sum(value>0 for value in subset),
                               median_margin=float(np.median(subset)))
    save(out/"scores.json",dict(cases=len(audio_rows),arms=summary,paired_stock_replacement=differences,
                               forced_grapheme_contrast=forced))
    save(out/"target-grades.json",scores)
    # Freeze the listening example by manifest order, independent of recognition.
    row = next(r for r in audio_rows.values() if r["voice_index"]==5)
    choices = ("stock_stock_50","stock_generated_50","generated_stock_50","generated_generated_50")
    silence = np.zeros(round(.35*RATE))
    wave = np.concatenate([part for arm in choices for part in (audio(row["files"][arm]),silence)])
    repair.emit(out/"listen-factorial.wav",wave)
    save(out/"listening.json",dict(uid=row["uid"],text=row["text"],order=list(choices)))
    print(summary,flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    stages = parser.add_subparsers(dest="stage",required=True)
    configs = {
        "freeze-clock":("bank","anchors","out"),
        "swap":("bank","anchors","clock","out"),
        "evaluate":("out","bank_grades","stock_grades"),
    }
    for name, fields in configs.items():
        stage = stages.add_parser(name)
        for field in fields:
            stage.add_argument(field,type=Path)
        if name=="evaluate":
            stage.add_argument("--contrast",type=Path)
    args = parser.parse_args()
    if args.stage=="freeze-clock":
        freeze_clock(args.bank,args.anchors,args.out)
    elif args.stage=="swap":
        swap(args.bank,args.anchors,args.clock,args.out)
    else:
        evaluate(args.out,args.bank_grades,args.stock_grades,args.contrast)
