"""Test VOT measurement and closed-loop correction on controlled aspiration edits."""
import argparse
from math import ceil
from pathlib import Path

import numpy as np
from scipy.io.wavfile import read, write
from scipy.signal import resample

from media_library.unified_speech_strategy import save

from .vot_benchmark import fit_event_distribution, load_fixture, predict, waveform_features

PLANTS_MS = (-30, -15, 0, 15, 30)
REPAIR_LIMIT_MS = 42
MIN_REFERENCE_MS = 66
TOLERANCE_MS = 8
STRATEGIES = ("unrepaired", "clock_only", "one_step", "three_tries", "oracle")


def with_gap_change(signal, rate, first, last, shift_ms):
    """Change duration inside aspiration while preserving the release and vowel samples."""
    delta = round(shift_ms*rate/1000)
    if delta == 0:
        return signal, 0.
    interior = signal[first:last]
    size = len(interior)+delta
    if size < round(.008*rate):
        raise ValueError("Edit would remove the aspiration margin")
    edited = resample(interior,size)
    seam = min(round(.002*rate),size//4,len(interior)//4)
    fade = .5-.5*np.cos(np.linspace(0,np.pi,seam))
    edited[:seam] = fade*edited[:seam]+(1-fade)*interior[:seam]
    edited[-seam:] = (1-fade)*edited[-seam:]+fade*interior[-seam:]
    return np.concatenate((signal[:first],edited,signal[last:])), 1000*delta/rate


def delay_ms(endpoints):
    return float(1000*(endpoints[1]-endpoints[0]))


def assess(row, edited, rate, checkpoint):
    design = np.column_stack((row["alignment"],waveform_features(row["times"],edited,rate)))
    return predict(dict(row, acoustic=design),"acoustic",checkpoint)


def metrics(rows):
    summary = {}
    for name in STRATEGIES:
        outcomes = np.array([r["arms"][name]["true_residual_ms"] for r in rows])
        reference = np.array([r["arms"]["unrepaired"]["true_residual_ms"] for r in rows])
        summary[name] = dict(mean_absolute_residual_ms=float(np.mean(abs(outcomes))),
                             median_absolute_residual_ms=float(np.median(abs(outcomes))),
                             within_10_ms=int((abs(outcomes)<=10).sum()),
                             improved=int((abs(outcomes)<abs(reference)-1e-8).sum()),
                             worsened=int((abs(outcomes)>abs(reference)+1e-8).sum()))
    return summary


def run(root,out):
    source = [item for item in load_fixture(root) if item["phase"]=="train"]
    cohort = [row for row in source if row["phone"]=="P" and delay_ms(row["marks"])>=MIN_REFERENCE_MS
              and row["marks"][1]+.040 < row["times"][-1]]
    results = []
    banks = {}
    out.mkdir(parents=True,exist_ok=False)
    for row in cohort:
        key = row["speaker"],row["word"]
        if key not in banks:
            eligible = [other for other in source if other["speaker"]!=key[0] and other["word"]!=key[1]]
            banks[key] = {arm:fit_event_distribution(eligible,arm) for arm in ("alignment","acoustic")}
        controlled = banks[key]["acoustic"]
        fixed = predict(row,"alignment",banks[key]["alignment"])
        rate, pcm = read(root/"train"/"voiceless"/f"{row['uid']}.wav")
        native = pcm.astype(np.float64)
        level = max(np.sqrt(np.mean(native**2)),1e-7)
        native /= level
        release, voicing = row["marks"]
        first = round((release+.012)*rate)
        last = round((voicing-.012)*rate)
        target = delay_ms(row["marks"])
        observed_native = delay_ms(assess(row,native,rate,controlled))
        for plant_ms in PLANTS_MS:
            plant, actual_plant_ms = with_gap_change(native,rate,first,last,plant_ms)
            observed = delay_ms(assess(row,plant,rate,controlled))
            actions = {}
            min_action = max(-REPAIR_LIMIT_MS,ceil(8.-(last-first)*1000/rate-plant_ms))

            def sample(action_ms):
                action = int(np.clip(round(action_ms),min_action,REPAIR_LIMIT_MS))
                if action not in actions:
                    # Render each proposal from the immutable source. Resampling does not cascade.
                    waveform, real_shift = with_gap_change(native,rate,first,last,plant_ms+action)
                    guess = delay_ms(assess(row,waveform,rate,controlled))
                    actions[action] = dict(action_ms=action,estimate_ms=guess,true_residual_ms=real_shift)
                return actions[action]

            unmodified = sample(0)
            static_error = target-delay_ms(fixed)
            static = sample(static_error if abs(static_error)>TOLERANCE_MS else 0)
            # The verifier sees the waveform and the original coarse clock. The target is a scalar.
            error_ms = target-observed
            feedback = sample(error_ms if abs(error_ms)>TOLERANCE_MS else 0)
            proposed = [unmodified]
            if feedback["action_ms"] != 0:
                proposed.append(feedback)
            for _ in range(2):
                closest = min(proposed,key=lambda record:abs(record["estimate_ms"]-target))
                error_ms = target-closest["estimate_ms"]
                if abs(error_ms)<=TOLERANCE_MS:
                    break
                correction = np.clip(error_ms,-12,12)
                action = int(np.clip(round(closest["action_ms"]+correction),min_action,REPAIR_LIMIT_MS))
                if any(action == record["action_ms"] for record in proposed):
                    break
                proposed.append(sample(action))
            selected = min(proposed,key=lambda record:abs(record["estimate_ms"]-target))
            arms = dict(unrepaired=unmodified,clock_only=static,one_step=feedback,three_tries=selected,
                        oracle=sample(-plant_ms))
            results.append(dict(uid=row["uid"],speaker=row["speaker"],word=row["word"],target_ms=target,
                planted_shift_ms=actual_plant_ms,signed_error_ms=observed-(target+actual_plant_ms),
                estimated_shift_ms=observed-observed_native, trials=len(proposed)-1,arms=arms))
            if row is cohort[0] and plant_ms==30:
                repaired,_ = with_gap_change(native,rate,first,last,plant_ms+selected["action_ms"])
                gap = np.zeros(round(.4*rate))
                sequence = np.concatenate((native,gap,plant,gap,repaired))
                write(out/"listen-original-lengthened-repaired.wav",rate,
                      np.rint(np.clip(sequence*level,-32768,32767)).astype("<i2"))

    if not results:
        raise RuntimeError("No annotated aspiration regions can support all four controls")
    perturbed = [r for r in results if r["planted_shift_ms"]!=0]
    clean = [r for r in results if r["planted_shift_ms"]==0]
    error = np.array([r["estimated_shift_ms"]-r["planted_shift_ms"] for r in perturbed])
    summary = dict(utterances=len(cohort),perturbed_cases=len(perturbed),clean_cases=len(clean),
                   tolerance_ms=TOLERANCE_MS,metrics=metrics(perturbed),clean_controls=metrics(clean),
                   measurement=dict(mean_absolute_shift_error_ms=float(np.mean(abs(error))),
                        median_absolute_shift_error_ms=float(np.median(abs(error))),
                        correct_shift_direction=sum(bool(np.sign(r["estimated_shift_ms"])==np.sign(r["planted_shift_ms"]))
                                                    for r in perturbed)),
                   protocol="Positive /p/ aspiration. Fixed word/phone search timing. All fits exclude the evaluated "
                            "speaker and written target. A native timestamp defines the edit region and scalar target. "
                            "The repair policy sees the proposal waveform and scalar target. "
                            "The renderer uses the pristine waveform to make each proposal.")
    save(out/"scores.json",summary)
    save(out/"measurements.json",results)
    print(summary,flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures",type=Path)
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    run(args.fixtures,args.out)
