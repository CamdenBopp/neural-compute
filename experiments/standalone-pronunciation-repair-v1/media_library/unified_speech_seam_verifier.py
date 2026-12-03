"""Score joins against a timed speech reference with deterministic signal measurements."""
import argparse
from pathlib import Path

import numpy as np
from scipy.signal import butter, correlate, sosfiltfilt

from .unified_speech_say_timing import RATE, loudness
from .unified_speech_strategy import audio, load, save

HOP = round(.005 * RATE)
FLOORS = dict(quiet=.10, energy_reset_db=3.5, pitch_reset_st=2.0, voiced_break=.20)


def pitch_track(signal, energy):
    """Find stable periodicity by normalized autocorrelation on short windows."""
    half = round(.021 * RATE)
    least, most = round(RATE/420), round(RATE/78)
    times = np.arange(0, len(signal), HOP)
    padded = np.pad(signal, (half, half))
    selected = np.flatnonzero(energy[times] >= energy.max() * .0012)
    frames = np.lib.stride_tricks.sliding_window_view(padded, 2*half)[times[selected]]
    frames -= frames.mean(axis=1, keepdims=True)
    n_fft = 1 << (2*frames.shape[1]-1).bit_length()
    spectrum = np.fft.rfft(frames, n=n_fft, axis=1)
    lag = np.arange(least, most+1)
    correlation = np.fft.irfft(spectrum.real**2+spectrum.imag**2, n=n_fft, axis=1)[:,lag]
    power = np.pad(np.cumsum(frames**2,axis=1), ((0,0),(1,0)))
    norm = np.sqrt(power[:,frames.shape[1]-lag]*(power[:,-1,None]-power[:,lag]))
    score = correlation / np.maximum(norm,1e-12)
    peaks = (score[:,1:-1]>=score[:,:-2]) & (score[:,1:-1]>score[:,2:])
    strongest = np.max(np.where(peaks,score[:,1:-1],0),axis=1)
    eligible = peaks & (score[:,1:-1]>=np.maximum(.67,.92*strongest[:,None]))
    pitches = np.full(len(times),np.nan)
    keep = strongest>=.67
    choices = np.argmax(eligible[keep],axis=1)+1
    pitches[selected[keep]] = 12*np.log2(RATE/lag[choices])
    # Drop isolated pitch estimates that have no sustained periodic neighbor.
    valid = np.isfinite(pitches)
    adjacent = np.r_[False,valid[:-1]] | np.r_[valid[1:],False]
    pitches[~adjacent] = np.nan
    return times,pitches


def db_mean(energy, first, last):
    return 10*np.log10(max(float(np.mean(energy[first:last])),1e-8))


def windows(pitches, times, center):
    rel = (times-center)/RATE
    return pitches[(rel>=-.08) & (rel<=-.012)], pitches[(rel>=.012) & (rel<=.08)]


def median_pitch(values):
    present = values[np.isfinite(values)]
    return float(np.median(present)) if len(present)>=3 else None


def acoustic_profile(wave):
    scale = np.sqrt(np.mean(wave**2))
    if scale < 1e-6:
        raise ValueError("Silent input")
    energy = loudness(wave / scale)
    return energy,pitch_track(wave,energy)


def boundary_measurements(reference, candidate, intervals, *, reference_profile=None):
    if reference.ndim!=1 or candidate.ndim!=1 or len(reference)!=len(candidate):
        raise ValueError("Use mono waveforms on the same timeline")
    if len(intervals)<2 or any(not 0<=a<b<=len(reference) for a,b in intervals):
        raise ValueError("Provide ordered word intervals for a multi-word sample")
    if any(a[1]>b[0] for a,b in zip(intervals,intervals[1:])):
        raise ValueError("Timing intervals overlap")
    original = acoustic_profile(reference) if reference_profile is None else reference_profile
    rendered = acoustic_profile(candidate)
    energy,tracks = zip(original,rendered)
    rows = []
    for i,(left,right) in enumerate(zip(intervals,intervals[1:])):
        # Measure joined words separately from intentional full-sentence pauses.
        if right[0]-left[1] >= round(.035*RATE):
            continue
        center = (left[1]+right[0])//2
        radius = round(.026*RATE)
        outer,inner = round(.064*RATE),round(.010*RATE)
        if center<outer or center+outer>=len(reference):
            continue
        quiet = [float(np.mean(e[center-radius:center+radius] < e.max()*.0005)) for e in energy]
        reset = [db_mean(e,center+inner,center+outer)-db_mean(e,center-outer,center-inner) for e in energy]
        previous,next_word = [windows(p, t, center) for t,p in tracks]
        pitch_windows = [[median_pitch(span) for span in pair] for pair in (previous,next_word)]
        breaks = [float(np.mean(~np.isfinite(np.concatenate(pair)))) for pair in (previous,next_word)]
        pitch_step = [None if None in pair else pair[1]-pair[0] for pair in pitch_windows]
        jump = None if None in pitch_step else abs(pitch_step[1]-pitch_step[0])
        rows.append(dict(after_word=i+1, at_ms=1000*center/RATE,
                         quiet=max(quiet[1]-quiet[0],0),
                         energy_reset_db=abs(reset[1]-reset[0]),
                         pitch_reset_st=jump,
                         voiced_break=max(breaks[1]-breaks[0],0)))
    return rows


def features(rows):
    if not rows:
        raise ValueError("No joins available after excluding intentional pauses")
    out = {}
    for key in FLOORS:
        values = [row[key] for row in rows if row[key] is not None]
        out[key] = float(np.quantile(values,.85)) if values else None
    return out


def verdict(values, scales):
    scored = {key:value/scales[key] for key,value in values.items() if value is not None}
    return dict(score=max(scored.values()), limited_by=max(scored,key=scored.get), passes=max(scored.values())<=1)


def controls(reference, intervals):
    """Positive channel controls and two controlled join defects on the same clock."""
    time = np.arange(len(reference)) / RATE
    yield "gain", reference*.69
    lowpass = butter(2,3300,fs=RATE,output="sos")
    yield "channel", sosfiltfilt(lowpass,reference)
    joined = [a[1] for a,b in zip(intervals,intervals[1:]) if a[1]==b[0]]
    gaps, reset = reference.copy(),reference.copy()
    for center in joined:
        if center < round(.077*RATE) or center+round(.045*RATE)>=len(time):
            continue
        half = round(.024*RATE)
        local = np.arange(-half,half)
        # A Hann taper around a 32 ms mute preserves the clock.
        fade = np.clip((np.abs(local)-round(.016*RATE))/(half-round(.016*RATE)),0,1)
        gaps[center-half:center+half] *= fade
        left, right = round(.068*RATE),round(.034*RATE)
        before = np.arange(center-left,center)
        after = np.arange(center,center+right)
        # A repeated falling word ending, then a new onset with a pitch and gain reset.
        span = np.r_[before,after]
        phase = np.concatenate((np.linspace(0,1,left,endpoint=False),np.linspace(0,1,right)))
        shift = np.r_[np.sin(np.pi*phase[:left])**2 * .005 * RATE,
                      -np.sin(np.pi*phase[left:])**2 * .0025 * RATE]
        gain = np.r_[10**(-8*np.sin(np.pi*phase[:left]/2)**2/20),
                     10**(4*np.cos(np.pi*phase[left:]/2)**2/20)]
        reset[span] = np.interp(span+shift,np.arange(len(reference)),reference)*gain
    yield "inserted_gaps", gaps
    yield "injected_restarts", reset


def trial(root):
    timeline = root/"say-timing-test"
    rows = load(timeline/"audio.json")
    connected_file = root/"connected-word-test"/"audio.json"
    connected = {r["uid"]:r["files"]["connected-words"] for r in load(connected_file)} if connected_file.is_file() else {}
    text_order = sorted({r["text"] for r in rows})
    calibration = set(text_order[::2])
    measured = []
    for row in rows:
        source = audio(row["files"]["say"])
        spans = row["intervals"]
        cases = dict(controls(source,spans))
        cases["isolated_words"] = audio(row["files"]["say-timing"])
        if row["uid"] in connected:
            cases["connected_words"] = audio(connected[row["uid"]])
        for label, signal in cases.items():
            raw = boundary_measurements(source,signal,spans)
            measured.append(dict(uid=row["uid"],voice=row["voice"],text=row["text"],label=label,
                    split="calibration" if row["text"] in calibration else "check",metrics=features(raw),boundaries=raw))
    scales = {}
    for key,floor in FLOORS.items():
        values = [r["metrics"][key] for r in measured if r["split"]=="calibration"
                  and r["label"] in ("gain","channel") and r["metrics"][key] is not None]
        scales[key] = max(floor,float(np.quantile(values,.97))) if values else floor
    for row in measured:
        row.update(verdict(row["metrics"],scales))
    scored = {}
    for label in sorted({r["label"] for r in measured}):
        scored[label] = {}
        for split in ("calibration","check"):
            part = [r for r in measured if r["label"]==label and r["split"]==split]
            scored[label][split] = dict(sentences=len(part),passed=sum(r["passes"] for r in part),
                                    median_score=float(np.median([r["score"] for r in part])))
    path = root/"seam-verifier.json"
    save(path,dict(scales=scales,summary=scored,clips=measured,
        interpretation="Paired acoustic checks. The score is the worst normalized 85th percentile of the four measurements. "
                       "A pass means the measured features are within tolerance. It does not infer listener preference."))
    print(scored,flush=True)
    return scored


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("--uid",help="Score a candidate against this archived say timeline")
    parser.add_argument("--candidate",type=Path)
    parser.add_argument("--fail-on-rejection",action="store_true")
    args=parser.parse_args()
    if args.uid is None and args.candidate is None:
        trial(args.archive)
    else:
        if args.uid is None or args.candidate is None:
            parser.error("Scoring requires both --uid and --candidate")
        import json

        rows = load(args.archive/"say-timing-test"/"audio.json")
        row = next((r for r in rows if r["uid"]==args.uid),None)
        if row is None:
            parser.error(f"Unknown timeline {args.uid}")
        settings = load(args.archive/"seam-verifier.json")
        joins = boundary_measurements(audio(row["files"]["say"]),audio(args.candidate),row["intervals"])
        metrics = features(joins)
        result = dict(verdict(metrics,settings["scales"]),metrics=metrics,boundaries=joins)
        print(json.dumps(result,indent=2))
        if args.fail_on_rejection and not result["passes"]:
            raise SystemExit(1)
