"""Give a local model three audio repair turns, then use hand-selected phrase joins as fallback."""
import json
from pathlib import Path
from urllib.request import Request, urlopen

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import resample_poly

from . import unified_speech_connected_words as connected
from . import unified_speech_say_timing as timing
from . import unified_speech_seam_search as search
from . import unified_speech_seam_verifier as seam
from . import unified_speech_word_repair as repair
from .unified_speech_strategy import audio, capture_reference, load, log_mel, reference_distance, save

ROOT = Path("artifacts/unified-model/word-clarity-1")
BENCH = ROOT/"fresh-50"
OUT = BENCH/"listener-repair"
RATE = repair.RATE
MODEL = "mistral:instruct"
FEEDBACK = {
    "new-10": "Neither clip was clear. Pronounced artifacts on both. Could hear ‘Can he read the name … though they walk … the tree?’ The intended ending is a question.",
    "new-17": "Clearer and little artifacting. Heard ‘mat’ instead of ‘map’. It sounded like a question. Keep the declarative falling ending of the reference.",
}
PHRASES = {
    "new-10": (("Can he read the name near the farm though she will walk to the lake?",0,8),
               ("Can we see the farm though they walk from the tree?",5,11)),
    "new-17": (("We will stop near the map then walk to the tree.",0,6),
               ("They can stop near the gate.",3,6)),
}


def measures(row, candidate, ref, scales):
    spans = row["intervals"]
    joins = seam.features(seam.boundary_measurements(ref,candidate,spans))
    verdict = seam.verdict(joins,scales)
    end = spans[-1][1]
    first = max(spans[-1][0]-round(.09*RATE),end-round(.34*RATE))

    def endpoint(wave):
        times,pitch = seam.pitch_track(wave,timing.loudness(wave))
        use = np.flatnonzero((times>=first)&(times<end)&np.isfinite(pitch))
        if len(use)<6:
            return None
        count = max(3,len(use)//3)
        return float(np.median(pitch[use[-count:]])-np.median(pitch[use[:count]]))

    endings = [endpoint(wave) for wave in (ref,candidate)]
    target = [log_mel(ref,n) for n in (256,512)]
    mine = log_mel(candidate,256)
    change = abs(np.diff(mine,axis=1)-np.diff(target[0],axis=1)).mean(axis=0)
    midpoints = np.arange(len(change))*64+32
    interior = np.zeros(len(change),dtype=bool)
    edge=round(.018*RATE)
    for a,b in spans:
        interior |= (midpoints>=a+edge)&(midpoints<b-edge)
    return dict(join_score=verdict["score"],join_limit=verdict["limited_by"],
        terminal_change_st=endings[1],reference_terminal_change_st=endings[0],
        terminal_error_st=None if None in endings else abs(endings[0]-endings[1]),
        interior_spectral_flux=float(np.quantile(change[interior],.90)),
        reference_distance=reference_distance(candidate,ref,target))


def value(plan,key,default,low,high):
    number=float(plan.get(key,default))
    if not np.isfinite(number):
        raise ValueError(f"Nonfinite model parameter {key}")
    return float(np.clip(number,low,high))


def render_plan(row, plan, connected_bank, isolated_bank):
    ref = audio(row["reference"])
    words = repair.tokenise(row["text"])
    spans = row["intervals"]
    voice = row["voice_index"]
    substitute = set(plan.get("isolated_words",[])) & set(words)
    clips = [timing.trim_unit((isolated_bank if w in substitute else connected_bank)[voice,w]) for w in words]
    pitch = value(plan,"pitch",0,0,.9)
    ending = value(plan,"ending",.25,0,1)
    shifts = search.word_pitches(ref,spans,clips)
    shifts[-1] *= ending
    shifts[:-1] = [p*pitch for p in shifts[:-1]]
    clips = [search.shifted(clip,delta) for clip,delta in zip(clips,shifts)]
    signal = search.render(clips,spans,len(ref),value(plan,"fade_ms",5,3,16))
    level = uniform_filter1d(ref**2,round(.034*RATE),mode="constant")
    signal = search.guide_energy(signal,ref,value(plan,"energy",.4,0,.85),level)

    # Round off a disproportionately bright final voiced tail without moving any word.
    contour = value(plan,"tail",0,-.9,.9)
    if contour:
        a,b = spans[-1]
        section = signal[a:b]
        n = min(len(section)//2, round(.10*RATE))
        weights = np.linspace(0,1,n)
        signal[b-n:b] *= 10**(contour*4*weights/20)
    return repair.normalized(signal)


def ask(rows, baselines, history, step):
    prompt = {"turn":step,"maximum_turns":3,
        "instructions":"You control the speech renderer. Propose one fresh plan per sentence. "
           "Use previous scoring feedback to preserve the transcript, reduce audible artifacts, "
           "and match the intended sentence ending. The reference is normal macOS say. "
           "Use only these fields: fade_ms (3–16, larger can smear consonants), pitch (0–0.9, "
           "can distort vowels), ending (0–1, reference pitch adjustment for final word independently), "
           "energy (0–.85, reference amplitude guidance), tail (-.9–.9, attenuate or raise last 100 ms), "
           "isolated_words (list of zero to two exact words to replace by clearer recordings; can add a full-stop quality). "
           "Return an object with keys new-10 and new-17 and each value a parameter object. Output JSON only.",
        "cases":[dict(uid=r["uid"],text=r["text"],user_feedback=FEEDBACK[r["uid"]],
                      prior=baselines[r["uid"]]) for r in rows],
        "earlier_attempts":history}
    properties = {key:{"type":"number"} for key in ("fade_ms","pitch","ending","energy","tail")}
    properties["isolated_words"] = {"type":"array","items":{"type":"string"},"maxItems":2}
    schema = {"type":"object","properties":{key:{"type":"object","properties":properties,
              "required":list(properties),"additionalProperties":False} for key in FEEDBACK},
              "required":list(FEEDBACK),"additionalProperties":False}
    payload = dict(model=MODEL,prompt=json.dumps(prompt),format=schema,stream=False,
                   options={"temperature":0,"num_ctx":4096,"num_predict":320},keep_alive=0)
    request=Request("http://127.0.0.1:11439/api/generate",data=json.dumps(payload).encode(),
                    headers={"Content-Type":"application/json"})
    save(OUT/f"attempt-{step}-request.json",prompt)
    with urlopen(request,timeout=130) as stream:
        response=json.load(stream)
    save(OUT/f"attempt-{step}-response.json",response)
    plans=json.loads(response["response"])
    if not isinstance(plans,dict) or any(not isinstance(plans.get(key),dict) for key in FEEDBACK):
        raise ValueError(f"Model did not produce plans for both lines: {plans}")
    save(OUT/f"attempt-{step}-plans.json",plans)
    return plans


class Judge:
    def __init__(self):
        import torch,whisper

        torch.set_num_threads(3)
        self.model=whisper.load_model(str(Path.home()/".cache/whisper/small.pt"),device="cpu")
        self.device="mps" if torch.backends.mps.is_available() else "cpu"
        if self.device=="mps":
            self.model.alignment_heads=self.model.alignment_heads.to_dense()
            self.model.to(self.device)

    def grade(self, rows):
        import torch
        from .unified_say_diagnostic_asr import edits,recognize_ctc,tokens

        wav2vec={r["uid"]:r for r in recognize_ctc(rows)}
        result={}
        for row in rows:
            path=next(iter(row["files"].values()))
            signal=resample_poly(audio(path).astype(np.float32),640,441)
            with torch.inference_mode():
                text=self.model.transcribe(signal,language="en",fp16=False,temperature=0,
                         condition_on_previous_text=False,verbose=None)["text"].strip()
            result[row["uid"]] = dict(whisper_errors=edits(tokens(row["text"]),tokens(text))["errors"],
                    whisper=text,wav2vec2_errors=wav2vec[row["uid"]]["errors"],wav2vec2=wav2vec[row["uid"]]["transcript"])
        return result


def grade(judge, rows, files, scales, baselines):
    cases = [dict(uid=r["uid"],text=r["text"],voice=r["voice"],files={"candidate":str(files[r["uid"]])}) for r in rows]
    result = judge.grade(cases)
    for row in rows:
        uid=row["uid"]
        candidate=audio(files[uid])
        ref=audio(row["reference"])
        result[uid].update(measures(row,candidate,ref,scales))
        m=result[uid]
        m["passes"] = bool(m["join_score"]<=1 and m["whisper_errors"]==m["wav2vec2_errors"]==0 and
              m["terminal_error_st"] is not None and m["terminal_error_st"]<=2.5 and
              m["interior_spectral_flux"]<=baselines[uid]["interior_spectral_flux"])
        m["file"]=str(files[uid])
    return result


def manual(row, aligner):
    uid=row["uid"]
    full=audio(row["reference"])
    result=np.zeros_like(full)
    offset=0
    for i,(text,first,last) in enumerate(PHRASES[uid]):
        source=OUT/f"{uid}-manual-carrier-{i+1}.wav"
        if not source.exists():
            capture_reference(dict(text=text,voice=row["voice"]),source)
        raw=audio(source)
        words=repair.tokenise(text)
        spans=timing.timeline(raw,aligner.boundaries(source,words))
        expected=repair.tokenise(row["text"])[offset:offset+last-first]
        assert words[first:last]==expected,(words[first:last],expected)
        start,stop=row["intervals"][offset][0],row["intervals"][offset+last-first-1][1]
        unit=raw[spans[first][0]:spans[last-1][1]]
        rendered=repair.time_scale(unit,stop-start).copy()
        edge=round(.004*RATE)
        ramp=.5-.5*np.cos(np.linspace(0,np.pi,edge))
        rendered[:edge]*=ramp
        rendered[-edge:]*=ramp[::-1]
        result[start:stop]=rendered
        offset+=last-first
    assert offset==len(row["intervals"])
    out=OUT/f"{uid}-manual.wav"
    repair.emit(out,repair.normalized(result))
    return out


def run():
    OUT.mkdir(exist_ok=True)
    rows=[r for r in load(BENCH/"candidates.json") if r["uid"] in FEEDBACK]
    assert len(rows)==2
    rows.sort(key=lambda r:r["uid"])
    scales=load(BENCH/"protocol.json")["tolerance"]
    models=connected.samples(ROOT/"connected-word-bank")
    atoms=repair.units(ROOT)
    baselines={}
    for row in rows:
        uid=row["uid"]
        base=row["files"][row["plans"]["mild"]]
        baselines[uid]=measures(row,audio(base),audio(row["reference"]),scales)
    save(OUT/"protocol.json",dict(tries=3,planner=MODEL,cases=FEEDBACK,baseline=baselines,
        requirement="Exact on both speech recognizers, join severity <=1, terminal pitch motion <=2.5 semitones from reference, and interior flux no worse than the prior mild rendering."))
    judge=Judge()
    history=[]
    for step in range(1,4):
        log=OUT/f"attempt-{step}-result.json"
        if log.is_file():
            history.append(load(log))
            continue
        plans=ask(rows,baselines,history,step)
        files={}
        for row in rows:
            uid=row["uid"]
            files[uid]=OUT/f"{uid}-attempt-{step}.wav"
            signal=render_plan(row,plans[uid],models,atoms)
            assert len(signal)==len(audio(row["reference"]))
            repair.emit(files[uid],signal)
        result=grade(judge,rows,files,scales,baselines)
        update=dict(attempt=step,plans=plans,grades=result)
        save(log,update)
        history.append(update)
        print({uid:(r["whisper_errors"],r["wav2vec2_errors"],r["passes"]) for uid,r in result.items()},flush=True)
    unresolved=[r for r in rows if not any(h["grades"][r["uid"]]["passes"] for h in history)]
    fallback={}
    if unresolved:
        aligner=timing.Aligner()
        files={r["uid"]:manual(r,aligner) for r in unresolved}
        fallback=grade(judge,unresolved,files,scales,baselines)
    save(OUT/"summary.json",dict(attempts=history,manual=fallback))
    print("Manual fallback",fallback,flush=True)


def tune_question_opening():
    from scipy.signal import butter,sosfiltfilt

    row=next(r for r in load(BENCH/"candidates.json") if r["uid"]=="new-10")
    manual=OUT/"new-10-manual.wav"
    ref=audio(row["reference"])
    original=audio(manual)
    a,b=row["intervals"][0]
    c=row["intervals"][1][1]
    variants={"manual":manual,"native-reference":Path(row["reference"])}
    for boost in (1.,2.):
        wave=original.copy()
        attack = wave[a:b]
        accents = sosfiltfilt(butter(2,1550,fs=RATE,btype="highpass",output="sos"),attack)
        envelope=.5+.5*np.cos(np.linspace(0,np.pi,len(attack)))
        wave[a:b] += boost*envelope*accents
        target=OUT/f"new-10-opening-boost-{boost:g}.wav"
        repair.emit(target,np.clip(wave,-.99,.99))
        variants[f"opening-boost-{boost:g}"]=target
    carrier=OUT/"new-10-opening-carrier.wav"
    text="Can he see the green coat near the gate?"
    if not carrier.exists():
        capture_reference(dict(text=text,voice=row["voice"]),carrier)
    raw=audio(carrier)
    spans=timing.timeline(raw,timing.Aligner().boundaries(carrier,repair.tokenise(text)))
    start,stop=spans[0][0],spans[1][1]
    wave=original.copy()
    pad=min(round(.012*RATE),len(wave)-c)
    opening=repair.time_scale(raw[start:stop],c-a+pad).copy()
    if pad:
        fade=.5-.5*np.cos(np.linspace(0,np.pi,pad))
        opening[-pad:] = opening[-pad:]*(1-fade)+wave[c:c+pad]*fade
    wave[a:c+pad]=opening
    target=OUT/"new-10-opening-carrier-edited.wav"
    repair.emit(target,repair.normalized(wave))
    variants["opening-carrier"]=target
    judge=Judge()
    scales=load(BENCH/"protocol.json")["tolerance"]
    scores=judge.grade([dict(uid=name,text=row["text"],voice=row["voice"],files={"candidate":str(path)})
                        for name,path in variants.items()])
    for name,path in variants.items():
        trial=audio(path)
        assert len(trial)==len(ref)
        scores[name].update(measures(row,trial,ref,scales),file=str(path))
    allowed=[key for key in scores if key!="native-reference"]
    winner=min(allowed,key=lambda key:(scores[key]["whisper_errors"]+scores[key]["wav2vec2_errors"],
                                     scores[key]["join_score"],scores[key]["reference_distance"]))
    save(OUT/"manual-opening-audit.json",dict(selected=winner,scores=scores))
    print(winner,{k:(v["whisper_errors"],v["wav2vec2_errors"]) for k,v in scores.items()},flush=True)


if __name__=="__main__":
    import argparse

    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--tune-question-opening",action="store_true")
    flags=cli.parse_args()
    if flags.tune_question_opening:
        tune_question_opening()
    else:
        run()
