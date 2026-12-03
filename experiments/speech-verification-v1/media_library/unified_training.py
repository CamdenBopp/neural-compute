"""Fit a shared multimodal core and matched task-specific controls."""
import argparse
import json
from pathlib import Path
import re
import shutil
import tempfile

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np

from . import mounting_plate as cad
from . import mounting_study as plate
from . import streamed_shapes as shape
from . import unified_core as model

ROOT = Path("artifacts")
SPEECH_ROOT = ROOT / "source_filter/six-thousand"
CAD_ROOT = ROOT / "mounting-study/mounting-xscc4hqt"
SHAPE_EVAL = ROOT / "streamed-shapes/retention-expansion-1"
SEED = 483201


def encode_speech(rows, vocabulary, source):
    count = sum(len(re.findall("[a-z]+", row["text"].lower())) for row in rows)
    inputs = np.empty((count, 3), dtype=np.int32)
    flags = np.empty((count, 6), dtype=np.float32)
    targets = np.empty((count, model.BANDS * model.SPEECH_FRAMES + 1), dtype=np.float16)
    position = 0
    for row in rows:
        sequence, cues = model.speech_inputs(row["text"], row["voice"], vocabulary)
        part = slice(position, position + len(sequence))
        with np.load(source / f"{row['id']}-{row['voice']}.npz") as file:
            target = model.interpolate(file["s"], model.SPEECH_FRAMES)
            length = np.log(np.maximum(file["d"], .04))
        inputs[part], flags[part] = sequence, cues
        targets[part, :-1] = target.reshape(len(sequence), -1)
        targets[part, -1] = length
        position += len(sequence)
    return inputs, flags, targets


def speech_data(source, holdout_source):
    rows = json.loads((source / "manifest.json").read_text())
    train = [row for row in rows if row["split"] == "train"]
    heldout = [row for row in rows if row["split"] != "train"]
    vocabulary = sorted({word for row in train for word in re.findall("[a-z]+", row["text"].lower())})
    heldout = [row for row in heldout if set(re.findall("[a-z]+", row["text"].lower())) <= set(vocabulary)
               and (holdout_source / f"{row['id']}-{row['voice']}.npz").exists()]
    if not heldout:
        raise ValueError("No held-out alignments. Run unified_speech_holdout before training.")
    train_arrays = encode_speech(train, vocabulary, source / "aligned")
    return train_arrays, encode_speech(heldout, vocabulary, holdout_source), vocabulary, heldout, len(train)


def cad_data(source, examples):
    cases = json.loads((source / "results.json").read_text())
    excluded = {plate.fingerprint(cad.symbolic_layout(case["teacher"])) for case in cases}
    rng = np.random.default_rng(SEED + 11)
    data, labels = [], []
    while len(data) < examples:
        length = int(rng.integers(3, plate.MAX_LENGTH + 1))
        program = tuple(map(int, rng.integers(plate.PAD, size=length)))
        if program[-1] < len(cad.MOVES):
            continue
        layout = cad.symbolic_layout(program)
        if len(layout) > plate.MEASUREMENTS or not plate.valid(layout):
            continue
        signature = plate.fingerprint(layout)
        if signature in excluded:
            continue
        excluded.add(signature)
        data.append(plate.encode(plate.paired_blueprint(layout)))
        labels.append(list(program) + [plate.PAD] * (plate.MAX_LENGTH - length))
    return (np.array(data), np.array(labels)), cases


def losses(net, task, batch):
    if task == "speech":
        ids, flags, expected = batch
        prediction = net(task, (ids, flags))
        spectra = prediction[:, :-1].reshape(-1, model.BANDS, model.SPEECH_FRAMES)
        ref = expected[:, :-1].reshape(spectra.shape)
        residual = spectra - ref
        detail = residual[:, :, 1:] - residual[:, :, :-1]
        return mx.mean(residual**2) + 0.65 * mx.mean(detail**2) + 0.5 * mx.mean((prediction[:, -1] - expected[:, -1])**2)
    x, y = batch
    prediction = net(task, x)
    if task == "cad":
        return nn.losses.cross_entropy(prediction.reshape(-1, plate.PAD + 1),
                                       y.reshape(-1), reduction="mean")
    return mx.mean(nn.losses.binary_cross_entropy(prediction, y, reduction="none") * (1 + 3 * y))


def make_batches(speech, cad_arrays, volumes, rng):
    selected = rng.integers(len(speech[0]), size=112)
    speech_batch = tuple(mx.array(array[selected]) for array in speech)
    selected = rng.integers(len(cad_arrays[0]), size=64)
    cad_batch = tuple(mx.array(array[selected]) for array in cad_arrays)
    selected = rng.integers(len(volumes), size=24)
    aug = []
    for volume in volumes[selected]:
        rotated = volume.transpose(rng.permutation(3))
        aug.append(rotated[..., ::-1] if rng.random() < 0.5 else rotated)
    grids = np.stack(aug)
    return speech_batch, cad_batch, (mx.array(shape.views(grids)), mx.array(grids.reshape(len(grids), -1), dtype=mx.float32))


class ShapeView:
    def __init__(self, network):
        self.network = network

    def __call__(self, x):
        return self.network("shape", x)


def evaluate(networks, held_speech, speech_rows, vocab, cad_cases, held_shape, out):
    shape_credits, shape_volumes = held_shape
    summary = {}
    cases = {task: [] for task in model.TASKS}
    for name, bundle in networks.items():
        speech_net, cad_net, shape_net = bundle
        speech_errors, duration_errors = [], []
        for start in range(0, len(held_speech[0]), 128):
            ids, flags, y = (array[start:start + 128] for array in held_speech)
            pred = np.array(speech_net("speech", (mx.array(ids), mx.array(flags))))
            speech_errors.extend(np.mean((pred[:, :-1] - y[:, :-1])**2, axis=1))
            duration_errors.extend(abs(np.exp(np.clip(pred[:, -1], -3, 1)) - np.exp(y[:, -1].astype(float))))
        summary[name] = dict(speech=dict(
            words=len(speech_errors), spectrum_rmse=float(np.sqrt(np.mean(speech_errors))),
            word_duration_mae=float(np.mean(duration_errors)),
        ))
        speech_dir = out / name
        speech_dir.mkdir()
        for row in speech_rows:
            model.speech_preview(speech_net, row["text"], row["voice"], vocab, speech_dir / (row["id"] + ".wav"))

        layout_results = []
        for case in cad_cases:
            blueprint = case["blueprint"]
            source = cad.symbolic_layout(case["teacher"])
            logits = np.array(cad_net("cad", mx.array(plate.encode(blueprint)[None]))).reshape(plate.MAX_LENGTH, plate.PAD + 1)
            direct = list(map(int, logits.argmax(axis=-1)))
            if plate.PAD in direct:
                direct = direct[:direct.index(plate.PAD)]
            direct_ok = cad.symbolic_layout(direct) == source
            program, calls, attempts, charged = model.cad_program(cad_net, blueprint, budget=20000)
            outcomes = [] if program is None else plate.evaluation(
                lambda w, d: cad.locations(cad.symbolic_layout(program), w, d), source
            )
            succeeded = plate.passed(outcomes)
            layout_results.append(dict(seed=case["seed"], index=case["index"], program=program, calls=calls,
                                       attempts=attempts, charged=charged, passed=succeeded, direct=direct_ok, sizes=outcomes))
            if succeeded and name == "unified" and not (out / "shared-plate.json").exists():
                (out / "shared-plate.json").write_text(json.dumps(dict(instructions=[cad.NAMES[op] for op in program]), indent=2))
                (out / "shared-blueprint.json").write_text(json.dumps(blueprint))
                w, d, t = plate.RESIZED[0]
                cad.build(cad.locations(cad.symbolic_layout(program), w, d), w, d, t).export(out / "shared-plate.glb")
        summary[name]["cad"] = dict(tasks=len(layout_results), passed=sum(row["passed"] for row in layout_results),
                                    direct=sum(row["direct"] for row in layout_results),
                                    search_candidates=sum(row["attempts"] for row in layout_results))
        cases["cad"].append(dict(arm=name, results=layout_results))

        mesh_results = shape.score(ShapeView(shape_net), list(zip(shape_credits, shape_volumes, strict=True)),
                                   speech_dir if name == "unified" else None)
        summary[name]["shape"] = dict(objects=len(mesh_results), **{key: float(np.mean([row[key] for row in mesh_results]))
            for key in ("learned_hidden_iou", "mirror_hidden_iou", "extrusion_hidden_iou", "bce")})
        cases["shape"].append(dict(arm=name, results=mesh_results))
        if name == "unified":
            np.save(out / "shared-depth.npy", shape.views(shape_volumes[:1])[0].reshape(shape.GRID, shape.GRID))
    for task in ("cad", "shape"):
        (out / f"{task}-evaluation.json").write_text(json.dumps(cases[task], indent=2))
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    return summary


def parameter_count(network):
    from mlx.utils import tree_flatten
    return sum(value.size for _, value in tree_flatten(network.parameters()))


def run(data_path, steps, root):
    root.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="joint-", dir=root))
    print("Run directory", out, flush=True)
    (out / "protocol.json").write_text(json.dumps(dict(
        seed=SEED, steps_per_task=steps, twin_controls="Identical task batches, same adapter/head and core capacity per task",
        model="Three residual blocks share all core weights; linear input/output adapters and speech word embeddings",
        shape_train=str(data_path), shape_holdout=str(SHAPE_EVAL), cad_holdout=str(CAD_ROOT),
        speech_holdout="Known-word sentences, non-training entries in the 6000-sentence archive",
        cad_candidate_budget=20000, speech_training_size=6000, speech_inference="log magnitudes and durations + fixed Griffin-Lim",
        loss_weights=[1, 0.55, 1], learning_rate=0.0008,
    ), indent=2))
    speech, held_speech, vocab, speech_rows, sentence_count = speech_data(SPEECH_ROOT, data_path / "speech-heldout")
    print("Speech sentences", sentence_count, "train words", len(speech[0]), "test sentences", len(speech_rows), flush=True)
    cad_arrays, cad_cases = cad_data(CAD_ROOT, 5200)
    with np.load(data_path / "shape-train.npz", allow_pickle=False) as stored:
        packed = stored["packed"]
    volumes = np.unpackbits(packed, axis=1, count=shape.GRID**3).astype(bool).reshape((-1,) + (shape.GRID,) * 3)
    with np.load(SHAPE_EVAL / "holdout.npz", allow_pickle=False) as stored:
        held_shape = (json.loads((SHAPE_EVAL / "holdout-credits.json").read_text()), stored["voxels"])
    shape_credits = json.loads((data_path / "shape-train-credits.json").read_text())
    assert len(shape_credits) == len(volumes)
    assert not ({row["voxel_sha256"] for row in shape_credits} & {r["voxel_sha256"] for r in held_shape[0]})
    shutil.copyfile(data_path / "shape-train-credits.json", out / "shape-train-credits.json")
    (out / "vocabulary.json").write_text(json.dumps(vocab))
    (out / "speech-test.json").write_text(json.dumps(speech_rows, indent=2))
    rng = np.random.default_rng(SEED)
    mx.random.seed(SEED)
    joint = model.Unified(len(vocab))
    specialists = [model.Unified(len(vocab), (task,)) for task in model.TASKS]
    from mlx.utils import tree_flatten, tree_unflatten
    initialized = dict(tree_flatten(joint.parameters()))
    for net in specialists:
        net.update(tree_unflatten([(key, initialized[key]) for key, _ in tree_flatten(net.parameters())]))
    params = dict(unified=parameter_count(joint), specialists={task: parameter_count(net) for task, net in zip(model.TASKS, specialists)},
                  shared_core=parameter_count(joint.core))
    (out / "parameters.json").write_text(json.dumps(params, indent=2))
    print("CAD", len(cad_arrays[0]), "shape", len(volumes), "parameters", params, flush=True)
    def objective(net, a, b, c):
        return losses(net, "speech", a) + .55 * losses(net, "cad", b) + losses(net, "shape", c)
    def single(task):
        return lambda net, batch: losses(net, task, batch)

    combined_grad = nn.value_and_grad(joint, objective)
    separate_grads = [nn.value_and_grad(net, single(task)) for task, net in zip(model.TASKS, specialists)]
    combined_opt = optim.Adam(.0008)
    optimizers = [optim.Adam(.0008) for _ in specialists]
    for step in range(steps):
        batches = make_batches(speech, cad_arrays, volumes, rng)
        value, grad = combined_grad(joint, *batches)
        combined_opt.update(joint, grad)
        mx.eval(joint.parameters(), combined_opt.state, value)
        current = []
        for grad_fn, optimizer, network, batch in zip(separate_grads, optimizers, specialists, batches):
            val, grads = grad_fn(network, batch)
            optimizer.update(network, grads)
            mx.eval(network.parameters(), optimizer.state, val)
            current.append(round(val.item(), 4))
        if step == steps // 2:
            combined_opt.learning_rate = .0004
            for opt in optimizers:
                opt.learning_rate = .0004
        if (step + 1) % 200 == 0 or step + 1 == steps:
            joint.save_weights(str(out / "unified.safetensors"))
            print(step + 1, "joint", round(value.item(), 4), "specialists", current, flush=True)
    summary = evaluate({"unified": (joint,) * 3, "specialists": specialists}, held_speech,
                       speech_rows, vocab, cad_cases, held_shape, out)
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shape_data", type=Path)
    parser.add_argument("--steps", type=int, default=1500)
    parser.add_argument("--output", type=Path, default=ROOT / "unified-model")
    args = parser.parse_args()
    if args.steps <= 0:
        parser.error("--steps must be positive")
    run(args.shape_data, args.steps, args.output)
