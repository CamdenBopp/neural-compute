"""Measure reuse of CAD routines under matched search limits and verify exported meshes."""
import argparse
from collections import deque
import io
import itertools
import json
from pathlib import Path
import tempfile

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np
from PIL import Image, ImageDraw

from . import mounting_plate as cad
from .invent_routines import mine

SHOWN = ((80, 72, 4), (96, 88, 4))
RESIZED = ((110, 96, 6), (91, 101, 5))
SIZES = SHOWN + RESIZED
SEEDS = (1729, 3709, 7919)
MOTIFS = ((cad.DRILL, 0, cad.SLOT_Y), (cad.SLOT_X, 6, cad.DRILL),
          (cad.SLOT_Y, 2, cad.SLOT_X))
PAD = len(cad.NAMES)
MAX_LENGTH = 8
CAP = 5000
FUEL = 6500
MEASUREMENTS = 4


def fingerprint(layout):
    return tuple(tuple(cad.locations(layout, w, d)) for w, d, _ in SHOWN)


def paired_blueprint(layout):
    # Corresponding IDs connect the same feature across the two drawings.
    return [[one[0], one[1], one[2], two[1], two[2]]
            for feature in layout
            for one, two in [tuple(cad.locations([feature], w, d)[0] for w, d, _ in SHOWN)]]


def valid(layout):
    return bool(layout) and all(cad.machining_clearance(cad.locations(layout, w, d), w, d) for w, d, _ in SIZES)


def corpora(motif, rng):
    moves = tuple(range(len(cad.MOVES)))
    emit = tuple(range(len(moves), PAD))
    paths = [(i,) for i in moves] + list(itertools.product(moves, repeat=2))
    tails = [path + (tool,) for path in paths for tool in emit]
    # Teach a motif with a wrapper on one side and test it with wrappers on both sides.
    support_pool = [path + motif for path in paths] + [motif + tail for tail in tails]
    test_pool = [path + motif + tail for path, tail in itertools.product(paths, tails)]
    used = set()

    def choose(pool, count):
        selected = []
        for index in rng.permutation(len(pool)):
            program = pool[index]
            layout = cad.symbolic_layout(program)
            if fingerprint(layout) in used or not valid(layout):
                continue
            used.add(fingerprint(layout))
            selected.append(program)
            if len(selected) == count:
                return selected
        raise RuntimeError(f"Only found {len(selected)} of {count} valid designs")

    return choose(support_pool, 36), choose(test_pool, 24), used


def encode(blueprint):
    output = np.zeros((MEASUREMENTS, 5), dtype=np.float32)
    for i, feature in enumerate(blueprint):
        kind, *coords = feature
        output[i] = [kind - len(cad.MOVES) + 1, *(v / 50 - 1 for v in coords)]
    return output.ravel()


def train(rng, motif, excluded, measure=paired_blueprint):
    examples, labels = [], []
    while len(examples) < 1600:
        program = tuple(map(int, rng.integers(PAD, size=rng.integers(3, MAX_LENGTH + 1))))
        if any(program[i:i+len(motif)] == motif for i in range(len(program) - len(motif) + 1)):
            continue
        if program[-1] < len(cad.MOVES):
            continue
        layout = cad.symbolic_layout(program)
        if len(layout) > MEASUREMENTS or not valid(layout) or fingerprint(layout) in excluded:
            continue
        examples.append(encode(measure(layout)))
        labels.append(list(program) + [PAD] * (MAX_LENGTH - len(program)))
    net = nn.Sequential(nn.Linear(MEASUREMENTS * 5, 96), nn.Tanh(),
                        nn.Linear(96, MAX_LENGTH * (PAD + 1)))
    x, y = mx.array(np.array(examples)), mx.array(labels)
    optimizer = optim.Adam(0.003)

    def loss(model, features, expected):
        return nn.losses.cross_entropy(model(features).reshape(-1, PAD + 1), expected.reshape(-1), reduction="mean")

    gradient = nn.value_and_grad(net, loss)
    for _ in range(14):
        for batch in np.array_split(rng.permutation(len(labels)), 25):
            index = mx.array(batch)
            _, grads = gradient(net, x[index], y[index])
            optimizer.update(net, grads)
            mx.eval(net.parameters(), optimizer.state)
    return net


def search(blueprint, scores, library=(), cap=CAP, fuel=FUEL, measure=paired_blueprint):
    expected = {tuple(point): 1 << index for index, point in enumerate(blueprint)}
    complete = (1 << len(blueprint)) - 1
    vocab = tuple((op,) for op in range(PAD)) + tuple(library)
    ordered = []
    for i in range(MAX_LENGTH):
        options = [word for word in vocab if i + len(word) <= MAX_LENGTH]
        ordered.append(sorted(options, key=lambda word: -np.mean([scores[i+j, op] for j, op in enumerate(word)])))
    queue = deque([(cad.ORIGIN, 0, (), ())])
    best = {(cad.ORIGIN, 0): 0}
    attempts = charged = 0
    feature_bits = {}
    while queue:
        cursor, mask, program, calls = queue.popleft()
        for word in ordered[len(program)]:
            if attempts == cap or charged + len(word) > fuel:
                return None, (), attempts, charged
            attempts += 1
            charged += len(word)
            end, found = cursor, mask
            for op in word:
                if op < len(cad.MOVES):
                    end = cad.move(end, op)
                    continue
                feature = (op, *end)
                if feature not in feature_bits:
                    feature_bits[feature] = expected.get(tuple(measure([feature])[0]), 0)
                bit = feature_bits[feature]
                if not bit or found & bit:
                    break
                found |= bit
            else:
                expanded = program + word
                route = calls + (word,)
                if found == complete:
                    return expanded, route, attempts, charged
                # At least one emission per missing feature must still fit.
                if len(expanded) + len(blueprint) - found.bit_count() <= MAX_LENGTH:
                    key = (end, found)
                    if len(expanded) < best.get(key, MAX_LENGTH + 1):
                        best[key] = len(expanded)
                        queue.append((end, found, expanded, route))
    return None, (), attempts, charged


def scores(net, blueprint):
    logits = net(mx.array(encode(blueprint))).reshape(MAX_LENGTH, PAD + 1)
    return np.asarray(nn.log_softmax(logits, axis=-1))


def evaluation(design, source, sizes=SIZES):
    outcomes = []
    for width, depth, thickness in sizes:
        holes = design(width, depth)
        blueprint = cad.locations(source, width, depth)
        if not cad.machining_clearance(holes, width, depth):
            outcomes.append(dict(size=[width, depth, thickness], checks={"build_clearance": False}))
            continue
        mesh = cad.build(holes, width, depth, thickness)
        stl = cad.trimesh.load(io.BytesIO(mesh.export(file_type="stl")), file_type="stl")
        checks = cad.verify(stl, blueprint, width, depth, thickness)
        checks["feature_alignment"] = bool(np.allclose(holes, blueprint, rtol=0, atol=1e-7))
        outcomes.append(dict(size=[width, depth, thickness], checks=checks))
    return outcomes


def direct_fit(blueprint, width, depth):
    w0, d0, _ = SHOWN[0]
    w1, d1, _ = SHOWN[1]
    return sorted((kind, x0 + (x1 - x0) * (width - w0) / (w1 - w0),
                   y0 + (y1 - y0) * (depth - d0) / (d1 - d0))
                  for kind, x0, y0, x1, y1 in blueprint)


def passed(outcomes):
    return bool(outcomes) and all(all(row["checks"].values()) for row in outcomes)


def save_example(directory, seed, task_id, program, calls):
    record = {"seed": seed, "task": task_id, "instructions": [cad.NAMES[op] for op in program],
              "calls": [[cad.NAMES[op] for op in word] for word in calls]}
    (directory / f"plate-{seed}.json").write_text(json.dumps(record, indent=2))
    for label, size in (("original", SHOWN[0]), ("resized", RESIZED[0])):
        width, depth, thickness = size
        holes = cad.locations(cad.symbolic_layout(program), width, depth)
        mesh = cad.build(holes, width, depth, thickness)
        mesh.visual.face_colors = [89, 144, 196, 255]
        for extension in ("stl", "glb"):
            mesh.export(directory / f"plate-{seed}-{label}.{extension}")


def overview(directory):
    examples = sorted(directory.glob("plate-*.json"))
    if not examples:
        return
    image = Image.new("RGB", (820, 220 * len(examples) + 45), "#eef2f6")
    draw = ImageDraw.Draw(image)
    draw.text((32, 15), "Mounting plates  |  original and resized  |  top view", fill="#172c43")
    for i, file in enumerate(examples):
        record = json.loads(file.read_text())
        layout = cad.symbolic_layout([cad.NAMES.index(name) for name in record["instructions"]])
        for column, size in enumerate((SHOWN[0], RESIZED[0])):
            width, depth, thickness = size
            offset = np.array([32 + 400 * column, 64 + 220 * i])
            draw.text(tuple(offset - [0, 16]), f"{record['seed']}   {width} x {depth} x {thickness} mm",
                      fill="#172c43")
            draw.rectangle([tuple(offset), tuple(offset + 1.65 * np.array([width, depth]))],
                           fill="#5b83a8", outline="#172c43", width=2)
            for hole in cad.locations(layout, width, depth):
                draw.polygon([tuple(point) for point in offset + 1.65 * cad.contour(*hole)],
                             fill="#eef2f6", outline="#172c43")
    image.save(directory / "plate-overview.png")


def verifier_controls():
    width, depth, thickness = SHOWN[0]
    expected = [(cad.DRILL, 20, 24), (cad.SLOT_X, 44, 40)]
    cases = {
        "reference": (expected, thickness),
        "missing_drill": (expected[1:], thickness),
        "misaligned_drill": ([(cad.DRILL, 21, 24), expected[1]], thickness),
        "wrong_slot_orientation": ([expected[0], (cad.SLOT_Y, 44, 40)], thickness),
        "wrong_thickness": (expected, thickness + 1),
    }
    result = {}
    for name, (holes, height) in cases.items():
        mesh = cad.build(holes, width, depth, height)
        result[name] = cad.verify(mesh, expected, width, depth, thickness)
        assert all(result[name].values()) == (name == "reference"), (name, result[name])
    return result


def run(root):
    root.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="mounting-", dir=root))
    (output / "protocol.json").write_text(json.dumps(dict(
        seeds=SEEDS, motifs=MOTIFS, instructions=cad.NAMES, shown=SHOWN, blind_sizes=RESIZED,
        tasks_per_seed=24, lessons_per_seed=36, search_limit=CAP, primitive_limit=FUEL,
        expanded_instruction_limit=MAX_LENGTH,
        primary="Fraction of tasks whose exported mesh satisfies all four size specifications",
        controls="Primitive search, unrelated routine, uniform search, analytic affine fit. A larger primitive search budget is diagnostic.",
    ), indent=2))
    (output / "verifier-controls.json").write_text(json.dumps(verifier_controls(), indent=2))
    all_rows = []
    for seed, motif in zip(SEEDS, MOTIFS):
        rng = np.random.default_rng(seed)
        mx.random.seed(seed)
        support, tests, excluded = corpora(motif, rng)
        net = train(rng, motif, excluded)
        net.save_weights(str(output / f"predictor-{seed}.safetensors"))
        lesson_rows = []
        for teacher in support:
            layout = cad.symbolic_layout(teacher)
            blueprint = paired_blueprint(layout)
            program, _, _, _ = search(blueprint, scores(net, blueprint), cap=40000, fuel=40000)
            if program is not None and cad.symbolic_layout(program) == layout:
                lesson_rows.append(dict(blueprint=blueprint, program=program))
        library, savings = mine([row["program"] for row in lesson_rows])
        sham = (next(other for other in MOTIFS if other != motif),)
        (output / f"library-{seed}.json").write_text(json.dumps(dict(
            routines=library, savings=savings, lessons=lesson_rows,
            curriculum=[paired_blueprint(cad.symbolic_layout(program)) for program in support],
        )))
        example = False
        for index, teacher in enumerate(tests):
            layout = cad.symbolic_layout(teacher)
            blueprint = paired_blueprint(layout)
            prior = scores(net, blueprint)
            row = dict(seed=seed, index=index, blueprint=blueprint,
                       teacher=teacher, arms={})
            for name, ranking, routines, cap, fuel in (
                ("primitive", prior, (), CAP, FUEL),
                ("random_routine", prior, sham, CAP, FUEL),
                ("image_library", prior, library, CAP, FUEL),
                ("uniform_primitive", np.zeros_like(prior), (), CAP, FUEL),
                ("larger_budget", prior, (), 60000, 60000),
            ):
                program, calls, attempts, charged = search(blueprint, ranking, routines, cap, fuel)
                outcomes = [] if program is None else evaluation(
                    lambda w, d: cad.locations(cad.symbolic_layout(program), w, d), layout
                )
                success = passed(outcomes)
                row["arms"][name] = dict(program=program, calls=calls, attempts=attempts,
                                         charged=charged, sizes=outcomes, passed=success)
                if name == "image_library" and success and not example and any(len(call) > 1 for call in calls):
                    save_example(output, seed, index, program, calls)
                    example = True
            affine = evaluation(lambda w, d: direct_fit(blueprint, w, d), layout)
            row["arms"]["analytic_affine"] = dict(sizes=affine, passed=passed(affine))
            all_rows.append(row)
        (output / "results.json").write_text(json.dumps(all_rows))
        current = [row for row in all_rows if row["seed"] == seed]
        print(seed, len(lesson_rows), "learned routine", library, "teacher motif", motif,
              {arm: sum(row["arms"][arm]["passed"] for row in current) for arm in current[0]["arms"]},
              flush=True)
    overview(output)
    summary = {}
    for arm in all_rows[0]["arms"]:
        values = [row["arms"][arm] for row in all_rows]
        summary[arm] = dict(tasks=len(values), passed=sum(value["passed"] for value in values),
                            candidate_extensions=sum(value.get("attempts", 0) for value in values),
                            routine_calls=sum(value["passed"] and any(len(call) > 1 for call in value.get("calls", []))
                                              for value in values))
    (output / "summary.json").write_text(json.dumps(summary, indent=2))
    print(output, summary, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("artifacts/mounting-study"))
    run(parser.parse_args().output)
