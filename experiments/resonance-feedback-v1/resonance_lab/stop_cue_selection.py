"""Compare a multifeature stop observer with timing-only selection on the same proposals."""
import argparse
from pathlib import Path

import numpy as np
from scipy.io.wavfile import read
from scipy.optimize import minimize
from scipy.signal import butter, sosfiltfilt
from scipy.special import expit

from media_library import unified_speech_word_repair as repair
from media_library.unified_speech_strategy import save

from .phone_contrast import synthesize
from .phone_text import PhoneText, ROOT
from .teacher_boundaries import prior_edges
from .vot_benchmark import fit_event_distribution, load_fixture, predict, waveform_features
from .vot_text import PAIRS, VOICES, added_burst, mix_voice
from .word_production import FRAMES, TIMES

RATE = repair.RATE
ARMS = ("base","short","long","short_shaped","long_shaped")


def cue_vector(signal, rate, events):
    release, voice = events
    intervals = (("closure",release-.020,release-.005),
                 ("burst",release-.001,release+.007),
                 ("aspiration",release+.007,max(release+.016,voice-.004)),
                 ("vowel",voice+.010,voice+.032))
    power = {}
    for low,high in ((160,750),(750,1900),(1900,3400),(3400,4800)):
        filtered = sosfiltfilt(butter(3,(low,high),btype="bandpass",fs=rate,output="sos"),signal)
        for event,first,last in intervals:
            a = max(0,round(first*rate))
            b = min(len(signal),round(last*rate))
            power.setdefault(event,[]).append(float(np.mean(filtered[a:b]**2)) if b>a else 0.)
    energy = {k:np.asarray(v) for k,v in power.items()}
    full = max(float(np.sum(energy["vowel"])),1e-9)
    features = [np.clip((voice-release)*1000,0,200)]
    for name in ("closure","burst","aspiration"):
        relative = 10*np.log10((energy[name]+full*1e-7)/full)
        features.extend(np.clip(relative,-50,25))
    return np.asarray(features)


def fit_label(matrix, labels):
    mean = matrix.mean(axis=0)
    scale = matrix.std(axis=0).clip(1e-6)
    design = np.column_stack((np.ones(len(matrix)),(matrix-mean)/scale))
    penalty = .10

    def loss(weights):
        signed = (design @ weights)*labels
        return (float(np.logaddexp(0,-signed).mean() + .5*penalty*np.sum(weights[1:]**2)),
                design.T @ (-labels*expit(-signed))/len(labels) + penalty*np.r_[0.,weights[1:]])

    solution = minimize(loss,np.zeros(design.shape[1]),jac=True,method="L-BFGS-B")
    if not solution.success:
        raise RuntimeError(solution.message)
    return mean,scale,solution.x


def score(features, model):
    center,scale,weights = model
    return float(np.r_[1.,(features-center)/scale] @ weights)


def observer_events(signal, rate, row, model):
    normalized = signal / max(float(np.sqrt(np.mean(signal**2))),1e-7)
    acoustics = waveform_features(row["times"],normalized,rate)
    return predict(dict(row,acoustic=np.column_stack((row["alignment"],acoustics))),"acoustic",model)


def neutral_clock(points,start):
    from_start = (points-start)*10
    from_prior = from_start-.75
    return np.column_stack((from_start,from_prior**2))


def without_phone_label(row):
    alignment = neutral_clock(row["times"],row["word_start"])
    return dict(row,alignment=alignment,
                acoustic=np.column_stack((alignment,row["acoustic"][:,4:])))


def calibration(fixtures):
    withheld = {word.upper() for pair in PAIRS for word in pair[:2]}
    training = [without_phone_label(r) for r in load_fixture(fixtures)
                if r["phase"]=="train" and r["word"] not in withheld]
    models = {speaker:fit_event_distribution([r for r in training if r["speaker"]!=speaker],"acoustic")
              for speaker in {r["speaker"] for r in training}}
    estimated, annotated = [], []
    labels = np.asarray([1 if r["phone"]=="P" else -1 for r in training])
    for row in training:
        kind = "voiceless" if row["phone"]=="P" else "voiced"
        rate,pcm = read(fixtures/"train"/kind/f"{row['uid']}.wav")
        signal = pcm.astype(np.float64)/32768
        locations = observer_events(signal,rate,row,models[row["speaker"]])
        estimated.append(cue_vector(signal,rate,locations))
        annotated.append(cue_vector(signal,rate,row["marks"]))
    matrix = np.vstack(estimated)
    gold = np.vstack(annotated)
    scorecards = {"timing":0,"multiple":0}
    for i,row in enumerate(training):
        mask = np.array([r["speaker"]!=row["speaker"] and r["word"]!=row["word"] for r in training])
        # Fit the classifier using timing annotations from the training speaker.
        # The observer that measured the held waveform also excludes its speaker.
        for name, n in (("timing",1),("multiple",matrix.shape[1])):
            trained = fit_label(gold[mask,:n],labels[mask])
            scorecards[name] += int(score(matrix[i,:n],trained)*labels[i]>0)
    targets = np.asarray([(r["marks"][1]-r["marks"][0])*1000 for r in training])
    durations = [float(np.median(targets[labels==k])) for k in (-1,1)]
    return (fit_event_distribution(training,"acoustic"),fit_label(gold[:,:1],labels),
            fit_label(gold,labels),durations,dict(cases=len(training),classification=scorecards))


def chosen(arm_data, sign, key):
    return max(ARMS,key=lambda arm:sign*arm_data[arm][key])


def run(fixtures,out):
    observer,timing,full,durations,calibration_report = calibration(fixtures)
    extras = {word:[phone,*tail] for p,b,tail,_ in PAIRS for word,phone in ((p,"p"),(b,"b")) if word!="pack"}
    engine = PhoneText(ROOT/"prospective-clock-1",extras)
    out.mkdir(parents=True,exist_ok=False)
    rows = []
    records = []
    for pair,(p,b,_,tail) in enumerate(PAIRS):
        for voice in VOICES:
            for word,alternative,phone in ((p,b,"p"),(b,p,"b")):
                sign = 1 if phone=="p" else -1
                uid = f"{pair}-{voice}-{phone}"
                spec = dict(text=f"We can say {word}.",voice_index=voice)
                ordinal = 100*pair+voice
                base,spans = engine.render(spec,ordinal,"phone-targeted")
                spec.update(intervals=spans,samples=len(base))
                low,high = engine.acoustic_tracks(repair.tokenise(spec["text"]),voice,"phone-targeted")
                start,end = spans[-1]
                duration = (end-start)*1000/RATE
                edges = prior_edges(engine.lexicon[word],engine.prior)
                limit = min(118.,duration*(.75*edges[2]+.25*edges[1])/FRAMES)
                release = min(24.,duration*.12)
                points = np.arange(max(0,start/RATE-.04),min((end-1)/RATE,start/RATE+.22),.001)
                clock = neutral_clock(points,start/RATE)
                coarse = dict(times=points,alignment=clock)
                release_sample = start+round(release*RATE/1000)
                voice_level = float(np.sqrt(np.mean(base[start:end]**2)))
                burst = added_burst(len(base),release_sample-2,release_sample+round(.001*RATE),voice_level,ordinal)
                waves = {"base":base}
                for i,name in enumerate(("short","long")):
                    onset = np.clip(release+durations[i],release+8,limit)
                    modified = low.copy()
                    modified[-1] = mix_voice(low[-1],onset,duration,limit,release)
                    waves[name] = synthesize(engine,spec,modified,high,ordinal) + burst
                    # A fixed closure attenuator and either a weak or a stronger release.
                    ms = TIMES*duration
                    before_release = np.clip((release+1-ms)/9,0,1)
                    modified[-1,:,-3] -= 2.0*before_release
                    waves[name+"_shaped"] = synthesize(engine,spec,modified,high,ordinal) + burst*(.5 if i==0 else 1.4)
                proposals = {}
                files = {}
                for arm,wave in waves.items():
                    events = observer_events(wave,RATE,coarse,observer)
                    cues = cue_vector(wave,RATE,events)
                    proposals[arm] = dict(timing=score(cues[:1],timing),multiple=score(cues,full),features=cues.tolist())
                    path = out/f"{uid}-{arm}.wav"
                    repair.emit(path,wave)
                    files[arm] = str(path)
                predicted = {key:chosen(proposals,sign,key) for key in ("timing","multiple")}
                records.append(dict(uid=uid,phone=phone,word=word,selections=predicted,candidates=proposals))
                prefix = [["w","iː","k","æ","n","s","eɪ"],["w","iː","k","ə","n","s","eɪ"]]
                rows.append(dict(uid=uid,pair_id=pair,voice_index=voice,word=word,alternate=alternative,
                                 expected=[phone,*tail],competitor=["b" if phone=="p" else "p",*tail],
                                 text=spec["text"],alternate_text=f"We can say {alternative}.",
                                 prefix_options=prefix,files=files))
    save(out/"audio.json",rows)
    save(out/"measurements.json",records)
    save(out/"protocol.json",dict(calibration=calibration_report,targets_short_long_ms=durations,
         generated_cases=len(rows),candidate_arms=ARMS,external_tts_calls=0,
         protocol="Compare two selectors over identical generated proposals. Native speech fits the observer "
                  "and classifier. The classifier measures predicted VOT plus closure, release and aspiration "
                  "band energies relative to a later vowel. Generated proposals never train the classifier."))
    print(calibration_report,len(rows),flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures",type=Path)
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    run(args.fixtures,args.out)
