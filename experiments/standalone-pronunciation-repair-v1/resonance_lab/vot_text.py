"""Test a positive-VOT feedback actuator on text-only synthesized stops."""
import argparse
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfiltfilt

from media_library import unified_speech_word_repair as repair
from media_library.unified_speech_strategy import load, save

from .phone_contrast import synthesize
from .phone_text import PhoneText, ROOT
from .teacher_boundaries import prior_edges
from .vot_benchmark import fit_event_distribution, load_fixture, predict, waveform_features
from .word_production import FRAMES, TIMES

PAIRS = (
    ("pack","back",("'a","k"),("æ","k")),
    ("pat","bat",("'a","t"),("æ","t")),
    ("pit","bit",("'I","t"),("ɪ","t")),
    ("peck","beck",("'E","k"),("ɛ","k")),
    ("pill","bill",("'I","l"),("ɪ","l")),
    ("puck","buck",("'V","k"),("ʌ","k")),
)
VOICES = (2, 5, 38, 48)
RATE = repair.RATE
FILTER = butter(4,(1050,4650),btype="bandpass",fs=RATE,output="sos")


def baseline_model(fixtures):
    words = {word.upper() for pair in PAIRS for word in pair[:2]}
    training = [row for row in load_fixture(fixtures) if row["phase"]=="train" and row["word"] not in words]
    target = float(np.median([(row["marks"][1]-row["marks"][0])*1000 for row in training if row["phone"]=="P"]))
    return fit_event_distribution(training,"acoustic"),target,len(training)


def added_burst(size, release_sample, point, voice_scale, ordinal):
    time = (np.arange(size) - point) / RATE
    rng = np.random.default_rng(713 + ordinal)
    noise = sosfiltfilt(FILTER,rng.normal(size=size))
    width = (np.arange(size) >= release_sample)
    envelope = np.exp(-.5*(time/.003)**2)*width
    return .9*voice_scale*envelope*noise/max(np.sqrt(np.mean(noise**2)),1e-6)


def mix_voice(low, onset_ms, duration_ms, limit_ms, voiced_start_ms):
    correction = low.copy()
    center = min(onset_ms,limit_ms)
    ms = TIMES * duration_ms
    original = low[:,-1].clip(0,1)
    gate = np.clip((ms-center+2)/7,0,1)
    # Preserve the existing trajectory after the early vowel region.
    blend = np.clip((limit_ms + 17-ms)/17,0,1)
    held_level = np.maximum(original,.76*np.clip((limit_ms-ms)/12,0,1))
    support = gate * held_level
    # Keep vocoder state intact outside the target word.
    correction[:,-1] = (1-blend)*original + blend*support
    correction[:, -3] += np.clip((center-ms)/6,0,1)*np.clip((ms-voiced_start_ms)/10,0,1)*.33*blend
    return correction


def acoustic_measure(wave, coarse, fit):
    standardized = wave / max(np.sqrt(np.mean(wave**2)),1e-7)
    row = dict(coarse, acoustic=np.column_stack((coarse["alignment"],
                              waveform_features(coarse["times"],standardized,RATE))))
    release,voice = predict(row,"acoustic",fit)
    return [float(release),float(voice)]


def run(fixtures,out):
    fit,target_ms,speech_training_rows = baseline_model(fixtures)
    extra = {word: [phone,*tail] for p,b,tail,_ in PAIRS for word,phone in ((p,"p"),(b,"b")) if word!="pack"}
    engine = PhoneText(ROOT/"prospective-clock-1",extra)
    out.mkdir(parents=True,exist_ok=False)
    audio = []
    receipts = []
    for pair_id,(p,b,_,pronunciation) in enumerate(PAIRS):
        for voice in VOICES:
            ordinal = pair_id*100+voice
            case = dict(text=f"We can say {p}.",voice_index=voice)
            word_index = 3
            base,spans = engine.render(case,ordinal,"phone-targeted")
            low,high = engine.acoustic_tracks(repair.tokenise(case["text"]),voice,"phone-targeted")
            start,end = spans[word_index]
            length_ms = (end-start)*1000/RATE
            edges = prior_edges(engine.lexicon[p],engine.prior)
            phone_end = start / RATE + length_ms * edges[1]/FRAMES/1000
            limit = min(118.,length_ms*(.75*edges[2]+.25*edges[1])/FRAMES)
            release = min(24.,length_ms*.12)
            target = min(target_ms,limit-release)
            points = np.arange(max(0,start/RATE-.040),min((end-1)/RATE,start/RATE+.22),.001)
            clock = np.column_stack(((points-start/RATE)*10,(points-phone_end)*10,
                                    ((points-phone_end)*10)**2,np.ones(len(points))))
            coarse = dict(times=points,alignment=clock)
            spec = dict(case,intervals=spans,samples=len(base))
            voice_scale = float(np.sqrt(np.mean(base[start:end]**2)))
            burst_start = start + round(release*RATE/1000)
            burst = added_burst(len(base),burst_start-2,burst_start+round(.001*RATE),voice_scale,ordinal)
            def measure(wave):
                locations = acoustic_measure(wave,coarse,fit)
                return dict(release_ms=(locations[0]-start/RATE)*1000,
                            voicing_ms=(locations[1]-start/RATE)*1000,
                            vot_ms=(locations[1]-locations[0])*1000)
            def render(asked):
                onset = float(np.clip(asked,release+8,limit))
                updated = low.copy()
                updated[word_index] = mix_voice(low[word_index],onset,length_ms,limit,release)
                wave = synthesize(engine,spec,updated,high,ordinal)+burst
                return wave, dict(commanded_onset_ms=onset,**measure(wave))
            requested = release+target
            first, initial = render(requested)
            best_wave,best_stats = first,initial
            trials = [initial]
            for _ in range(3):
                error = target-best_stats["vot_ms"]
                if abs(error)<=8:
                    break
                change = np.clip(best_stats["commanded_onset_ms"]+error,release+8,limit)
                if any(abs(t["commanded_onset_ms"]-change)<.75 for t in trials):
                    # Try the opposite direction once if the requested correction is already at a bound.
                    change = (release+8+limit)/2
                if any(abs(t["commanded_onset_ms"]-change)<.75 for t in trials):
                    break
                proposal,candidate = render(change)
                trials.append(candidate)
                if abs(candidate["vot_ms"]-target)<abs(best_stats["vot_ms"]-target):
                    best_wave,best_stats = proposal,candidate

            control = dict(text=f"We can say {b}.",voice_index=voice)
            b_pcm,_ = engine.render(control,ordinal,"phone-targeted")
            files = {}
            for arm,wave in dict(base=base,burst_only=base+burst,open_vot=first,feedback_vot=best_wave,b_target=b_pcm).items():
                path = out/f"{pair_id}-{voice}-{arm}.wav"
                repair.emit(path,wave)
                files[arm] = str(path)
            prefix = [["w","iː","k","æ","n","s","eɪ"],["w","iː","k","ə","n","s","eɪ"]]
            audio.append(dict(uid=f"{pair_id}-{voice}",pair_id=pair_id,voice_index=voice,word=p,alternate=b,
                text=case["text"],expected=["p",*pronunciation],competitor=["b",*pronunciation],
                prefix_options=prefix,files=files))
            receipts.append(dict(uid=f"{pair_id}-{voice}",target_ms=target, onset_ceiling_ms=limit,
                voice=voice,word=p,base=measure(base),burst_only=measure(base+burst),
                open_vot=initial,feedback_vot=best_stats,trials=trials))
            if pair_id==0 and voice==5:
                space = np.zeros(round(.35*RATE))
                repair.emit(out/"listen-base-open-feedback.wav",np.concatenate((base,space,first,space,best_wave)))
    summary = {arm:dict(mean_target_error_ms=float(np.mean([abs(r[arm]["vot_ms"]-r["target_ms"]) for r in receipts])),
                        within_10_ms=sum(abs(r[arm]["vot_ms"]-r["target_ms"])<=10 for r in receipts))
               for arm in ("base","burst_only","open_vot","feedback_vot")}
    save(out/"audio.json",audio)
    save(out/"measurements.json",receipts)
    save(out/"scores.json",dict(cases=len(receipts),human_training_rows=speech_training_rows,
        native_p_median_ms=target_ms,limited_target_cases=sum(r["target_ms"]<target_ms-1e-6 for r in receipts),
        verifier_scores=summary,tts_inference_calls=0,speech_recordings_read_by_renderer=0,
        protocol="Generated controls supply timing and all waveforms. Native waveform examples train the observer "
                 "and provide a common /p/ scalar prior. Feedback chooses a local voicing control with the same "
                 "explicit seeded release unchanged. Measured error comes from the controller's own observer. "
                 "Independent phonetic scores test whether changes transfer to intended sound identity."))
    print(summary,flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures",type=Path)
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    run(args.fixtures,args.out)
