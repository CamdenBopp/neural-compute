"""Inspect archived UNDO labels for legal append-only routes to the same goal."""
import gzip
import hashlib
import itertools
import json
from collections import Counter, defaultdict
from pathlib import Path
import sys

import numpy as np

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1] / "exposure_training" / "controlled-1"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parents[3]))
from audit_training import allowed, values

plan = json.loads((ROOT / "plan.json").read_text())
held = set(plan["held_semantic_ids"])
# Independent coordinates used only to identify witnesses, never in training.
points = np.random.default_rng(814026).uniform(-.75, .75, (1024, 2))

def fingerprint(y):
    return hashlib.sha256(np.round(y, 9).tobytes()).digest()

targets = defaultdict(list)
for index, nodes in enumerate(plan["training_targets"]):
    targets[fingerprint(values(nodes, points)[-1])].append(index)

witnesses = {}
dependent = {}
def visit(nodes):
    if len(nodes) == 3:
        return
    registers = range(len(nodes) + 2)
    for op in range(4):
        operands = itertools.combinations_with_replacement(registers, 2) if op < 2 else ((r, 0) for r in registers)
        for left, right in operands:
            child = nodes + ((op, left, right),)
            if not allowed(child, held):
                continue
            matches = targets.get(fingerprint(values(child, points)[-1]), ())
            if matches:
                ancestors = {len(child) + 1}
                for i in reversed(range(len(child))):
                    if i + 2 in ancestors:
                        action = child[i]
                        ancestors.update(action[1:] if action[0] < 2 else action[1:2])
                for depth in range(1, len(child)):
                    for target in matches:
                        key = (target, child[:depth])
                        for table in [witnesses] + ([dependent] if depth + 1 in ancestors else []):
                            if key not in table or len(table[key]) > len(child):
                                table[key] = child
            visit(child)
visit(())
results = []
example = None
for actor in plan["actors"]:
    counts = Counter()
    unique = set()
    with gzip.open(ROOT / actor["id"] / "training-trajectories.jsonl.gz", "rt") as stream:
        for line in stream:
            row = json.loads(line)
            for event in row["events"]:
                if event["kind"] != "label" or event["action"][0] != 4:
                    continue
                counts["undo"] += 1
                nodes = tuple(map(tuple, event["nodes"]))
                key = row["task_index"], nodes
                unique.add(key)
                for name, table in (("append_only", witnesses), ("uses_last_register", dependent)):
                    path = table.get(key)
                    if path and len(path) - len(nodes) + 1 <= 12 - event["step"]:
                        counts[name] += 1
                        if example is None and name == "uses_last_register":
                            example = dict(actor=actor["id"], update=row["update"], episode=row["episode"],
                                           step=event["step"], prefix=nodes, target=row["target_nodes"], witness=path)
    results.append(dict(actor=actor["id"], counts=dict(counts), distinct_target_prefix_pairs=len(unique)))
(OUT / "metrics.json").write_text(json.dumps(dict(actors=results, example=example), indent=2) + "\n")
