"""Continue a shared checkpoint with sampled outputs and reference-based rewards."""
import argparse
import json
from pathlib import Path
import tempfile

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np

from . import mounting_plate as cad
from . import mounting_study as plate
from . import streamed_shapes as shape
from . import unified_core as model
from . import unified_training as study

SEED = 862041
CAD_GROUP = 24
SHAPE_GROUP = 6
SPEECH_GROUP = 8
SHAPE_TEMP = 0.65
TIME_BLOCK = 6
FREQ_EDGES = np.linspace(0, model.BANDS, 10, dtype=int)


def advantages(reward, floor):
    centered = reward - mx.mean(reward, axis=1, keepdims=True)
    return centered / mx.maximum(mx.sqrt(mx.mean(centered**2, axis=1, keepdims=True)), floor)


def packed_layout(commands):
    # Execute movements in the same integer coordinate registers as the CAD kernel.
    moves = np.asarray((*cad.MOVES, *((0, 0, 0, 0),) * (plate.PAD + 1 - len(cad.MOVES))))
    live = np.cumprod(commands != plate.PAD, axis=-1, dtype=bool)
    coords = np.cumsum(moves[commands] * live[..., None], axis=-2)
    cuts = live & (commands >= len(cad.MOVES))
    return np.concatenate((commands[..., None], coords), axis=-1), cuts


def cad_reward(commands, reference):
    candidate, proposed = packed_layout(commands)
    expected, required = packed_layout(reference)
    same = (candidate[:, :, :, None, :] == expected[:, None, None, :, :]).all(axis=-1)
    matches = (same & proposed[..., None] & required[:, None, None, :]).any(axis=2).sum(axis=-1)
    count = proposed.sum(axis=-1)
    gold = required.sum(axis=-1)[:, None]
    exact = (matches == gold) & (count == gold)
    f1 = 2 * matches / np.maximum(count + gold, 1)
    return exact + 0.35 * f1, exact


def sample_cad(net, batch):
    x, reference = batch
    logits = net("cad", x).reshape(-1, plate.MAX_LENGTH, plate.PAD + 1)
    actions = mx.random.categorical(logits[:, None], axis=-1, shape=(len(x), CAD_GROUP, plate.MAX_LENGTH))
    sample = np.asarray(actions)
    reward, exact = cad_reward(sample, np.asarray(reference))
    active = np.cumprod(np.roll(sample != plate.PAD, 1, axis=-1) | (np.arange(plate.MAX_LENGTH) == 0),
                        axis=-1, dtype=bool)
    return (actions, mx.array(active), advantages(mx.array(reward, dtype=mx.float32), .06)), float(exact.mean())


def sample_shape(net, batch):
    depth, occupancy = batch
    grid = mx.arange(shape.GRID)[None, None, :]
    raster = depth.reshape(len(depth), -1, 1)
    # Evaluate only the unknown voxels behind the measured front surface.
    mask = ((raster > 0) & (grid > mx.round(shape.GRID * (1 - raster)))).reshape(len(depth), -1)
    truth = occupancy.astype(mx.bool_) & mask
    logits = net("shape", depth) / SHAPE_TEMP
    actions = mx.random.uniform(shape=(len(depth), SHAPE_GROUP, shape.GRID**3)) < mx.sigmoid(logits[:, None])
    predicted = actions & mask[:, None]
    intersection = mx.sum(predicted & truth[:, None], axis=-1)
    union = mx.sum(predicted | truth[:, None], axis=-1)
    score = intersection / mx.maximum(union, 1)
    return (actions, mask, advantages(score, .012)), mx.mean(score)


def pooled(speech):
    values = speech[:, :-1].reshape(-1, model.BANDS, model.SPEECH_FRAMES)
    frames = model.SPEECH_FRAMES // TIME_BLOCK
    bands = [mx.mean(values[:, start:stop].reshape(len(values), stop-start, frames, TIME_BLOCK),
                     axis=(1, 3)) for start, stop in zip(FREQ_EDGES[:-1], FREQ_EDGES[1:])]
    return mx.concatenate([*bands, speech[:, -1:]], axis=-1)


def sample_speech(net, batch):
    ids, flags, expected = batch
    mean = pooled(net("speech", (ids, flags)))
    target = pooled(expected)
    scale = mx.array([0.15] * (mean.shape[-1] - 1) + [0.19])
    half = mx.random.normal((len(mean), SPEECH_GROUP // 2, mean.shape[-1])) * scale
    proposals = mean[:, None] + mx.concatenate((half, -half), axis=1)
    # Check the proposed time/frequency averages and log duration against the aligned teacher.
    error = proposals - target[:, None]
    reward = -(mx.mean(error[:, :, :-1]**2, axis=-1) + .35 * error[:, :, -1]**2)
    return (proposals, scale, advantages(reward, .010)), mx.mean(reward)


def supervised(net, a, b, c):
    return study.losses(net, "speech", a) + .55 * study.losses(net, "cad", b) + study.losses(net, "shape", c)


def policy_objective(net, a, b, c, speech_rollout, cad_rollout, shape_rollout, anchor):
    speech_actions, scale, speech_adv = speech_rollout
    speech_pred = net("speech", (a[0], a[1]))
    errors = (pooled(speech_pred)[:, None] - speech_actions) / scale
    speech_log = -.5 * mx.mean(errors**2, axis=-1)
    cue, cad_active, cad_adv = cad_rollout
    cad_pred = net("cad", b[0]).reshape(-1, plate.MAX_LENGTH, plate.PAD + 1)
    cad_logits = nn.log_softmax(cad_pred, axis=-1)
    chosen = mx.take_along_axis(cad_logits[:, None], cue[..., None], axis=-1)[..., 0]
    cad_log = mx.sum(chosen * cad_active, axis=-1) / mx.maximum(mx.sum(cad_active, axis=-1), 1)
    voxels, mask, shape_adv = shape_rollout
    shape_pred = net("shape", c[0])
    logits = shape_pred[:, None] / SHAPE_TEMP
    log_prob = mx.where(voxels, -nn.softplus(-logits), -nn.softplus(logits))
    shape_log = mx.sum(log_prob * mask[:, None], axis=-1) / mx.maximum(mx.sum(mask, axis=-1, keepdims=True), 1)
    policy = -(mx.mean(speech_adv * speech_log) + mx.mean(cad_adv * cad_log) + mx.mean(shape_adv * shape_log))

    # A modest replay term protects fine detail and rare targets under noisy task rewards.
    speech_ref = a[-1]
    residual = (speech_pred[:, :-1] - speech_ref[:, :-1]).reshape(-1, model.BANDS, model.SPEECH_FRAMES)
    temporal = residual[..., 1:] - residual[..., :-1]
    speech_replay = (mx.mean(residual**2) + .65 * mx.mean(temporal**2)
                     + .5 * mx.mean((speech_pred[:, -1] - speech_ref[:, -1])**2))
    cad_replay = nn.losses.cross_entropy(cad_pred.reshape(-1, plate.PAD + 1),
                                         b[1].reshape(-1), reduction="mean")
    shape_replay = mx.mean(nn.losses.binary_cross_entropy(shape_pred, c[1], reduction="none") * (1 + 3*c[1]))
    return policy + anchor * (speech_replay + .55 * cad_replay + shape_replay)


def three_cut_examples(count, cases):
    rng = np.random.default_rng(SEED + 413)
    blocked = {plate.fingerprint(cad.symbolic_layout(case["teacher"])) for case in cases}
    inputs, targets = [], []
    while len(inputs) < count:
        length = int(rng.integers(6, plate.MAX_LENGTH + 1))
        program = rng.integers(len(cad.MOVES), size=length)
        emit = rng.choice(length - 1, 2, replace=False)
        program[[*emit, length - 1]] = rng.integers(len(cad.MOVES), plate.PAD, size=3)
        layout = cad.symbolic_layout(program)
        if not plate.valid(layout):
            continue
        signature = plate.fingerprint(layout)
        if signature in blocked:
            continue
        blocked.add(signature)
        inputs.append(plate.encode(plate.paired_blueprint(layout)))
        targets.append(np.pad(program, (0, plate.MAX_LENGTH - len(program)), constant_values=plate.PAD))
    return np.stack(inputs), np.stack(targets)


def run(checkpoint, data, steps, anchor, three_cut=False):
    parent = checkpoint.parent
    root = parent.parent
    out = Path(tempfile.mkdtemp(prefix="rlvr-", dir=root))
    print("Run directory", out, flush=True)
    (out / "protocol.json").write_text(json.dumps(dict(
        seed=SEED, updates=steps, initial_checkpoint=str(checkpoint),
        cad_curriculum="three cuts, held-out layouts excluded" if three_cut else "original mixed cut counts",
        comparison="Same starting weights, same batches and optimizer schedule; fixed final checkpoint",
        policy="On-policy sampled outputs with per-input normalized rewards; supervised replay anchor",
        cad="Terminal reward checks the symbolic layout in all coordinate registers, plus cut-set F1",
        shape="Hidden-surface intersection over union of sampled occupancy against training reference",
        speech="Acoustic proxy. Squared error of sampled time/frequency averages and log word duration",
        rollouts_per_input=dict(cad=CAD_GROUP, shape=SHAPE_GROUP, speech=SPEECH_GROUP), replay_anchor=anchor,
        learning_rate=0.00015, step_decay_fraction=.6,
        heldout="Original CAD, speech, and object evaluation untouched by continuation",
    ), indent=2))
    speech, test_words, vocab, speech_rows, _ = study.speech_data(study.SPEECH_ROOT, data / "speech-heldout")
    if vocab != json.loads((parent / "vocabulary.json").read_text()):
        raise ValueError("Training vocabulary differs from the checkpoint")
    cad_arrays, cad_cases = study.cad_data(study.CAD_ROOT, 5200)
    if three_cut:
        cad_arrays = three_cut_examples(5200, cad_cases)
    with np.load(data / "shape-train.npz", allow_pickle=False) as archive:
        volumes = np.unpackbits(archive["packed"], axis=1, count=shape.GRID**3).astype(bool).reshape(
            (-1,) + (shape.GRID,) * 3)
    with np.load(study.SHAPE_EVAL / "holdout.npz", allow_pickle=False) as archive:
        held_shape = (json.loads((study.SHAPE_EVAL / "holdout-credits.json").read_text()), archive["voxels"])
    credits = json.loads((data / "shape-train-credits.json").read_text())
    assert len(credits) == len(volumes)
    assert {r["voxel_sha256"] for r in credits}.isdisjoint(r["voxel_sha256"] for r in held_shape[0])
    (out / "speech-test.json").write_text(json.dumps(speech_rows, indent=2))
    (out / "vocabulary.json").write_text(json.dumps(vocab))
    mx.random.seed(SEED)
    rng = np.random.default_rng(SEED)
    reward_net = model.Unified(len(vocab))
    control = model.Unified(len(vocab))
    for network in (reward_net, control):
        network.load_weights(str(checkpoint))
    grad_reward = nn.value_and_grad(reward_net, policy_objective)
    grad_control = nn.value_and_grad(control, supervised)
    reward_opt, control_opt = optim.Adam(.00015), optim.Adam(.00015)
    trace = []
    for i in range(steps):
        batches = study.make_batches(speech, cad_arrays, volumes, rng)
        word, word_score = sample_speech(reward_net, batches[0])
        layout, exact = sample_cad(reward_net, batches[1])
        geometry, shape_score = sample_shape(reward_net, batches[2])
        # Evaluating the sampled buffers before differentiation freezes the sampled action/reward.
        mx.eval(word, layout, geometry)
        value, gradients = grad_reward(reward_net, *batches, word, layout, geometry, anchor)
        reward_opt.update(reward_net, gradients)
        mx.eval(reward_net.parameters(), reward_opt.state, value)
        ref_value, gradients = grad_control(control, *batches)
        control_opt.update(control, gradients)
        mx.eval(control.parameters(), control_opt.state, ref_value)
        trace.append((exact, shape_score.item(), word_score.item()))
        if i + 1 == int(steps * .6):
            reward_opt.learning_rate = .000075
            control_opt.learning_rate = .000075
        if (i + 1) % 250 == 0 or i + 1 == steps:
            metrics = np.mean(trace[-250:], axis=0)
            row = dict(step=i+1, sampled_cad_exact=float(metrics[0]), sampled_shape_iou=float(metrics[1]),
                       sampled_speech_reward=float(metrics[2]), supervised_loss=float(ref_value.item()))
            with (out / "training.jsonl").open("a") as log:
                log.write(json.dumps(row) + "\n")
            reward_net.save_weights(str(out / "unified.safetensors"))
            control.save_weights(str(out / "longer-supervised.safetensors"))
            print(row, flush=True)
    summary = study.evaluate({"unified": (reward_net,)*3, "longer-supervised": (control,)*3},
                             test_words, speech_rows, vocab, cad_cases, held_shape, out)
    print(summary, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("data", type=Path)
    parser.add_argument("--steps", type=int, default=3500)
    parser.add_argument("--replay", type=float, default=.35)
    parser.add_argument("--three-cut", action="store_true")
    args = parser.parse_args()
    if args.steps < 1 or args.replay < 0:
        parser.error("steps must be positive and replay nonnegative")
    run(args.checkpoint, args.data, args.steps, args.replay, args.three_cut)
