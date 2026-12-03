"""Fit and evaluate the three adapters of a shared checkpoint with a fixed backbone."""
import argparse
import json
from pathlib import Path
import tempfile

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np

from . import streamed_shapes as shape
from . import unified_core as original
from . import unified_training as study
from . import unified_v2 as v2
from . import unified_plan_study as plan
from . import unified_view_diagnostics as depth

SEED = 262721


def dump(file, data):
    file.write_text(json.dumps(data, indent=2) + "\n")


def initializer(starter, vocab, teacher):
    net = v2.UnifiedV2(len(vocab))
    net.load_weights(str(starter), strict=False)
    net.temporal.import_teacher(teacher)
    return net


def freeze_for_fit(network, fit_fusion):
    network.freeze()
    network.temporal.context_delta.unfreeze()
    network.temporal.bridge.unfreeze()
    network.plan.unfreeze()
    if fit_fusion:
        network.fusion.unfreeze()


def speech_loss(net, batch, scales, distill):
    ids, flags, teacher, aligned = batch
    z = net.speech_latent(ids, flags)
    spectrum = net.temporal.spectrum(z)
    error = spectrum - aligned.reshape(spectrum.shape)
    delta = error[:, :, 1:] - error[:, :, :-1]
    supervised = mx.mean(error**2) + .65 * mx.mean(delta**2)
    if distill:
        return .4 * supervised + mx.mean(((z - teacher) / scales)**2)
    return supervised


def plan_loss(net, batch, condition):
    design, revealed, answers, labels = batch
    logits = net.plan_logits(design, answers, labels, condition)
    error = nn.losses.cross_entropy(logits.reshape(-1, v2.PLAN_RANGE), labels.reshape(-1), reduction="none")
    mask = (~revealed).reshape(-1)
    return mx.sum(error * mask) / mx.maximum(mx.sum(mask), 1)


def depth_loss(net, batch):
    front, side, target = batch
    logits = net("shape-two", (front, side))
    return mx.mean(nn.losses.binary_cross_entropy(logits, target, reduction="none") * (1 + 3 * target))


def depth_evaluation(parent, network, volumes, out, label):
    test = depth.observations(volumes)
    front, side, front_visible, hidden, side_visible, side_hidden = test
    single = (np.array(parent("shape", mx.array(front))) >= 0).reshape(volumes.shape)
    preserved = (np.array(network("shape", mx.array(front))) >= 0).reshape(volumes.shape)
    if not np.array_equal(single, preserved):
        raise RuntimeError("The original single-view predictions changed")
    dual = (np.array(network("shape-two", (mx.array(front), mx.array(side)))) >= 0).reshape(volumes.shape)
    shared_hidden = hidden & side_hidden
    branches = {
        "one_view": single,
        "projector_only": side_visible | (single & side_hidden),
        "two_view": side_visible | (dual & side_hidden),
    }
    if label == "fresh":
        index = 0
        n = shape.GRID
        np.save(out / "front.npy", front[index].reshape(n, n))
        np.save(out / "side.npy", side[index].reshape(n, n))
        grids = dict(single=front_visible[index] | (single[index] & hidden[index]),
                     paired=v2.two_view_completion(network, front[index].reshape(n, n), side[index].reshape(n, n)),
                     reference=volumes[index])
        for tag, voxels in grids.items():
            original.mesh_from_voxels(voxels).export(out / f"shape-{tag}.glb")
    return dict(objects=len(volumes), single_view_identical=True, **{
        name: dict(front_hidden=float(depth.overlap(grid, volumes, hidden).mean()),
                   both_hidden=float(depth.overlap(grid, volumes, shared_hidden).mean()))
        for name, grid in branches.items()
    })


def write_speech(out, role, network, rows, vocab):
    folder = out / role
    folder.mkdir()
    for row in rows:
        original.speech_preview(network, row["text"], row["voice"], vocab, folder / (row["id"] + ".wav"))


def run(checkpoint, data, steps, recover=None):
    out = recover or Path(tempfile.mkdtemp(prefix="three-upgrades-", dir=checkpoint.parent.parent))
    print("Run directory", out, flush=True)
    dump(out/"protocol.json", dict(
        seed=SEED, starting_checkpoint=str(checkpoint), steps=steps,
        shared_weights="Retained and frozen core, original adapters and heads stay frozen",
        speech="Teacher timeline/convolutions imported and frozen in both arms; shared features feed learned bridge",
        speech_ablation="Aligned spectra versus aligned spectra plus teacher hidden acoustic latents",
        cad="6,800 synthetic layouts; 96 different held-out nominal drawings; known-answer masking in training",
        shape="Optional side-input adapter and residual, with a fixed projection-only comparator",
    ))
    speech, _, vocab, speech_rows, _ = study.speech_data(
        study.SPEECH_ROOT, Path("artifacts/unified-model/data/speech-heldout"))
    dump(out / "vocabulary.json", vocab)
    dump(out / "speech-test.json", speech_rows)
    speech_archive = json.loads((study.SPEECH_ROOT / "manifest.json").read_text())
    train_ids = [r["id"] for r in speech_archive if r["split"] == "train"]
    with np.load(data/"teacher-latents.npz", allow_pickle=False) as teacher:
        latent, row_ids = teacher["latent"], teacher["row_ids"]
        assert len(latent) == len(speech[0]) and train_ids == row_ids.tolist()
        mx.random.seed(SEED)
        main = initializer(checkpoint, vocab, teacher)
        twin = v2.UnifiedV2(len(vocab))
        twin.update(main.parameters())
        mx.eval(main.parameters(), twin.parameters())
    scales = mx.array(np.maximum(latent.astype(np.float32).std(axis=0), .25))
    parent = original.Unified(len(vocab))
    parent.load_weights(str(checkpoint))
    if recover:
        main.load_weights(str(out / "unified-v2.safetensors"))
        dump(out / "evaluation-recovery.json", dict(
            issue="NumPy integer in CAD JSON export after training",
            treatment="Loaded intact integrated result and refit the matched control on the original seed and batches.",
        ))
    freeze_for_fit(main, True)
    freeze_for_fit(twin, False)

    design, targets, tests = plan.layout_data()
    with np.load(Path("artifacts/unified-model/data/shape-train.npz"), allow_pickle=False) as packed:
        volumes = np.unpackbits(packed["packed"], axis=1, count=shape.GRID**3).astype(bool)
        volumes = volumes.reshape((-1,) + (shape.GRID,) * 3)
    credits = {item["voxel_sha256"] for item in json.loads(
        Path("artifacts/unified-model/data/shape-train-credits.json").read_text())}
    shape_sets = {"prior": study.SHAPE_EVAL, "fresh": data / "fresh-shape"}
    testing = {}
    for label, folder in shape_sets.items():
        with np.load(folder / "holdout.npz", allow_pickle=False) as archive:
            testing[label] = archive["voxels"]
        group = json.loads((folder / "holdout-credits.json").read_text())
        assert credits.isdisjoint(item["voxel_sha256"] for item in group)
        if label == "fresh":
            dump(out / "shape-example-credit.json", group[0])

    def main_loss(net, audio, cuts, geometry):
        return speech_loss(net, audio, scales, True) + .5 * plan_loss(net, cuts, True) + depth_loss(net, geometry)
    def twin_loss(net, audio, cuts):
        return speech_loss(net, audio, scales, False) + .5 * plan_loss(net, cuts, False)
    def make_batch(rng):
        indexes = rng.integers(len(latent), size=80)
        audio = tuple(mx.array(item[indexes]) for item in (*speech[:2], latent, speech[2][:, :-1]))
        indexes = rng.integers(len(design), size=64)
        target = targets[indexes]
        seen = rng.random(target.shape) < rng.random((len(target), 1)) * .85
        cuts = tuple(mx.array(item) for item in (design[indexes], seen, plan.mask_answers(target, seen), target))
        chosen = volumes[rng.integers(len(volumes), size=20)]
        batch = np.stack([volume.transpose(rng.permutation(3)) for volume in chosen])
        front, side, *_ = depth.observations(batch)
        geometry = (mx.array(front), mx.array(side), mx.array(batch.reshape(len(batch), -1), dtype=mx.float32))
        return audio, cuts, geometry

    main_grad = nn.value_and_grad(main, main_loss)
    twin_grad = nn.value_and_grad(twin, twin_loss)
    main_opt, twin_opt = optim.Adam(.001), optim.Adam(.001)
    rng = np.random.default_rng(SEED)
    for i in range(steps):
        audio, cuts, geometry = make_batch(rng)
        if not recover:
            m_loss, grad = main_grad(main, audio, cuts, geometry)
            main_opt.update(main, grad)
            mx.eval(main.trainable_parameters(), main_opt.state)
        t_loss, grad = twin_grad(twin, audio, cuts)
        twin_opt.update(twin, grad)
        mx.eval(twin.trainable_parameters(), twin_opt.state)
        if i + 1 == steps * 3 // 5:
            main_opt.learning_rate = .0004
            twin_opt.learning_rate = .0004
        if (i + 1) % 400 == 0 or i + 1 == steps:
            if not recover:
                main.save_weights(str(out/"unified-v2.safetensors"))
            twin.save_weights(str(out/"matched-control.safetensors"))
            a, b = (None if recover else m_loss.item()), t_loss.item()
            with (out / ("recovered-control.jsonl" if recover else "training.jsonl")).open("a") as file:
                file.write(json.dumps(dict(step=i+1, integrated_loss=a, control_loss=b)) + "\n")
            print("update", i+1, a, b, flush=True)

    print("Fitting done, measuring 3D and CAD", flush=True)
    stats = dict(shape={label: depth_evaluation(parent, main, grids, out, label)
                        for label, grids in testing.items()},
                 cad=plan.evaluate(main, twin, tests, out))
    dump(out / "summary.json", stats)
    write_speech(out, "distilled-temporal", main, speech_rows, vocab)
    write_speech(out, "supervised-temporal", twin, speech_rows, vocab)
    print(stats, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("checkpoint", type=Path)
    cli.add_argument("data", type=Path)
    cli.add_argument("--steps", type=int, default=3200)
    cli.add_argument("--recover", type=Path)
    args = cli.parse_args()
    run(args.checkpoint, args.data, args.steps, args.recover)
