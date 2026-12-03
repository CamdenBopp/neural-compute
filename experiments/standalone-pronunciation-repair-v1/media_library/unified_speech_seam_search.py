"""Search fixed-clock word rendering parameters using a deterministic acoustic verifier."""
import argparse
from itertools import product
from tempfile import TemporaryDirectory
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import resample
from scipy.io.wavfile import write

from . import unified_speech_connected_words as connected
from . import unified_speech_say_timing as timing
from . import unified_speech_seam_verifier as verifier
from . import unified_speech_word_repair as repair
from .unified_speech_strategy import audio, capture_reference, load, log_mel, reference_distance, save

RATE = repair.RATE
GRID = tuple(product((5, 10, 15), (0., .65, 1.), (0., .65)))
BASE = GRID[0]


def median_f0(signal, first=0, last=None):
    times, pitches = verifier.pitch_track(signal, timing.loudness(signal))
    stop = len(signal) if last is None else last
    return verifier.median_pitch(pitches[(times>=first)&(times<stop)])


def word_pitches(reference, intervals, source_clips):
    times, pitches = verifier.pitch_track(reference, timing.loudness(reference))
    shifts = []
    for (start, end), clip in zip(intervals,source_clips):
        margin = min(round(.022*RATE),(end-start)//5)
        goal = verifier.median_pitch(pitches[(times>=start+margin)&(times<end-margin)])
        present = median_f0(clip,round(.009*RATE),len(clip)-round(.009*RATE))
        shifts.append(0. if goal is None or present is None else float(np.clip(goal-present,-4.,4.)))
    return shifts


def shifted(clip, semitones):
    if abs(semitones)<.08:
        return clip
    length = max(32,round(len(clip)*2**(-semitones/12)))
    # The resample changes the pitch, then waveform time-scaling restores the word's slot.
    # Fade the extreme ends just enough to avoid treating the word as a periodic FFT cycle.
    faded = clip.copy()
    edge = min(round(.003*RATE),len(clip)//8)
    fade = np.linspace(0,1,edge)
    faded[:edge] *= fade
    faded[-edge:] *= fade[::-1]
    return resample(faded,length)


def render(clips, intervals, samples, fade_ms):
    half_fade = round(fade_ms*RATE/1000)
    widths = [min(half_fade,(a[1]-a[0])//6,(b[1]-b[0])//6) if a[1]==b[0] else 0
              for a,b in zip(intervals,intervals[1:])]
    signal = np.zeros(samples)
    for i,((start,stop),src) in enumerate(zip(intervals,clips)):
        left = widths[i-1] if i else 0
        right = widths[i] if i<len(widths) else 0
        begin,end = start-left,stop+right
        placed = repair.time_scale(src,end-begin).copy()
        for edge,leaving in ((2*left,False),(2*right,True)):
            edge = edge or min(round(.002*RATE),len(placed)//6)
            weights = .5-.5*np.cos(np.linspace(0,np.pi,edge))
            if leaving:
                placed[-edge:] *= weights[::-1]
            else:
                placed[:edge] *= weights
        signal[begin:end] += placed
    return repair.normalized(signal)


def guide_energy(wave, reference, strength, reference_energy):
    if not strength:
        return wave
    candidate = uniform_filter1d(wave**2, round(.034*RATE),mode="constant")
    # Level-match globally before transferring bounded changes to the local envelope.
    ref = reference_energy * np.mean(wave**2) / max(np.mean(reference**2),1e-12)
    floor = max(candidate.max(),ref.max())*.004
    log_ratio = .5*np.log((ref+floor)/(candidate+floor))
    limit = 6*np.log(10)/20
    log_ratio = uniform_filter1d(np.clip(log_ratio,-limit,limit),round(.022*RATE))
    return repair.normalized(wave*np.exp(strength*log_ratio))


def parameters(plan):
    return dict(half_crossfade_ms=plan[0],pitch_strength=plan[1],energy_strength=plan[2])


def plan_key(plan):
    return "/".join(str(x) for x in plan)


def quantized(signal):
    return (np.rint(np.clip(signal,-1,1)*32767)/32768).astype(np.float64)


def score(reference, wave, intervals, scales, mel, profile):
    values = verifier.features(verifier.boundary_measurements(reference,wave,intervals,reference_profile=profile))
    choice = verifier.verdict(values,scales)
    return dict(choice, distance=reference_distance(wave,reference,mel),features=values)


def render_options(row, bank, scales):
    ref = audio(row["files"]["say"])
    base = audio(row["files"]["connected-words"])
    spans = row["intervals"]
    voice = row["voice_index"]
    clips = [timing.trim_unit(bank[voice,word]) for word in repair.tokenise(row["text"])]
    shifts = word_pitches(ref,spans,clips)
    mel = [log_mel(ref,fft) for fft in (256,512)]
    goal_energy = uniform_filter1d(ref**2,round(.034*RATE),mode="constant")
    variants = {amount:[shifted(clip,amount*offset) for clip,offset in zip(clips,shifts)] for amount in (0.,.65,1.)}
    results, waves = {}, {}
    profile = verifier.acoustic_profile(ref)
    base_score = score(ref,base,spans,scales,mel,profile)
    for fade,pitch,gain in GRID:
        plan = (fade,pitch,gain)
        wave = base if plan==BASE else quantized(guide_energy(
            render(variants[pitch],spans,len(ref),fade),ref,gain,goal_energy))
        report = base_score.copy() if plan==BASE else score(ref,wave,spans,scales,mel,profile)
        # Keep the connected baseline admissible and bound the distortion of any replacement.
        feasible = report["distance"]<=base_score["distance"]+.020
        report.update(settings=parameters(plan), feasible=feasible,
                      rank=report["score"] + 5*report["distance"] + (4 if not feasible else 0))
        results[plan_key(plan)] = report
        waves[plan_key(plan)] = wave
    return results,waves,shifts


def run(archive):
    out = archive/"seam-search"
    out.mkdir(exist_ok=True)
    rows = load(archive/"connected-word-test"/"audio.json")
    verifier_data = load(archive/"seam-verifier.json")
    calibration = {r["uid"] for r in verifier_data["clips"] if r["split"]=="calibration"}
    scales = verifier_data["scales"]
    bank = connected.samples(archive/"connected-word-bank")
    result, grades = {}, []
    for row in rows:
        t = perf_counter()
        trials,waves,shifts = render_options(row,bank,scales)
        pick = min((k for k,v in trials.items() if v["feasible"]),key=lambda k:trials[k]["rank"])
        uid = row["uid"]
        save(out/f"{uid}-attempts.json",dict(uid=uid,split="calibration" if uid in calibration else "heldout",
            selected=pick, word_pitch_correction_st=shifts,candidates=trials,
            search_seconds=perf_counter()-t))
        grades.append(dict(uid=uid, selected=pick, candidates=trials))
        result[uid] = (row, waves)
        print(uid,pick,round(trials[plan_key(BASE)]["score"],2),round(trials[pick]["score"],2),flush=True)
    scores = {k:float(np.mean([r["candidates"][k]["rank"] for r in grades if r["uid"] in calibration])) for k in grades[0]["candidates"]}
    fixed = min(scores,key=scores.get)
    summaries = []
    for grade in grades:
        uid = grade["uid"]
        row,waves = result[uid]
        if uid in calibration:
            continue
        for mode,chosen in (("self-tuned",grade["selected"]),("calibrated-fixed",fixed)):
            file = out/f"{uid}-{mode}.wav"
            # Waves are scored at PCM amplitude already.
            write(file,RATE,np.rint(waves[chosen]*32768).astype("<i2"))
            row["files"][mode] = str(file)
        summaries.append(row)
    save(out/"audio.json",summaries)
    results = {}
    for arm, plan in (("connected-words",plan_key(BASE)),("calibrated-fixed",fixed),("self-tuned",None)):
        trial = [r["candidates"][plan if plan is not None else r["selected"]]
                 for r in grades if r["uid"] not in calibration]
        results[arm] = dict(cases=len(trial),passes=sum(r["passes"] for r in trial),
                            median_seam_score=float(np.median([r["score"] for r in trial])),
                            mean_reference_distance=float(np.mean([r["distance"] for r in trial])))
    save(out/"summary.json",dict(fixed=fixed, grid=[parameters(x) for x in GRID], heldout=results))
    print(results,flush=True)


def refine_row(row, bank, scales, root):
    uid = row["uid"]
    previous = load(root/f"{uid}-attempts.json")
    chosen = previous["candidates"][previous["selected"]]
    maximum_distance = previous["candidates"][plan_key(BASE)]["distance"]+.020
    current = audio(row["files"]["self-tuned"])
    if chosen["passes"]:
        return current,chosen,[]
    ref = audio(row["files"]["say"])
    intervals = row["intervals"]
    voice = row["voice_index"]
    clips = [timing.trim_unit(bank[voice,w]) for w in repair.tokenise(row["text"])]
    mel = [log_mel(ref,fft) for fft in (256,512)]
    energy = uniform_filter1d(ref**2,round(.034*RATE),mode="constant")
    settings = chosen["settings"]
    offsets = np.asarray(previous["word_pitch_correction_st"])*settings["pitch_strength"]
    trace = []
    profile = verifier.acoustic_profile(ref)

    def rank(trial):
        return (not trial["passes"],trial["score"]+5*trial["distance"])

    for _ in range(2):
        key = chosen["limited_by"]
        joins = verifier.boundary_measurements(ref,current,intervals,reference_profile=profile)
        joins = sorted((j for j in joins if j[key] is not None),key=lambda j:j[key],reverse=True)
        if not joins:
            break
        boundary = joins[0]["after_word"]
        candidates = []
        for index in (boundary-1,boundary):
            for shift in (-1.5,-.75,.75,1.5):
                adjusted = offsets.copy()
                adjusted[index] = np.clip(adjusted[index]+shift,-5,5)
                spoken = [shifted(clip,value) for clip,value in zip(clips,adjusted)]
                signal = render(spoken,intervals,len(ref),settings["half_crossfade_ms"])
                signal = quantized(guide_energy(signal,ref,settings["energy_strength"],energy))
                trial = score(ref,signal,intervals,scales,mel,profile)
                trace.append(dict(word=index+1,delta_st=shift,**trial))
                if trial["distance"]<=maximum_distance and rank(trial)<rank(chosen):
                    candidates.append((trial,signal,adjusted))
        if not candidates:
            break
        chosen,current,offsets = min(candidates,key=lambda item:rank(item[0]))
        if chosen["passes"]:
            break
    return current,chosen,trace


def refine(archive):
    root = archive/"seam-search"
    destination = root/"local"
    destination.mkdir(exist_ok=True)
    rows = load(root/"audio.json")
    bank = connected.samples(archive/"connected-word-bank")
    scales = load(archive/"seam-verifier.json")["scales"]
    result = []
    for row in rows:
        wav,selected,attempted = refine_row(row,bank,scales,root)
        uid = row["uid"]
        fname = destination/f"{uid}-local-tuned.wav"
        write(fname,RATE,np.rint(wav*32768).astype("<i2"))
        row["files"] = {"say":row["files"]["say"],"local-tuned":str(fname)}
        result.append(dict(uid=uid,selected=selected,attempted=attempted))
        print(uid,len(attempted),round(selected["score"],3),flush=True)
    save(destination/"audio.json",rows)
    save(destination/"search.json",dict(cases=len(rows),passed=sum(r["selected"]["passes"] for r in result),
        median_score=float(np.median([r["selected"]["score"] for r in result])),results=result))


def safe_settings(archive):
    root = archive/"seam-search"
    out = root/"conservative"
    out.mkdir(exist_ok=True)
    bank = connected.samples(archive/"connected-word-bank")
    rows = load(root/"audio.json")
    trials = []
    options = [plan_key(plan) for plan in GRID if plan[0]<=10 and plan[1]==0.]
    for row in rows:
        uid = row["uid"]
        choices = load(root/f"{uid}-attempts.json")["candidates"]
        best = min((key for key in options if choices[key]["feasible"]),key=lambda key:choices[key]["rank"])
        choice = choices[best]
        ref = audio(row["files"]["say"])
        if best == plan_key(BASE):
            waveform = audio(row["files"]["connected-words"])
        else:
            clips = [timing.trim_unit(bank[row["voice_index"],w]) for w in repair.tokenise(row["text"])]
            signal = render(clips,row["intervals"],len(ref),choice["settings"]["half_crossfade_ms"])
            wave_energy = uniform_filter1d(ref**2,round(.034*RATE),mode="constant")
            waveform = quantized(guide_energy(signal,ref,choice["settings"]["energy_strength"],wave_energy))
        fname = out/f"{uid}-conservative.wav"
        write(fname,RATE,np.rint(waveform*32768).astype("<i2"))
        row["files"] = {"say":row["files"]["say"],"conservative":str(fname)}
        trials.append(dict(uid=uid,plan=best,**choice))
    save(out/"audio.json",rows)
    save(out/"search.json",dict(clips=len(rows),passed=sum(r["passes"] for r in trials),
                               median_score=float(np.median([r["score"] for r in trials])),results=trials))


def verify_transcript_options(text, waves, alternatives, scores, scratch):
    import torch
    import whisper
    from scipy.signal import resample_poly
    from .unified_say_diagnostic_asr import edits,recognize_ctc,tokens

    torch.set_num_threads(3)
    asr = whisper.load_model(str(Path.home()/".cache/whisper/base.en.pt"),device="cpu")
    original = plan_key(BASE)
    if original not in alternatives:
        raise ValueError("The original renderer must be available to the word check")
    errors,transcripts = {},{}
    for plan in dict.fromkeys(alternatives):
        signal = resample_poly(waves[plan].astype(np.float32),640,441)
        with torch.inference_mode():
            transcript = asr.transcribe(signal,language="en",fp16=False,temperature=0,
                          condition_on_previous_text=False,verbose=None)["text"].strip()
        errors[plan] = edits(tokens(text),tokens(transcript))["errors"]
        transcripts[plan] = transcript
    files = {}
    for i,plan in enumerate(errors):
        path = Path(scratch)/f"guard-{i}.wav"
        write(path,RATE,np.rint(waves[plan]*32768).astype("<i2"))
        files[plan] = str(path)
    second = {r["arm"]:r["errors"] for r in recognize_ctc([
        dict(uid="live",voice="live",text=text,files=files)])}
    safe = [plan for plan in errors if scores[plan]["feasible"] and
            errors[plan]<=errors[original] and second[plan]<=second[original]]
    selected = min(safe,key=lambda key:(not scores[key]["passes"],scores[key]["rank"]))
    return selected,dict(whisper_errors=errors,wav2vec2_errors=second,transcripts=transcripts)


def generate(archive,text,voice,destination,guard_words=True):
    _, voices = repair.inventory()
    index = next((i for i,row in enumerate(voices) if row["name"]==voice),None)
    if index not in load(archive/"voices.json"):
        raise ValueError("Choose a voice from the connected word bank")
    bank = connected.samples(archive/"connected-word-bank")
    if missing := sorted({w for w in repair.tokenise(text) if (index,w) not in bank}):
        raise ValueError(f"Unknown words {missing}")
    with TemporaryDirectory(dir=destination.parent) as scratch:
        teacher,base = (Path(scratch)/name for name in ("reference.wav","connected.wav"))
        capture_reference(dict(text=text,voice=voice),teacher)
        waveform,spans = timing.timing(text,index,bank,teacher,timing.Aligner())
        repair.emit(base,waveform)
        row = dict(text=text,voice_index=index,intervals=spans,
                   files={"say":str(teacher),"connected-words":str(base)})
        scales = load(archive/"seam-verifier.json")["scales"]
        scores,waves,_ = render_options(row,bank,scales)
        best = min((k for k,v in scores.items() if v["feasible"]),key=lambda k:scores[k]["rank"])
        details = {}
        if guard_words:
            fixed = load(archive/"seam-search"/"summary.json")["fixed"]
            safe_options = [plan_key(plan) for plan in GRID if plan[0]<=10 and plan[1]==0.]
            safe = min((key for key in safe_options if scores[key]["feasible"]),key=lambda key:scores[key]["rank"])
            best,details = verify_transcript_options(text,waves,(plan_key(BASE),fixed,best,safe),scores,scratch)
        write(destination,RATE,np.rint(waves[best]*32768).astype("<i2"))
        print(dict(selected=best,**scores[best],**details),flush=True)


def transcript_guard(archive):
    out = archive/"seam-search"
    rows = load(out/"audio.json")
    controls = ("connected-words", "calibrated-fixed", "self-tuned")
    paired = {judge:{(r["uid"],r["arm"]):r for r in load(out/f"{judge}-utterances.json")}
              for judge in ("whisper","ctc")}
    ranks = load(out/"summary.json")
    fixed = ranks["fixed"]
    selections = []
    for case in rows:
        uid = case["uid"]
        information = load(out/f"{uid}-attempts.json")
        records = {arm:information["candidates"][key] for arm,key in
                   zip(controls,(plan_key(BASE),fixed,information["selected"]))}
        baseline = paired["whisper"][uid,"connected-words"]["errors"]
        eligible = [arm for arm in controls if records[arm]["feasible"] and
                    paired["whisper"][uid,arm]["errors"]<=baseline]
        arm = min(eligible,key=lambda name:records[name]["rank"])
        chosen = records[arm]
        selections.append(dict(uid=uid,text=case["text"],arm=arm,file=case["files"][arm],
                      score=chosen["score"],passes=chosen["passes"],reference_distance=chosen["distance"],
                      **{judge+"_errors":table[uid,arm]["errors"] for judge,table in paired.items()},
                      words=paired["whisper"][uid,arm]["words"]))
    summary = dict(choices=selections,clips=len(selections),passed=sum(r["passes"] for r in selections),
        median_seam_score=float(np.median([r["score"] for r in selections])),
        whisper_errors=sum(r["whisper_errors"] for r in selections),
        wav2vec2_errors=sum(r["ctc_errors"] for r in selections),words=sum(r["words"] for r in selections))
    save(out/"transcript-guard.json",summary)
    print({k:v for k,v in summary.items() if k!="choices"},flush=True)


def dual_guard(archive):
    root = archive/"seam-search"
    grades = {}
    for folder in (root,root/"local",root/"conservative"):
        for judge in ("whisper","ctc"):
            grades.update({(judge,r["uid"],r["arm"]):r for r in load(folder/f"{judge}-utterances.json")})
    tables = {name:{r["uid"]:r for r in load(root/name/"search.json")["results"]}
              for name in ("local","conservative")}
    fixed = load(root/"summary.json")["fixed"]
    records = []
    for row in load(root/"audio.json"):
        uid = row["uid"]
        meta = load(root/f"{uid}-attempts.json")
        alternatives = dict(
            zip(("connected-words","calibrated-fixed","self-tuned"),
                (meta["candidates"][key] for key in (plan_key(BASE),fixed,meta["selected"]))))
        alternatives["conservative"] = tables["conservative"][uid]
        alternatives["local-tuned"] = tables["local"][uid]["selected"]
        choices = {}
        for arm,plan in alternatives.items():
            errors = {name:grades[name,uid,arm]["errors"] for name in ("whisper","ctc")}
            allowed = all(count<=grades[judge,uid,"connected-words"]["errors"] for judge,count in errors.items())
            if plan.get("feasible",True) and allowed:
                choices[arm] = dict(plan,**errors)
        arm = min(choices,key=lambda name:(not choices[name]["passes"],
                         choices[name]["score"]+5*choices[name]["distance"]))
        chosen = choices[arm]
        file = row["files"].get(arm)
        if file is None:
            extra = "local" if arm=="local-tuned" else "conservative"
            match = next(entry for entry in load(root/extra/"audio.json") if entry["uid"]==uid)
            file = match["files"][arm]
        records.append(dict(uid=uid,arm=arm,file=file,score=chosen["score"],passed=chosen["passes"],
                            whisper=chosen["whisper"],ctc=chosen["ctc"],
                            words=grades["whisper",uid,arm]["words"]))
    summary = dict(passed=sum(r["passed"] for r in records),clips=len(records),
        median_seam_score=float(np.median([r["score"] for r in records])),
        whisper_errors=sum(r["whisper"] for r in records),wav2vec2_errors=sum(r["ctc"] for r in records),
        words=sum(r["words"] for r in records),selections=records)
    save(root/"dual-guard.json",summary)
    print({k:v for k,v in summary.items() if k!="selections"},flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--text")
    cli.add_argument("--voice")
    cli.add_argument("--wav",type=Path)
    modes=cli.add_mutually_exclusive_group()
    modes.add_argument("--transcript-guard",action="store_true")
    modes.add_argument("--refine-heldout",action="store_true")
    modes.add_argument("--conservative-heldout",action="store_true")
    modes.add_argument("--dual-guard",action="store_true")
    cli.add_argument("--acoustics-only",action="store_true")
    args=cli.parse_args()
    if args.dual_guard:
        dual_guard(args.archive)
    elif args.conservative_heldout:
        safe_settings(args.archive)
    elif args.refine_heldout:
        refine(args.archive)
    elif args.transcript_guard:
        transcript_guard(args.archive)
    elif any(x is not None for x in (args.text,args.voice,args.wav)):
        if any(x is None for x in (args.text,args.voice,args.wav)):
            cli.error("A new sentence requires --text, --voice and --wav")
        generate(args.archive,args.text,args.voice,args.wav,not args.acoustics_only)
    else:
        run(args.archive)
