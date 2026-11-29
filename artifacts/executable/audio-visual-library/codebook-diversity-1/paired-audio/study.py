"""Evaluate the existing audio counterparts with the four coverage-study adapters."""
from pathlib import Path
import importlib.util
import json
import sys
from executable.controller_transfer import sha

root = Path(__file__).resolve().parent
study = root.parent
width = study.parent / "width-curriculum-1"


def read(path):
    return json.loads(path.read_text())


def save(path, rows):
    with path.open("x") as out:
        json.dump(rows, out, indent=2)
        out.write("\n")


def prepare():
    previous = width / "paired-audio"
    plan = read(previous / "plan.json")
    visual = read(study / "plan.json")
    assert all({**v["spec"], "modality":"audio"} == a["spec"] and
               v["dev"] == a["dev"] and v["sealed"] == a["sealed"]
               for v,a in zip(visual["jobs"], plan["jobs"],strict=True))
    assert plan["parent_visual_plan_sha256"] == sha(width / "fresh-visual/plan.json")
    assert len(read(previous / "base/results.json")) == len(plan["jobs"]) == 8
    (root / "base").symlink_to(previous / "base", target_is_directory=True)
    save(root / "plan.json", {**plan, "actors":visual["actors"]})


def evaluate(actor):
    assert actor != "base" and len(read(study / actor / "results.json")) == 8
    spec = importlib.util.spec_from_file_location("visual_evaluator", width / "fresh-visual/run.py")
    evaluator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(evaluator)
    evaluator.out = root
    evaluator.run(actor, {arm: study / arm for arm in ("repeated", "diverse")})


def compare():
    cases = []
    for actor in read(root / "plan.json")["actors"]:
        for a,v in zip(read(root / actor / "results.json"), read(study / actor / "results.json"), strict=True):
            assert a["seed"] == v["seed"] and a["kind"] == v["kind"] and a["adapter"] == v["adapter"]
            cases.append(dict(actor=actor, seed=a["seed"], width=a["kind"], audio=a["passed"], visual=v["passed"]))
    assert len(cases) == 40
    save(root / "comparison.json", cases)


if __name__ == "__main__":
    command = sys.argv[1]
    if command == "prepare":
        prepare()
    elif command == "compare":
        compare()
    else:
        evaluate(command)
