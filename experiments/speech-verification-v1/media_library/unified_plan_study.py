"""Generate typed CAD layouts and resolve uncertainty with verified questions."""
from collections import Counter
import itertools
import json
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import numpy as np

from . import mounting_clarify as clarify
from . import mounting_plate as cad
from . import mounting_single_view as single
from . import mounting_study as plate
from . import unified_v2 as v2

SEED = 836995
OFFSET = v2.PLAN_RANGE // 2
AXES = list(itertools.product(range(3), (0, 1)))


def labels(layout):
    values = [number + OFFSET for _, rx, ry, _, _ in layout for number in (rx, ry)]
    return np.asarray(values, dtype=np.int32)


def layout_data():
    blocked = set()
    root = Path("artifacts/mounting-study")
    for archive in ("mounting-xscc4hqt", "single-view-gsg_x8io"):
        for row in json.loads((root / archive / "results.json").read_text()):
            blocked.add(cad.symbolic_layout(row["teacher"]))
    rng = np.random.default_rng(SEED)
    train_x, train_y, tests = [], [], []
    tested_nominals = set()
    while len(tests) < 96 or len(train_x) < 6800:
        length = int(rng.integers(6, plate.MAX_LENGTH + 1))
        program = rng.integers(len(cad.MOVES), size=length)
        program[[*rng.choice(length - 1, 2, replace=False), length - 1]] = rng.integers(
            len(cad.MOVES), plate.PAD, size=3)
        cut = cad.symbolic_layout(tuple(map(int, program)))
        if cut in blocked or not all(cad.machining_clearance(cad.locations(cut, w, d), w, d)
                                     for w, d, _ in single.SIZES):
            continue
        visible = single.measure(cut)
        nominal = tuple(map(tuple, visible))
        if len(tests) < 96:
            if nominal in tested_nominals:
                continue
            # The evaluation includes mixed fixed/scaling designs whose original view is ambiguous.
            if not any(any(row[1:3]) for row in cut) or not any(any(row[3:]) for row in cut):
                continue
            if len(hypotheses(visible)) <= 1:
                continue
            tested_nominals.add(nominal)
            tests.append(dict(visible=visible, layout=clarify.order_by_shown(cut)))
        else:
            if nominal in tested_nominals:
                continue
            train_x.append(plate.encode(visible))
            train_y.append(labels(clarify.order_by_shown(cut)))
        blocked.add(cut)
    return np.stack(train_x), np.stack(train_y), tests


def hypotheses(visible):
    # The motif argument is part of the prior benchmark API. Here weights come from the plan head.
    return list(clarify.layouts(visible, (cad.DRILL, 0, cad.SLOT_Y)))


def mask_answers(values, recorded):
    return np.concatenate([recorded.astype(np.float32), np.where(recorded, (values - OFFSET) / OFFSET, 0)], axis=-1)


def choose(network, visible, candidates, recorded, policy):
    if policy in ("fixed", "entropy"):
        weights = np.ones(len(candidates))
    else:
        values = np.stack([labels(layout) for layout in candidates])
        count = len(values)
        known = np.broadcast_to([axis in recorded for axis in AXES], values.shape)
        inputs = np.broadcast_to(plate.encode(visible), (count, plate.MEASUREMENTS * 5))
        logits = network.plan_logits(mx.array(inputs), mx.array(mask_answers(values, known)), mx.array(values),
                                     condition=policy == "state_conditioned")
        distribution = np.array(nn.log_softmax(logits, axis=-1))
        selected = np.take_along_axis(distribution, values[..., None], axis=-1)[..., 0]
        log_likelihood = np.sum(np.where(known, 0, selected), axis=1)
        weights = np.exp(log_likelihood - np.max(log_likelihood)) + 1e-8
    best, entropy = None, -1.0
    for index, axis in AXES:
        if (index, axis) in recorded:
            continue
        buckets = Counter()
        for candidate, weight in zip(candidates, weights):
            buckets[clarify.diagnostic_answer(candidate[index], axis)] += float(weight)
        if len(buckets) <= 1:
            continue
        if policy == "fixed":
            return (index, axis), sorted(buckets)
        proportions = np.array(list(buckets.values())) / sum(buckets.values())
        score = float(-np.sum(proportions * np.log2(proportions)))
        if score > entropy:
            best, entropy = ((index, axis), sorted(buckets)), score
    if best is None:
        raise RuntimeError("No question can distinguish the remaining candidates")
    return best


def resolve(network, visible, candidates, policy, answer):
    recorded = {}
    for _ in AXES:
        if len(candidates) == 1:
            break
        (cut, axis), possible = choose(network, visible, candidates, recorded, policy)
        response = answer(cut, axis, possible)
        if response not in possible:
            raise ValueError("Answer inconsistent with earlier constraints")
        recorded[cut, axis] = response
        candidates = [layout for layout in candidates if clarify.diagnostic_answer(layout[cut], axis) == response]
    if len(candidates) != 1:
        raise RuntimeError("The current information has not identified a single feature plan")
    return candidates[0], recorded


def evaluate(network, independent, tests, out):
    results = []
    for i, test in enumerate(tests):
        visible, target = test["visible"], test["layout"]
        candidates = hypotheses(visible)
        if target not in candidates:
            raise RuntimeError("Reference is missing from CAD candidates")

        def answer(cut, axis, _):
            return clarify.diagnostic_answer(target[cut], axis)

        outcomes = {}
        for policy in ("fixed", "entropy", "independent", "state_conditioned"):
            layout, measured = resolve(independent if policy == "independent" else network,
                                       visible, candidates, policy, answer)
            assert layout == target
            program = clarify.compile_layout(layout)
            mesh = plate.evaluation(lambda w, d: cad.locations(cad.symbolic_layout(program), w, d),
                                    target, single.SIZES)
            outcomes[policy] = dict(questions=len(measured), verified=plate.passed(mesh),
                                    history=[[i, axis, measurement] for (i, axis), measurement in measured.items()])
            if i == 0 and policy == "state_conditioned":
                (out / "cad-drawing.json").write_text(json.dumps(visible, indent=2))
                (out / "cad-dialogue.json").write_text(json.dumps(outcomes[policy], indent=2))
                (out / "cad-program.json").write_text(json.dumps(dict(instructions=[cad.NAMES[op] for op in program])))
                w, d, t = plate.RESIZED[0]
                cad.build(cad.locations(target, w, d), w, d, t).export(out / "cad-resized.glb")
        results.append(dict(index=i, candidates=len(candidates), outcomes=outcomes))
    (out / "cad-evaluation.json").write_text(json.dumps(results, indent=2))
    return {policy: dict(verified=sum(r["outcomes"][policy]["verified"] for r in results),
                         mean_questions=float(np.mean([r["outcomes"][policy]["questions"] for r in results])),
                         within_four=sum(r["outcomes"][policy]["questions"] <= 4 and r["outcomes"][policy]["verified"]
                                         for r in results))
            for policy in results[0]["outcomes"]}


def interactive(network, drawing, output):
    visible = sorted(json.loads(drawing.read_text()))
    if len(visible) != 3 or any(len(row) != 5 for row in visible):
        raise ValueError("Supply three cut rows on a 48 mm drawing")
    for i, (tool, x, y, x2, y2) in enumerate(visible, start=1):
        if (x, y) != (x2, y2) or tool not in (cad.DRILL, cad.SLOT_X, cad.SLOT_Y) or x % 6 or y % 6:
            raise ValueError("Expected three cut rows on a 48 mm drawing with 6 mm spacing")
        print(f"Cut {i}  {cad.NAMES[tool]} at ({x:g}, {y:g}) mm")
    candidates = hypotheses(visible)
    if not candidates:
        raise ValueError("No compatible feature plans in the supported machining language")

    def answer(cut, axis, options):
        choices = ", ".join(str(v) for v in options)
        while True:
            raw = input(f"On a 64 mm plate, cut {cut+1} distance from the {('left','bottom')[axis]} edge "
                        f"in mm ({choices})? ")
            try:
                value = float(raw)
            except ValueError:
                continue
            if value in options:
                return value
            print("That value is inconsistent with the candidate plans.")

    layout, asked = resolve(network, visible, candidates, "state_conditioned", answer)
    program = clarify.compile_layout(layout)
    output.write_text(json.dumps(dict(instructions=[cad.NAMES[op] for op in program],
                                      layout=layout, questions=len(asked)), indent=2))
