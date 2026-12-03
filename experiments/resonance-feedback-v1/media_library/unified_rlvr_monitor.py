"""Resume RLVR with a fixed cross-task monitor and automatic checkpoint selection."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np

from . import mounting_plate as cad
from . import mounting_study as plate
from . import streamed_shapes as shape
from . import unified_core as model
from . import unified_rlvr as rl
from . import unified_rlvr_cad as cad_eval
from . import unified_training as study

SEED = 228041
INTERVALS = (500, 1500, 3000, 4500, 6000, 8000, 10000, 12000)
LIMITS = dict(cad_pass96=4, shape_iou=0.015, speech_errors=5)
MIN_GAIN_POINTS = 0.5
PATIENCE = 3
REPLAY = 0.35


def load(path):
    return json.loads(path.read_text())


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def cad_setup(cases):
    features = mx.array(np.stack([plate.encode(c["blueprint"]) for c in cases]))
    targets = np.full((len(cases), plate.MAX_LENGTH), plate.PAD)
    for i, case in enumerate(cases):
        targets[i, :len(case["teacher"])] = case["teacher"]
    # Keep the same draw order used by the archived sample-only comparator.
    uniform = np.random.default_rng(cad_eval.SEED).random(
        (len(cases), cad_eval.CAPS[-1], plate.MAX_LENGTH, plate.PAD + 1)
    )
    return features, targets, -np.log(-np.log(uniform))


def cad_monitor(network, cases, fixed):
    x, targets, noise = fixed
    logits = np.array(network("cad", x)).reshape(len(cases), plate.MAX_LENGTH, plate.PAD + 1)
    commands = (logits[:, None] + noise).argmax(axis=-1)
    _, has_match = rl.cad_reward(commands, targets)
    first_match = []
    for i, case in enumerate(cases):
        valid = None
        target = cad.symbolic_layout(case["teacher"])
        for attempt in np.flatnonzero(has_match[i]):
            row = commands[i, attempt].tolist()
            program = row[:row.index(plate.PAD)] if plate.PAD in row else row
            layout = cad.symbolic_layout(program)
            outcome = plate.evaluation(lambda w, d: cad.locations(layout, w, d), target)
            if plate.passed(outcome):
                valid = int(attempt)
                break
        first_match.append(valid)
    return {f"cad_pass{n}": sum(i is not None and i < n for i in first_match) for n in cad_eval.CAPS}


def monitor(network, step, out, vocab, held_speech, cases, fixed_cad, held_shape, asr_python):
    probe = out / "monitor" / f"{step:05d}"
    voice = probe / "unified"
    voice.mkdir(parents=True)
    dump(probe / "speech-test.json", held_speech)
    by_text = {}
    for row in held_speech:
        by_text.setdefault(row["text"], []).append(row)
    chosen = [next((row for row in rows if row["voice"] == i % 3 + 1), rows[0])
              for i, rows in enumerate(by_text.values())]
    for row in chosen:
        model.speech_preview(network, row["text"], row["voice"], vocab, voice / (row["id"] + ".wav"))
    asr = subprocess.Popen([str(asr_python), "-m", "media_library.unified_speech_asr",
                            str(probe), str(study.SPEECH_ROOT), "--arms", "unified"],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        cad_metrics = cad_monitor(network, cases, fixed_cad)
        shape_rows = shape.score(study.ShapeView(network), list(zip(*held_shape, strict=True)), None)
    finally:
        try:
            log, _ = asr.communicate(timeout=180)
        except subprocess.TimeoutExpired:
            asr.kill()
            log, _ = asr.communicate()
            (probe / "asr.log").write_text(log)
            raise
        (probe / "asr.log").write_text(log)
    if asr.returncode:
        raise RuntimeError(f"Speech monitor failed at update {step}. See {probe / 'asr.log'}")
    recognized = load(probe / "asr-protocol.json")["ids"]
    if recognized != [row["id"] for row in chosen]:
        raise RuntimeError("Speech monitor selected a different test set than the renderer")
    transcript = load(probe / "asr-summary.json")["unified"]
    metrics = dict(step=step, **cad_metrics, shape_iou=float(np.mean(
        [row["learned_hidden_iou"] for row in shape_rows])),
        shape_count=len(shape_rows), speech_errors=transcript["errors"], speech_words=transcript["words"],
        speech_wer=transcript["wer"], speech_exact=transcript["exact"], cad_count=len(cases))
    dump(probe / "metrics.json", metrics)
    return metrics


def differences(current, best):
    return dict(cad=100 * (current["cad_pass96"] - best["cad_pass96"]) / best["cad_count"],
                shape=100 * (current["shape_iou"] - best["shape_iou"]),
                speech=100 * (best["speech_wer"] - current["speech_wer"]))


def regressions(current, best):
    return [key for key in LIMITS if (
        best[key] - current[key] if key != "speech_errors" else current[key] - best[key]
    ) >= LIMITS[key]]


def save(network, target):
    staging = target.with_suffix(".new.safetensors")
    network.save_weights(str(staging))
    staging.replace(target)


def run(checkpoint, data, steps, asr_python):
    if shutil.disk_usage(checkpoint.parent).free < 2 * 1024**3:
        raise RuntimeError("Keep two GiB free before starting the monitored continuation")
    out = Path(tempfile.mkdtemp(prefix="monitored-", dir=checkpoint.parent.parent))
    print("Run directory", out, flush=True)
    intervals = sorted({step for step in INTERVALS if step < steps} | {steps})
    dump(out / "protocol.json", dict(start=str(checkpoint), ceiling=steps, monitor_steps=intervals,
         seed=SEED, reward="Existing three-task reward objective and three-cut curriculum",
         optimizer="Fresh Adam, 0.000075 decays to 0.0000375 after update 6000",
         replay=REPLAY, regression_limits=LIMITS, patience=PATIENCE,
         minimum_average_gain_percentage_points=MIN_GAIN_POINTS,
         selection="Mean delta in CAD pass@96 percentage, shape IoU percentage and negative WER percentage",
         rollback="Best passed checkpoint, including update zero",
         benchmark="Fixed archived holdouts reused for model selection; evaluated scores are validation scores"))
    speech, held_words, vocab, held_speech, _ = study.speech_data(study.SPEECH_ROOT, data / "speech-heldout")
    if vocab != load(checkpoint.parent / "vocabulary.json"):
        raise ValueError("Checkpoint and training vocabulary differ")
    cases = load(study.CAD_ROOT / "results.json")
    cad_data = rl.three_cut_examples(5200, cases)
    fixed_cad = cad_setup(cases)
    with np.load(data / "shape-train.npz", allow_pickle=False) as file:
        volumes = np.unpackbits(file["packed"], axis=1, count=shape.GRID**3).astype(bool)
        volumes = volumes.reshape((-1,) + (shape.GRID,) * 3)
    with np.load(study.SHAPE_EVAL / "holdout.npz", allow_pickle=False) as file:
        held_shape = load(study.SHAPE_EVAL / "holdout-credits.json"), file["voxels"]
    assert len(volumes) == len(load(data / "shape-train-credits.json"))
    assert {r["voxel_sha256"] for r in load(data / "shape-train-credits.json")}.isdisjoint(
        r["voxel_sha256"] for r in held_shape[0])
    dump(out / "vocabulary.json", vocab)

    mx.random.seed(SEED)
    rng = np.random.default_rng(SEED)
    network = model.Unified(len(vocab))
    network.load_weights(str(checkpoint))
    grad = nn.value_and_grad(network, rl.policy_objective)
    optimizer = optim.Adam(.000075)
    baseline = monitor(network, 0, out, vocab, held_speech, cases, fixed_cad, held_shape, asr_python)
    best = baseline
    candidate = out / "unified.safetensors"
    save(network, candidate)
    checks = [dict(**baseline, disposition="start")]
    dump(out / "monitor.json", checks)
    print(checks[-1], flush=True)
    flat_checks = 0
    reason = "update ceiling reached"
    window = []
    for step in range(1, steps + 1):
        batches = study.make_batches(speech, cad_data, volumes, rng)
        word, words = rl.sample_speech(network, batches[0])
        layout, exact = rl.sample_cad(network, batches[1])
        geometry, overlap = rl.sample_shape(network, batches[2])
        mx.eval(word, layout, geometry)
        value, gradients = grad(network, *batches, word, layout, geometry, REPLAY)
        optimizer.update(network, gradients)
        mx.eval(network.parameters(), optimizer.state, value)
        window.append((exact, overlap.item(), words.item()))
        if step == 6000:
            optimizer.learning_rate = .0000375
        if step % 250 == 0:
            averages = np.mean(window, axis=0)
            with (out / "training.jsonl").open("a") as log:
                log.write(json.dumps(dict(step=step, sampled_cad_exact=averages[0],
                                          sampled_shape_iou=averages[1], acoustic_reward=averages[2])) + "\n")
            window.clear()
        if step not in intervals:
            continue

        current = monitor(network, step, out, vocab, held_speech, cases, fixed_cad, held_shape, asr_python)
        delta = differences(current, best)
        score = float(np.mean(list(delta.values())))
        failed = regressions(current, best)
        if failed:
            verdict = "regression"
            reason = "regression in " + ", ".join(failed)
        elif score >= MIN_GAIN_POINTS:
            best = current
            save(network, candidate)
            flat_checks = 0
            verdict = "new best"
        else:
            flat_checks += 1
            verdict = "below improvement threshold"
        checks.append(dict(**current, disposition=verdict, failures=failed,
                           delta_points=delta, average_gain_points=score, selected_step=best["step"]))
        dump(out / "monitor.json", checks)
        print(checks[-1], flush=True)
        if failed:
            break
        if flat_checks >= PATIENCE and step >= 3000:
            reason = "plateau across three scheduled evaluations"
            break
    network.load_weights(str(candidate))
    decision = dict(updates_completed=step, updates_ceiling=steps, selected=best, starting=baseline, reason=reason)
    dump(out / "decision.json", decision)
    print(decision, flush=True)
    study.evaluate({"unified": (network,) * 3}, held_words, held_speech, vocab, cases, held_shape, out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("data", type=Path)
    parser.add_argument("--steps", type=int, default=12000)
    parser.add_argument("--asr-python", type=Path, default=Path("/opt/homebrew/bin/python3.11"))
    args = parser.parse_args()
    if not 1 <= args.steps <= 12000:
        parser.error("updates must be between 1 and 12000")
    if not args.asr_python.is_file():
        parser.error("supply a Python binary with the offline speech recognizer")
    run(args.checkpoint, args.data, args.steps, args.asr_python)
