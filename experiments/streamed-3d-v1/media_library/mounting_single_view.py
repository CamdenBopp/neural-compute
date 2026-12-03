"""Evaluate editable mounting plates when one drawing leaves resize rules ambiguous."""
import argparse
import itertools
import json
from pathlib import Path
import tempfile

import mlx.core as mx
import numpy as np

from . import mounting_plate as cad
from . import mounting_study as study

NOMINAL = (48, 48, 4)
SIZES = (NOMINAL, *study.RESIZED)


def measure(layout):
    return [[kind, x, y, x, y] for kind, x, y in cad.locations(layout, *NOMINAL[:2])]


def generate(motif, rng, excluded):
    moves = tuple(range(len(cad.MOVES)))
    emit = range(len(moves), study.PAD)
    paths = [(i,) for i in moves] + list(itertools.product(moves, repeat=2))
    pool = [(path + motif + exit_path + (tool,))
            for path, exit_path, tool in itertools.product(paths, paths, emit)]
    selected, visible = [], set()
    for index in rng.permutation(len(pool)):
        program = pool[index]
        layout = cad.symbolic_layout(program)
        key = tuple(map(tuple, measure(layout)))
        if study.fingerprint(layout) in excluded or key in visible:
            continue
        if not all(cad.machining_clearance(cad.locations(layout, w, d), w, d) for w, d, _ in SIZES):
            continue
        selected.append(program)
        visible.add(key)
        if len(selected) == 24:
            return selected
    raise RuntimeError(f"Only {len(selected)} viable distinct assemblies")


def direct(blueprint, width, depth, relative):
    if relative:
        return sorted((kind, x * width / NOMINAL[0], y * depth / NOMINAL[1])
                      for kind, x, y, _, _ in blueprint)
    return sorted((kind, x + (width - NOMINAL[0]) / 2, y + (depth - NOMINAL[1]) / 2)
                  for kind, x, y, _, _ in blueprint)


def outcome(design, reference):
    sizes = study.evaluation(design, reference, SIZES)
    return dict(sizes=sizes, passed=study.passed(sizes), nominal_passed=study.passed(sizes[:1]))


def run(archive):
    out = Path(tempfile.mkdtemp(prefix="single-view-", dir=archive.parent))
    (out / "protocol.json").write_text(json.dumps(dict(
        nominal=NOMINAL, withheld_sizes=study.RESIZED, seeds=study.SEEDS,
        task_count_per_seed=24, limits=[study.CAP, study.FUEL],
        library="Frozen from the independent paired-blueprint support lessons",
        ambiguity="At 48 mm, a 1/8-dimension move and a 6 mm move have identical footprints",
        outcome="First returned program must pass exported STL verification at nominal and both unseen sizes",
    ), indent=2))
    prior_rows = json.loads((archive / "results.json").read_text())
    rows = []
    for seed, motif in zip(study.SEEDS, study.MOTIFS):
        rng = np.random.default_rng([seed, 77431])
        mx.random.seed(seed)
        known = [row["teacher"] for row in prior_rows if row["seed"] == seed]
        record = json.loads((archive / f"library-{seed}.json").read_text())
        known.extend(lesson["program"] for lesson in record["lessons"])
        library = tuple(map(tuple, record["routines"]))
        sham = (next(other for other in study.MOTIFS if other != motif),)
        excluded = {study.fingerprint(cad.symbolic_layout(program)) for program in known}
        tests = generate(motif, rng, excluded)
        excluded.update(study.fingerprint(cad.symbolic_layout(program)) for program in tests)
        net = study.train(rng, motif, excluded, measure=measure)
        net.save_weights(str(out / f"predictor-{seed}.safetensors"))
        for index, teacher in enumerate(tests):
            reference = cad.symbolic_layout(teacher)
            blueprint = measure(reference)
            prior = study.scores(net, blueprint)
            uniform = np.zeros_like(prior)
            arms = {}
            for name, preference, routines, cap, fuel in (
                ("primitive", prior, (), study.CAP, study.FUEL),
                ("random_routine", prior, sham, study.CAP, study.FUEL),
                ("image_library", prior, library, study.CAP, study.FUEL),
                ("uniform_library", uniform, library, study.CAP, study.FUEL),
                ("larger_budget", prior, (), 60000, 60000),
            ):
                program, calls, attempts, charged = study.search(blueprint, preference, routines, cap, fuel, measure)
                geometry = (dict(sizes=[], passed=False, nominal_passed=False) if program is None else outcome(
                    lambda w, d: cad.locations(cad.symbolic_layout(program), w, d), reference
                ))
                arms[name] = dict(program=program, calls=calls, attempts=attempts, charged=charged, **geometry)
            for name, relative in (("fixed_offsets", False), ("proportional_offsets", True)):
                arms[name] = outcome(lambda w, d: direct(blueprint, w, d, relative), reference)
            rows.append(dict(seed=seed, index=index, blueprint=blueprint, teacher=teacher, arms=arms))
        (out / "results.json").write_text(json.dumps(rows))
        current = [row for row in rows if row["seed"] == seed]
        print(seed, {a: [sum(r["arms"][a][k] for r in current) for k in ("nominal_passed", "passed")]
                     for a in current[0]["arms"]}, flush=True)
    summary = {arm: {key: sum(row["arms"][arm][key] for row in rows)
                     for key in ("nominal_passed", "passed")} for arm in rows[0]["arms"]}
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    print(out, summary, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    run(parser.parse_args().archive)
