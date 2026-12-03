"""Construct a second valid parametric part with the same visible drawing."""
import argparse
import json
from pathlib import Path

from . import mounting_plate as cad
from . import mounting_single_view as single
from . import mounting_study as study


def alternate(program, layout):
    # At the nominal size, swapping all proportional and fixed moves on
    # either axis leaves every visible cut exactly where it started.
    swap_groups = ({0, 1, 4, 5}, {2, 3, 6, 7}, set(range(8)))
    for group in swap_groups:
        candidate = tuple(op ^ 4 if op in group else op for op in program)
        other = cad.symbolic_layout(candidate)
        if other == layout or single.measure(other) != single.measure(layout):
            continue
        if not all(cad.machining_clearance(cad.locations(other, w, d), w, d) for w, d, _ in single.SIZES):
            continue
        if any(cad.locations(other, w, d) != cad.locations(layout, w, d) for w, d, _ in study.RESIZED):
            return candidate
    return None


def audit(directory):
    results = json.loads((directory / "results.json").read_text())
    rows = []
    for case in results:
        target = cad.symbolic_layout(case["teacher"])
        alternative = alternate(case["teacher"], target)
        rows.append(dict(seed=case["seed"], index=case["index"], alternative=alternative))
    (directory / "ambiguity.json").write_text(json.dumps(rows))
    found = sum(row["alternative"] is not None for row in rows)

    # Save one real matched-nominal error from the learned-library arm.
    example = next(case for case in results
                   if case["arms"]["image_library"]["nominal_passed"] and not case["arms"]["image_library"]["passed"]
                   and study.valid(cad.symbolic_layout(case["arms"]["image_library"]["program"])))
    candidate = example["arms"]["image_library"]["program"]
    (directory / "misresize-example.json").write_text(json.dumps(dict(
        seed=example["seed"], task=example["index"],
        expected=[cad.NAMES[n] for n in example["teacher"]],
        generated=[cad.NAMES[n] for n in candidate],
    ), indent=2))
    for label, program in (("expected", example["teacher"]), ("generated", candidate)):
        for size_label, (w, d, t) in (("nominal", single.NOMINAL), ("resized", study.RESIZED[0])):
            mesh = cad.build(cad.locations(cad.symbolic_layout(program), w, d), w, d, t)
            mesh.visual.face_colors = [96, 140, 194, 255] if label == "expected" else [210, 130, 85, 255]
            mesh.export(directory / f"misresize-{label}-{size_label}.glb")
    print(f"{found}/{len(rows)} tasks have a provably ambiguous single view")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    audit(parser.parse_args().directory)
