"""Resolve ambiguous resize rules with scalar measurements at a diagnostic size."""
import argparse
from collections import Counter
from functools import lru_cache
import itertools
import json
import math
from pathlib import Path
import tempfile

import numpy as np

from . import mounting_plate as cad
from . import mounting_single_view as single
from . import mounting_study as study

DIAGNOSTIC = 64
MAX_FEATURES = 3


def distance(a, b):
    return sum(abs(x - y) for x, y in zip(a, b))


@lru_cache
def splits(x, y, moves):
    """Enumerate reachable symbolic coordinates for one position on the 48 mm plate."""
    sx, sy = int((x - 24) / 6), int((y - 24) / 6)
    result = []
    for rx, ry in itertools.product(range(-moves, moves + 1), repeat=2):
        point = (rx, ry, sx - rx, sy - ry)
        if distance(cad.ORIGIN, point) <= moves:
            result.append(point)
    return tuple(result)


def layouts(visible, routine):
    """List all layouts realizable within the expanded program-length bound.

    The minimum number of movement instructions between two symbolic positions
    is their Manhattan distance because the grammar steps along one axis at a time.
    """
    remaining = study.MAX_LENGTH - len(visible)
    options = [splits(x, y, remaining) for _, x, y, _, _ in visible]
    result = {}

    def visit(order, cursor, moves, chosen, emitted, has_routine):
        if not order:
            layout = tuple(chosen[index] for index in range(len(visible)))
            result[layout] = result.get(layout, False) or has_routine
            return
        index, *tail = order
        tool = visible[index][0]
        for target in options[index]:
            cost = distance(cursor, target)
            if cost > moves:
                continue
            uses_routine = (emitted is not None and emitted == routine[0] and cost == 1
                            and target == cad.move(cursor, routine[1]) and tool == routine[2])
            chosen[index] = (tool, *target)
            visit(tail, target, moves - cost, chosen, tool, has_routine or uses_routine)

    for order in itertools.permutations(range(len(visible))):
        visit(order, cad.ORIGIN, remaining, {}, None, False)
    return result


def diagnostic_answer(feature, axis):
    _, rx, ry, fx, fy = feature
    scaled, fixed = (rx, fx) if axis == 0 else (ry, fy)
    return DIAGNOSTIC // 2 + DIAGNOSTIC // 8 * scaled + 6 * fixed


def order_by_shown(layout):
    return tuple(sorted(layout, key=lambda f: cad.locations([f], *single.NOMINAL[:2])[0]))


def question(questions, hypotheses, policy, routine_matches):
    if policy in ("fixed", "random"):
        return next(q for q in questions if len({diagnostic_answer(h[q[0]], q[1]) for h in hypotheses}) > 1)
    values = {}
    for feature, axis in questions:
        counts = Counter()
        for layout in hypotheses:
            weight = 4 if policy == "routine" and routine_matches[layout] else 1
            counts[diagnostic_answer(layout[feature], axis)] += weight
        total = sum(counts.values())
        values[(feature, axis)] = -sum((n / total) * math.log2(n / total) for n in counts.values())
    choice = max(questions, key=values.__getitem__)
    if values[choice] <= 0:
        raise RuntimeError("Distinct hypotheses have identical diagnostic measurements")
    return choice


def clarify(hypotheses, policy, rng, respond):
    remaining = list(hypotheses)
    questions = list(itertools.product(range(len(remaining[0])), (0, 1)))
    if policy == "random":
        rng.shuffle(questions)
    trail = []
    while len(remaining) > 1:
        requested = question(questions, remaining, policy, hypotheses)
        questions.remove(requested)
        feature, axis = requested
        possible = sorted({diagnostic_answer(h[feature], axis) for h in remaining})
        answer = respond(feature, axis, possible)
        if answer not in possible:
            raise ValueError(f"Answer {answer} mm is inconsistent with the current layouts")
        remaining = [h for h in remaining if diagnostic_answer(h[feature], axis) == answer]
        trail.append(dict(feature=feature, coordinate=("x", "y")[axis], mm=answer, remaining=len(remaining)))
    assert remaining
    return remaining[0], trail


def compile_layout(layout):
    """Convert a recovered layout to the existing plate interpreter's instruction list."""
    def emit(order):
        cursor = cad.ORIGIN
        program = []
        for tool, *target in order:
            for axis, (start, end) in enumerate(zip(cursor, target)):
                shift = end - start
                program.extend([2 * axis + (shift < 0)] * abs(shift))
            program.append(tool)
            cursor = target
        return program

    return min((emit(order) for order in itertools.permutations(layout)), key=len)


def audit(directory, single_view):
    out = Path(tempfile.mkdtemp(prefix="clarify-", dir=directory.parent))
    (out / "protocol.json").write_text(json.dumps(dict(
        source=str(single_view), diagnostic_size=[DIAGNOSTIC, DIAGNOSTIC],
        candidates="All layouts with at most eight primitive instructions under the existing grammar",
        evaluation_sizes=single.SIZES,
        abstention="Return a design only if the available answers uniquely determine its layout",
        oracle="The simulated requester returns a requested coordinate from the hidden design",
        policies=["fixed", "random", "entropy", "routine"],
        fixed_policy="Fixed feature and axis order, skipping questions with identical answers on all remaining layouts",
        routine_policy="Entropy with weight 4 for layouts reachable with the acquired routine and weight 1 otherwise",
    ), indent=2))
    rng = np.random.default_rng(261203)
    archive = json.loads((single_view / "results.json").read_text())
    rows = []
    for case in archive:
        seed = case["seed"]
        record = json.loads((directory / f"library-{seed}.json").read_text())
        routine, = record["routines"]
        teacher = order_by_shown(cad.symbolic_layout(case["teacher"]))
        hypotheses = layouts(case["blueprint"], routine)
        if teacher not in hypotheses:
            raise RuntimeError(f"Target absent from candidate set for {seed}/{case['index']}")
        outcomes = {}
        def respond(feature, axis, _):
            return diagnostic_answer(teacher[feature], axis)

        for policy in ("fixed", "random", "entropy", "routine"):
            candidate, trail = clarify(hypotheses, policy, rng, respond)
            outcomes[policy] = dict(questions=len(trail), trail=trail)
            assert candidate == teacher
        program = compile_layout(candidate)
        assert len(program) <= study.MAX_LENGTH
        assert order_by_shown(cad.symbolic_layout(program)) == candidate
        geometry = study.evaluation(
            lambda w, d: cad.locations(cad.symbolic_layout(program), w, d), teacher, single.SIZES
        )
        if not rows:
            design = {
                "seed": seed, "task": case["index"],
                "coordinates": ["cut_type", "x_eighths", "y_eighths", "x_6mm_steps", "y_6mm_steps"],
                "layout": candidate, "questions": outcomes["routine"]["trail"],
                "instructions": [cad.NAMES[op] for op in program],
            }
            (out / "example-drawing.json").write_text(json.dumps(case["blueprint"], indent=2))
            (out / "clarified-layout.json").write_text(json.dumps(design, indent=2))
            for label, (w, d, t) in (("original", single.NOMINAL), ("resized", study.RESIZED[0])):
                mesh = cad.build(cad.locations(candidate, w, d), w, d, t)
                mesh.visual.face_colors = [89, 144, 196, 255]
                mesh.export(out / f"clarified-{label}.glb")
        rows.append(dict(seed=seed, task=case["index"], hypotheses=len(hypotheses),
                         routine_layouts=sum(hypotheses.values()), policies=outcomes,
                         sizes=geometry, passed=study.passed(geometry)))
    (out / "results.json").write_text(json.dumps(rows))
    summary = dict(tasks=len(rows), geometry_passed=sum(row["passed"] for row in rows),
                   median_hypotheses=float(np.median([row["hypotheses"] for row in rows])),
                   affordable={})
    for policy in ("fixed", "random", "entropy", "routine"):
        counts = [row["policies"][policy]["questions"] for row in rows]
        summary["affordable"][policy] = dict(
            mean=float(np.mean(counts)), median=float(np.median(counts)),
            maximum=max(counts), solved_by_budget=[sum(n <= k and row["passed"] for row, n in zip(rows, counts))
                                                   for k in range(2 * MAX_FEATURES + 1)],
        )
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    print(out, summary)


def interactive(drawing, library, output):
    visible = json.loads(drawing.read_text())
    record = json.loads(library.read_text())
    routine, = record["routines"]
    hypotheses = layouts(visible, routine)
    if not hypotheses:
        raise ValueError("The drawing has no compatible layout in the machining language")

    for index, (tool, x, y, _, _) in enumerate(visible, start=1):
        print(f"Cut {index}  {cad.NAMES[tool]} at ({x}, {y}) mm on the 48 mm plate")

    def respond(feature, axis, possible):
        direction = ("left", "bottom")[axis]
        choices = ", ".join(str(value) for value in possible)
        while True:
            answer = input(f"On a {DIAGNOSTIC} mm square plate, how far is cut {feature + 1} "
                           f"from the {direction} edge in mm? Choices {choices}. ")
            try:
                measured = float(answer)
            except ValueError:
                print("Enter a distance in millimetres.")
                continue
            if measured in possible:
                return measured
            print("That distance is inconsistent with the previous measurements and the supplied language.")

    candidate, trail = clarify(hypotheses, "routine", np.random.default_rng(0), respond)
    program = compile_layout(candidate)
    output.write_text(json.dumps(dict(instructions=[cad.NAMES[op] for op in program], questions=trail), indent=2))
    print(f"Saved {output} after {len(trail)} measurements.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    workflows = parser.add_subparsers(dest="workflow", required=True)
    replay = workflows.add_parser("audit", help="Replay the controlled clarification experiment")
    replay.add_argument("paired_results", type=Path)
    replay.add_argument("single_view_results", type=Path)
    dialogue = workflows.add_parser("ask", help="Recover a parametric program from a drawing and answers")
    dialogue.add_argument("drawing", type=Path)
    dialogue.add_argument("library", type=Path)
    dialogue.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.workflow == "audit":
        audit(args.paired_results, args.single_view_results)
    else:
        interactive(args.drawing, args.library, args.output)
