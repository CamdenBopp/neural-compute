"""Distill native standalone speech outputs into the shared checkpoint."""
import argparse
import json
from pathlib import Path
import tempfile

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
from mlx.utils import tree_flatten
import numpy as np

from . import unified_core as core
from . import unified_v2 as model


def load(path):
    return json.loads(path.read_text())


def dump(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def train(checkpoint, data, steps):
    out = Path(tempfile.mkdtemp(prefix="output-distill-", dir=checkpoint.parent.parent))
    print("Run directory", out, flush=True)
    vocabulary = load(checkpoint.parent / "vocabulary.json")
    rows = load(data / "teacher-training.json")
    held = load(data / "prospective-speech.json")
    archive = load(checkpoint.parent / "speech-test.json")
    earlier = load(checkpoint.parent / "fresh-speech/speech-test.json")
    dump(out / "vocabulary.json", vocabulary)
    cohorts = dict(prospective=held, legacy=archive, earlier=earlier)
    dump(out / "protocol.json", dict(
        initial_checkpoint=str(checkpoint), steps=steps, seed=604061,
        source="Six-thousand standalone voice weights.pt; frozen 96-frame teacher acoustic network",
        training_sentences=len(rows), new_prompts=sum(row["id"].startswith("distill-") for row in rows),
        frozen="Everything except the temporal bridge and speech context adapter, including duration and all geometry paths",
        matched_control="Same training contexts, initialization, steps and schedule with latent targets and no output-spectrum loss",
        direct_loss="Teacher hidden latent MSE + two times native-decoder magnitude MSE + time and frequency difference losses",
    ))

    encoded = [core.speech_inputs(row["text"], row["voice"], vocabulary) for row in rows]
    ids, flags = (np.concatenate(kind) for kind in zip(*encoded))
    with np.load(data / "standalone-targets.npz", allow_pickle=False) as tensors:
        targets = tensors["latents"]
        check_z, check_magnitude = tensors["check_latent"], tensors["check_spectrum"]
    assert len(ids) == len(targets)
    direct, control = (model.UnifiedV2(len(vocabulary)) for _ in range(2))
    for net in (direct, control):
        net.load_weights(str(checkpoint))
        net.freeze()
        net.temporal.bridge.unfreeze()
        net.temporal.context_delta.unfreeze()
    originals = dict(tree_flatten(direct.parameters()))
    native = np.array(direct.temporal.spectrum(mx.array(check_z), frames=96))
    max_error = float(np.max(np.abs(native - check_magnitude)))
    if max_error > .0001:
        raise ValueError(f"MLX teacher port disagrees with original standalone output by {max_error}")
    scales = mx.array(np.maximum(targets.astype(np.float32).std(axis=0), .25))
    dump(out / "teacher-parity.json", dict(words=len(check_z), max_abs_error=max_error,
                                          native_spectrum_frames=96, student_frames=48))
    indices = np.linspace(0, 95, core.SPEECH_FRAMES)
    lower = mx.array(indices.astype(np.int32))
    upper = mx.minimum(95, lower + 1)
    mix = mx.array(indices % 1, dtype=mx.float32)

    def latent_loss(net, x, flags, teacher):
        prediction = net.speech_latent(x, flags)
        return mx.mean(((prediction - teacher) / scales)**2)

    def direct_loss(net, x, flags, teacher, expected):
        prediction = net.speech_latent(x, flags)
        residual = net.temporal.spectrum(prediction) - expected
        timing = residual[:, :, 1:] - residual[:, :, :-1]
        frequency = residual[:, 1:, :] - residual[:, :-1, :]
        return (mx.mean(((prediction - teacher) / scales)**2) + 2 * mx.mean(residual**2)
                + .45 * mx.mean(timing**2) + .28 * mx.mean(frequency**2))

    direct_grad = nn.value_and_grad(direct, direct_loss)
    control_grad = nn.value_and_grad(control, latent_loss)
    optimizers = (optim.Adam(.0006), optim.Adam(.0006))
    rng = np.random.default_rng(604061)
    for step in range(1, steps + 1):
        selected = rng.integers(len(ids), size=104)
        inputs = tuple(mx.array(values[selected]) for values in (ids, flags, targets))
        reference = direct.temporal.spectrum(inputs[-1].astype(mx.float32), frames=96)
        teacher = reference[:, :, lower] * (1 - mix) + reference[:, :, upper] * mix
        mx.eval(teacher)
        scores = []
        for net, optimizer, gradient, args in (
            (direct, optimizers[0], direct_grad, (*inputs, teacher)),
            (control, optimizers[1], control_grad, inputs),
        ):
            loss, grad = gradient(net, *args)
            optimizer.update(net, grad)
            mx.eval(net.trainable_parameters(), optimizer.state, loss)
            scores.append(loss.item())
        if step == steps * 3 // 5:
            for optimizer in optimizers:
                optimizer.learning_rate = .00025
        if step % 400 == 0 or step == steps:
            row = dict(step=step, direct_loss=scores[0], latent_control_loss=scores[1])
            with (out / "training.jsonl").open("a") as trace:
                trace.write(json.dumps(row) + "\n")
            for filename, net in (("unified-v2.safetensors", direct), ("latent-control.safetensors", control)):
                net.save_weights(str(out / filename))
            print(row, flush=True)
    changed = [name for name, value in tree_flatten(direct.parameters())
               if not bool(mx.array_equal(value, originals[name]).item())]
    assert changed and all(name.startswith(("temporal.bridge.", "temporal.context_delta.")) for name in changed)
    dump(out / "parameter-audit.json", dict(updated=changed,
                                          all_other_parameters_unchanged=True))
    initial = model.UnifiedV2(len(vocabulary))
    initial.load_weights(str(checkpoint))
    for cohort, tests in cohorts.items():
        folder = out / cohort
        folder.mkdir()
        dump(folder / "speech-test.json", tests)
        for tag, net in (("initial", initial), ("output-distill", direct), ("latent-control", control)):
            audio_dir = folder / tag
            audio_dir.mkdir()
            for row in tests:
                core.speech_preview(net, row["text"], row["voice"], vocabulary, audio_dir / (row["id"] + ".wav"))
    dump(out / "completed.json", dict(steps=steps, words=len(ids), cohorts={k: len(v) for k, v in cohorts.items()}))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("checkpoint", type=Path)
    cli.add_argument("data", type=Path)
    cli.add_argument("--steps", type=int, default=2800)
    args = cli.parse_args()
    train(args.checkpoint, args.data, args.steps)
