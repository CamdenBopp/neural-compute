"""Replay a small fixed benchmark from credited objects and score multiple checkpoints."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import itertools
import json
from pathlib import Path
import random
import shutil
import tempfile

import numpy as np

from . import streamed_shapes as study


def prepare(archives, output, per_source, workers):
    groups = defaultdict(list)
    for archive in archives:
        with (archive / "credits.jsonl").open() as manifest:
            for line in manifest:
                item = json.loads(line)
                if item["split"] == "heldout":
                    groups[item["source"]].append(item)
    rng = random.Random(745996)
    candidates = []
    for items in groups.values():
        rng.shuffle(items)
        candidates.extend(items[:per_source])
    if shutil.disk_usage(output).free < study.DISK_FLOOR + workers * study.MESH_CAP:
        raise RuntimeError("Insufficient space to stage the selected benchmark meshes")
    heldout, failures = [], []
    with tempfile.TemporaryDirectory(prefix="retention-scratch-", dir=output) as scratch, \
            ThreadPoolExecutor(max_workers=workers) as pool:
        results = pool.map(study.fetch, candidates, itertools.repeat(scratch), buffersize=workers * 2)
        for item, (volume, _, reason) in zip(candidates, results):
            if not reason:
                signature = hashlib.sha256(np.packbits(volume).tobytes()).hexdigest()
                if signature != item["voxel_sha256"]:
                    reason = "source geometry differs from archived test"
            if reason:
                failures.append(dict(source=item["source"], id=item["id"], reason=reason))
            else:
                heldout.append((item, volume))
    np.savez_compressed(output / "holdout.npz", voxels=np.stack([volume for _, volume in heldout]))
    (output / "holdout-credits.json").write_text(json.dumps([item for item, _ in heldout], indent=2))
    (output / "preparation.json").write_text(json.dumps(dict(
        selected=len(candidates), verified=len(heldout), failures=failures,
        selection_seed=745996, max_per_source=per_source,
        archives=[str(archive) for archive in archives],
    ), indent=2))
    print("Verified benchmark assets", len(heldout), "of", len(candidates), flush=True)


def compare(output, checkpoints):
    credits = json.loads((output / "holdout-credits.json").read_text())
    with np.load(output / "holdout.npz", allow_pickle=False) as data:
        holdout = list(zip(credits, data["voxels"], strict=True))
    all_rows = {}
    for checkpoint in checkpoints:
        network = study.model()
        network.load_weights(str(checkpoint / "shape-model.safetensors"))
        all_rows[checkpoint.name] = study.score(network, holdout, None)
    summary = {}
    for name, rows in all_rows.items():
        groups = defaultdict(list)
        for row in rows:
            groups[row["source"]].append(row)
        summary[name] = {}
        for group, data in {"all": rows, **groups}.items():
            summary[name][group] = dict(count=len(data), **{
                key: float(np.mean([row[key] for row in data]))
                for key in ("learned_hidden_iou", "mirror_hidden_iou", "extrusion_hidden_iou", "bce")
            })
    (output / "comparison.json").write_text(json.dumps(summary, indent=2))
    (output / "per-object.json").write_text(json.dumps(all_rows, indent=2))
    print({name: cohorts["all"] for name, cohorts in summary.items()}, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--archive", type=Path, action="append", default=[])
    parser.add_argument("--checkpoint", type=Path, action="append", default=[])
    parser.add_argument("--per-source", type=int, default=12)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.archive:
        prepare(args.archive, args.output, args.per_source, workers=6)
    if args.checkpoint:
        compare(args.output, args.checkpoint)
