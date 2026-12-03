"""Evaluate the released selector on previously unused background categories."""
import concurrent.futures
import csv
import hashlib
import json
import random
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from . import source_replication_nominations as replication

SEED = 731294
CATEGORIES = ("dog", "clock_tick", "rooster", "sneezing")


def chunk(indexed):
    replication.seed = SEED
    return replication.chunk(indexed)


def run():
    data = replication.data
    root = replication.prior.root
    directory = Path(tempfile.mkdtemp(prefix="repair-category-shift-", dir=root))
    with (data / "esc50.csv").open() as stream:
        metadata = list(csv.DictReader(stream))
    prior = json.loads((root / "nomination-holdout-eeq6qh14/manifest.json").read_text())
    prefix = prior[0]["url"].rsplit("/", 1)[0]
    rng = random.Random(SEED)
    files = []
    for category in CATEGORIES:
        rows = [r for r in metadata if r["category"] == category and r["esc10"] == "True"]
        rng.shuffle(rows)
        unique = {}
        for row in rows:
            unique.setdefault(row["src_file"], row)
        files.extend(list(unique.values())[:8])
    assert len({r["src_file"] for r in files}) == len(files) == 32
    for manifest in [data/"manifest.json", data/"manifest-followup.json",
                     root/"floor-holdout-hghul_du/manifest.json", root/"nomination-holdout-eeq6qh14/manifest.json"]:
        assert {r["src_file"] for r in files}.isdisjoint(r["src_file"] for r in json.loads(manifest.read_text()))
    checkpoint = root / "measurement-nominations-k5l0zfbm/weights.npz"
    plan = dict(seed=SEED, primary="Selected tracks at 10 Hz pooled across layouts, rank minus magnitude. Pair by original source.",
                secondary="25 Hz, layout and category breakdowns. Two-sided exact sign test across non-tied sources.",
                weights_sha256=hashlib.sha256(checkpoint.read_bytes()).hexdigest(), files=files,
                exclusions="Skip silent middle crops without replacement. Eight distinct original IDs per category.")
    (directory/"protocol.json").write_text(json.dumps(plan, indent=2))
    for r in files:
        path = data / r["filename"]
        if not path.exists():
            with tempfile.NamedTemporaryFile(dir=data) as tmp:
                subprocess.run(["curl", "-fsSL", "--retry", "3", prefix + "/" + path.name, "-o", tmp.name], check=True)
                path.write_bytes(Path(tmp.name).read_bytes())
        r["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        r["silent"] = not bool(np.any(replication.rank.study.field.recorded(path)))
    (directory/"manifest.json").write_text(json.dumps(files, indent=2))
    print(directory, flush=True)
    with np.load(checkpoint) as weights:
        w = weights["percentile"]
    by_id = {r["src_file"]:r["category"] for r in files}
    results = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as executor:
        for scenes in executor.map(chunk, [[pair] for pair in enumerate(files)]):
            for r in scenes:
                first = r["first"]
                base = np.argmin(first)
                scores = np.column_stack((r["features"], first)) @ w
                row = {k:r[k] for k in ("scene","source","layout")}
                row["category"] = by_id[r["source"]]
                for name, score in [("rank", scores), ("baseline", -first)]:
                    order = np.argsort(-score, kind="stable")
                    ids = np.r_[base, order[order != base][:3]]
                    winner = ids[np.argmin((first+r["second"])[ids])]
                    row[name] = r["hits"][winner].tolist()
                results.append(row)
            (directory/"results.json").write_text(json.dumps(results))
    assert len(results) == 6*sum(not r["silent"] for r in files)
    from math import comb
    for group in ["all", *CATEGORIES, "parallel", "offcenter", "near"]:
        rows = [r for r in results if group in ("all",r["category"],r["layout"])]
        delta = {s: sum(r["rank"][0]-r["baseline"][0] for r in rows if r["source"]==s)
                 for s in {r["source"] for r in rows}}
        wins, losses = sum(i>0 for i in delta.values()),sum(i<0 for i in delta.values())
        n = wins+losses
        p = min(1., 2*sum(comb(n,i) for i in range(min(wins,losses)+1))/2**n)
        print(group, len(delta), [np.sum([r[k] for r in rows],axis=0).tolist() for k in ("rank","baseline")],wins,losses,p)


if __name__ == "__main__":
    run()
