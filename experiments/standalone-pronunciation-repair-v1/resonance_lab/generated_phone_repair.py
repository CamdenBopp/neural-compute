"""Transfer the frozen phone localizer to generated speech and test bounded repairs."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.io.wavfile import write

from media_library.unified_speech_strategy import load, save
from media_library.unified_speech_word_repair import RATE, emit, tokenise
from .final_stop_shape import pcm
from .phone_localization import Observer, readout, replace

ROOT = Path("artifacts/resonance")
PANEL = ROOT/"phone-contrast-1"
PLAN = ROOT/"phone-contrast-plan-1"
CALIBRATION = ROOT/"phone-localization-1"/"scores.json"


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def screen(out):
    out.mkdir(parents=True,exist_ok=True)
    observer = Observer()
    native = {r["uid"]:r["files"]["native"] for r in load(PLAN/"native-audio.json")}
    gate = load(CALIBRATION)["connected"]["threshold"]
    rows, records = [], []
    for i,row in enumerate(load(PANEL/"audio.json"),1):
        uid = row["uid"]
        files = {arm:row["files"][arm] for arm in ("intended","planted")}
        files["native"] = native[uid]
        edges = row["intervals"]
        for arm,path in files.items():
            wave = pcm(path)
            offset = edges[-1][0] if arm!="native" else 0
            result = readout(observer,observer.emissions(wave),row["expected"],row["competitor"],len(wave),
                             row["prefix_options"],offset)
            records.append(dict(uid=uid,arm=arm,**result,flag=result["edit_margin"]>gate,sha256=digest(path)))
        rows.append(dict(row,files=files,ordinal=i-1,group="generated-phonetic-transfer"))
        if i%16==0:
            print(i,"/",len(native),"generated cases screened",flush=True)
    save(out/"inputs.json",rows)
    save(out/"screen.json",records)
    save(out/"protocol.json",dict(calibration=str(CALIBRATION),threshold=gate,calibration_sha256=digest(CALIBRATION),
        assumptions="One phone edit after the known text carrier. Stock calibration threshold is used without retuning.",
        inference_recording_access=False))


def project_candidate(engine,row,low,high,donor_low,donor_high,slot,index,original):
    from .phone_contrast import synthesize
    from .phoneme_highband import interpolate
    from .teacher_boundaries import prior_edges

    edges = prior_edges(engine.lexicon[row["alternate"]],engine.prior)
    donor_edges = prior_edges(engine.lexicon[row["word"]],engine.prior)
    first,last = edges[slot:slot+2]
    a,b = donor_edges[slot:slot+2]
    controls = []
    for recipient,donor in ((low,donor_low),(high,donor_high)):
        result = recipient.copy()
        patch = interpolate(donor[-1,a:b],np.linspace(0,1,b-a),np.linspace(0,1,last-first))
        mix = np.ones(last-first)
        mix[[0,-1]] = .5
        result[-1,first:last] += mix[:,None]*(patch-result[-1,first:last])
        controls.append(result)
    spec = dict(row,text=row["alternate_text"],samples=row["intervals"][-1][-1])
    raw = synthesize(engine,spec,*controls,index)
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"candidate.wav"
        emit(path,raw)
        wave = pcm(path)
    if len(wave)!=len(original):
        raise ValueError(f"Rerender changed duration for {row['uid']}")
    start,end = row["intervals"][-1]
    offset = int(start+round(first*(end-start)/edges[-1]))
    stop = int(start+round(last*(end-start)/edges[-1]))
    patched = replace(original,offset,stop,wave[offset:stop])
    if not np.array_equal(patched[:offset],original[:offset]) or not np.array_equal(patched[stop:],original[stop:]):
        raise ValueError(f"Changed audio outside phone interval for {row['uid']}")
    return patched,(offset,stop)


def render(out):
    from .phone_contrast import synthesize
    from .phone_text import PhoneText

    engine = PhoneText(ROOT/"prospective-clock-1",load(PLAN/"extra-pronunciations.json"))
    predictions = {(r["uid"],r["arm"]):r for r in load(out/"screen.json")}
    cases, edits = [], []
    parity = Counter()
    for row in load(out/"inputs.json"):
        uid, voice = row["uid"],row["voice_index"]
        files = row["files"].copy()
        if any(digest(path)!=predictions[uid,arm]["sha256"] for arm,path in files.items()):
            raise ValueError(f"Saved input has changed for {uid}")
        original = pcm(files["planted"])
        index = row["ordinal"]
        low,high = engine.acoustic_tracks(tokenise(row["alternate_text"]),voice,"phone-targeted")
        donor_low,donor_high = engine.acoustic_tracks(tokenise(row["text"]),voice,"phone-targeted")

        # Confirm the actuator starts from the archived renderer before transferring controls.
        spec = dict(row,text=row["alternate_text"],samples=row["intervals"][-1][-1])
        with TemporaryDirectory() as tmp:
            replay = Path(tmp)/"planted.wav"
            emit(replay,synthesize(engine,spec,low,high,index))
            waveform = pcm(replay)
        if waveform.shape!=original.shape or not np.array_equal(waveform,original):
            raise ValueError(f"Planted replay differed for {uid}")
        parity["exact"] += 1

        result = predictions[uid,"planted"]
        chosen = int(result["slot"])
        slots = {"oracle":row["changed_phone"],"ungated":chosen}
        cache = {}
        for label,slot in slots.items():
            if slot not in cache:
                wave,bounds = project_candidate(engine,row,low,high,donor_low,donor_high,slot,index,original)
                path = out/f"{uid}-slot-{slot}.wav"
                write(path,RATE,wave)
                cache[slot] = str(path),bounds
            path,bounds = cache[slot]
            files[label] = path
            edits.append(dict(uid=uid,arm=label,slot=slot,bounds=bounds,sha256=digest(path)))
        files["routed"] = files["ungated"] if result["flag"] else files["planted"]
        cases.append(dict(row,files=files,flag=result["flag"],selected_slot=chosen))
        if len(cases)%16==0:
            print(len(cases),"generated repairs",flush=True)
    save(out/"audio.json",cases)
    save(out/"edit-receipts.json",edits)
    save(out/"archive-parity.json",dict(exact=parity["exact"],total=len(cases)))


def grade(out,judge):
    from media_library.unified_say_diagnostic_asr import recognize_ctc
    from media_library.unified_speech_fresh_benchmark import whisper_grades

    rows = load(out/"audio.json")
    if judge=="whisper":
        path = out/"whisper.json"
        try:
            whisper_grades(rows,path,"base.en.pt","mps")
        except RuntimeError:
            whisper_grades(rows,path,"base.en.pt","cpu")
    else:
        records = recognize_ctc(rows,batch_exact_lengths=True)
        save(out/"grapheme.json",records)


def summarize(out):
    rows = load(out/"audio.json")
    screen = {(r["uid"],r["arm"]):r for r in load(out/"screen.json")}
    expected = {(r["uid"],a) for r in rows for a in r["files"]}
    judges = {}
    for judge in ("whisper","grapheme"):
        records = load(out/f"{judge}.json")
        scores = {(r["uid"],r["arm"]):r for r in records}
        if len(records)!=len(expected) or scores.keys()!=expected:
            raise ValueError(f"Incomplete independent {judge} scores")
        judges[judge] = scores

    def words(row,arm):
        return [tokenise(items[row["uid"],arm]["transcript"])[-1:] for items in judges.values()]

    def exact(row,arm,key="word"):
        return all(value==[row[key]] for value in words(row,arm))

    planted_alternates = [r for r in rows if exact(r,"planted","alternate")]
    original_preserved = [r for r in rows if exact(r,"planted")]
    results = {}
    for arm in rows[0]["files"]:
        flags = [[p==[r["word"]] for p in words(r,arm)] for r in rows]
        results[arm] = dict(whisper=sum(a for a,_ in flags),grapheme=sum(b for _,b in flags),
            joint=sum(a and b for a,b in flags),joint_alternate=sum(exact(r,arm,"alternate") for r in rows),
            full_sentence=sum(all(items[r["uid"],arm]["errors"]==0 for items in judges.values()) for r in rows),
            recovered_alternate=sum(exact(r,arm) for r in planted_alternates),
            lost_correct=sum(not exact(r,arm) for r in original_preserved),
            paired_gains=sum(exact(r,arm) and not exact(r,"planted") for r in rows))

    def localization(subset,arm):
        scores = [screen[r["uid"],arm] for r in subset]
        aligned = [(r,g) for r,g in zip(subset,scores,strict=True) if g["flag"] and g["slot"]==r["changed_phone"]]
        return dict(cases=len(subset),flags=sum(g["flag"] for g in scores),correct_slot=len(aligned),
            exact_edit=sum(g["proposed_phone"]==r["competitor"][g["slot"]] for r,g in aligned),
            paired_alternate=sum(g["paired_margin"]>0 for g in scores))

    localization_results = {arm:localization(rows,arm) for arm in ("native","intended","planted")}
    localization_results["independently_recognized_planted_alternate"] = localization(planted_alternates,"planted")
    phonetic = load(out/"phonetic"/"grades.json")
    margins = {(r["uid"],r["arm"]):r["margin"] for r in phonetic}
    if len(phonetic)!=len(expected) or margins.keys()!=expected:
        raise ValueError("Incomplete phonetic proxy scores")
    accepted = [r for r in rows if r["flag"] and margins[r["uid"],"routed"]>max(0,margins[r["uid"],"planted"])]
    kept = {r["uid"] for r in accepted}
    changed = [r for r in rows if r["flag"]]
    proxy = dict(accepted=len(accepted),routed_changes=len(changed),
                 routed_margin_improved=sum(margins[r["uid"],"routed"]>margins[r["uid"],"planted"] for r in changed),
                 paired_joint=sum(exact(r,"routed" if r["uid"] in kept else "planted") for r in rows),
                 recovered_alternate=sum(r["uid"] in kept and exact(r,"routed") for r in planted_alternates),
                 lost_correct=sum(r["uid"] in kept and not exact(r,"routed") for r in original_preserved))
    report = dict(cases=len(rows),planted_alternate_count=len(planted_alternates),
                  planted_intended_count=len(original_preserved),localization=localization_results,arms=results,
                  phonetic_proxy_gate=proxy)
    save(out/"scores.json",report)
    print(report,flush=True)
    gains = [r for r in planted_alternates if exact(r,"routed")]
    changing = [r for r in rows if r["flag"] and r["word"]=="map"]
    demo = (gains or changing or rows)[0]
    order = ("planted","routed","oracle","intended","native")
    pad = np.zeros(round(.5*RATE),dtype=np.int16)
    write(out/"listen-generated-repair.wav",RATE,np.concatenate([
        v for arm in order for v in (pcm(demo["files"][arm]),pad)
    ]))
    save(out/"listening.json",dict(uid=demo["uid"],text=demo["text"],order=order,selected_for_gain=bool(gains)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=("screen","render","whisper","grapheme","summarize"))
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    if args.stage=="screen":
        screen(args.out)
    elif args.stage=="render":
        render(args.out)
    elif args.stage=="summarize":
        summarize(args.out)
    else:
        grade(args.out,args.stage)
