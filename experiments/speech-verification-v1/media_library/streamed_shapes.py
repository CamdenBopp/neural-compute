"""Train single-depth-view 3D completion while retaining only credits and small checkpoints."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import itertools
import json
from pathlib import Path
import shutil
import tempfile
from urllib.request import urlopen

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np
import trimesh

from .streamed_shape_sources import listings

GRID = 24
MESH_CAP = 14 * 1024**2
DISK_FLOOR = 2 * 1024**3
POINTS = 45000
HELDOUT_CAP = 180
RESERVED_PACKS = {"Kenney": "mini-characters", "Quaternius": "farmanimal"}
BATCH = 24


def fetch(item, scratch):
    size = 0
    suffix = ".stl" if item["download_url"].endswith(".stl") else ".glb"
    try:
        with tempfile.NamedTemporaryFile(dir=scratch, suffix=suffix) as file:
            with urlopen(item["download_url"], timeout=14) as response:
                length = int(response.headers.get("Content-Length", 0))
                if length > MESH_CAP:
                    return None, 0, "over size limit"
                while chunk := response.read(256 * 1024):
                    size += len(chunk)
                    if size > MESH_CAP:
                        return None, size, "over size limit"
                    file.write(chunk)
            file.flush()
            scene = trimesh.load_scene(file.name, process=False, skip_materials=True)
            mesh = scene.to_mesh()
            bounds = mesh.bounds
            if bounds is None or not np.isfinite(bounds).all() or mesh.area <= 0:
                return None, size, "empty or invalid mesh"
            width = np.ptp(bounds, axis=0).max()
            if width <= 0:
                return None, size, "empty bounds"
            seed = int(hashlib.sha256(item["id"].encode()).hexdigest()[:8], 16)
            surface, _ = trimesh.sample.sample_surface(mesh, POINTS, seed=seed)
            coords = np.floor((surface - bounds.mean(axis=0)) / width * (GRID - 2) + GRID / 2).astype(int)
            coords = np.clip(coords, 0, GRID - 1)
            voxels = np.zeros((GRID,) * 3, dtype=bool)
            voxels[tuple(coords.T)] = True
            if voxels.sum() < 60:
                return None, size, "insufficient sampled surface"
            return voxels, size, None
    except Exception as error:
        return None, size, type(error).__name__


def views(volumes):
    mask = volumes.any(axis=-1)
    first = volumes.argmax(axis=-1)
    depth = np.where(mask, (GRID - first) / GRID, 0).astype(np.float32)
    return depth.reshape(len(volumes), -1)


def model():
    return nn.Sequential(nn.Linear(GRID**2, 256), nn.GELU(), nn.Linear(256, 384),
                         nn.GELU(), nn.Linear(384, GRID**3))


def score(network, holdout, output):
    volumes = np.stack([voxels for _, voxels in holdout])
    depth = views(volumes)
    probabilities = np.concatenate(
        [np.array(mx.sigmoid(network(mx.array(depth[i:i+16])))) for i in range(0, len(depth), 16)]
    ).reshape(volumes.shape)
    visible = np.zeros_like(volumes)
    i, x, y = np.nonzero(volumes.any(axis=-1))
    visible[i, x, y, volumes.argmax(axis=-1)[i, x, y]] = True
    behind = np.cumsum(visible, axis=-1) > 0
    count = np.maximum(behind.sum(axis=(1, 2, 3)), 1)
    target = volumes & ~visible
    mirrored = visible[..., ::-1] & behind & ~visible
    predicted = (probabilities >= 0.5) & behind & ~visible
    metrics = []
    saved = set()
    for index, (record, volume) in enumerate(holdout):
        truth = target[index]
        pred = predicted[index]
        mirror = mirrored[index]
        def iou(value):
            return float((value & truth).sum() / max((value | truth).sum(), 1))
        clipped = np.clip(probabilities[index][behind[index]], 1e-6, 1-1e-6)
        binary = volume[behind[index]]
        metrics.append(dict(source=record["source"], id=record["id"], learned_hidden_iou=iou(pred),
                            mirror_hidden_iou=iou(mirror), extrusion_hidden_iou=iou(behind[index] & ~visible[index]),
                            bce=float(-np.where(binary, np.log(clipped), np.log1p(-clipped)).sum() / count[index])))
        if output is not None and record["source"] not in saved:
            for name, grid in (("prediction", visible[index] | pred), ("target", volume)):
                points = np.argwhere(grid) / GRID - 0.5
                mesh = trimesh.voxel.ops.multibox(points, pitch=1 / GRID, remove_internal_faces=True)
                mesh.export(output / f"sample-{index}-{name}.glb")
            saved.add(record["source"])
    return metrics


def selected_items(sources, limit):
    # Round robin by collection so one large source cannot consume the whole run.
    active = {source: iter(items[:limit]) for source, items in sources.items()}
    while active:
        for source, items in tuple(active.items()):
            item = next(items, None)
            if item is None:
                del active[source]
            else:
                yield item


def run(output, per_source, workers, shards, resume=None, prior_runs=(), holdout_cap=HELDOUT_CAP, expanded=False):
    output.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="shape-stream-", dir=output))
    (out / "protocol.json").write_text(json.dumps(dict(grid=GRID, points_per_mesh=POINTS,
        cap_bytes_per_object=MESH_CAP, max_workers=workers, scratch_cap_bytes=workers*MESH_CAP,
        max_requests_per_source=per_source, objaverse_shards=shards, heldout_max=holdout_cap,
        objective="Predict unseen surface voxels from one orthographic depth view",
        split="Stable grouped train/evaluation partition with exact voxel and asset-ID deduplication",
        changes="One preview mesh per asset, material stripped, centered, rescaled and sampled as voxels",
        model_threshold=0.5, min_free_bytes=DISK_FLOOR,
        resume=str(resume) if resume else None, prior_runs=[str(path) for path in prior_runs]), indent=2))
    print("Run directory", out, flush=True)
    pool = listings(shards, supplemental=resume is not None, expanded=expanded)
    if not pool:
        raise RuntimeError("No source catalogs available")
    rng = np.random.default_rng(617)
    mx.random.seed(617)
    net = model()
    opt = optim.Adam(0.001)
    pending = []
    holdout = []
    objects = Counter()
    failures = Counter()
    attempts = Counter()
    seen = set()
    known_assets = set()
    if resume:
        net.load_weights(str(resume / "shape-model.safetensors"))
        for archive in dict.fromkeys((*prior_runs, resume)):
            with (archive / "credits.jsonl").open() as prior_manifest:
                for line in prior_manifest:
                    record = json.loads(line)
                    seen.add(record["voxel_sha256"])
                    known_assets.add((record["source"], record["id"]))
    pool = {source: [item for item in records if (source, item["id"]) not in known_assets]
            for source, records in pool.items()}
    transfer = 0
    steps = 0

    def loss(network, data, expected):
        logits = network(data)
        per_voxel = nn.losses.binary_cross_entropy(logits, expected, reduction="none")
        return mx.mean(per_voxel * (1 + 3 * expected))

    grad = nn.value_and_grad(net, loss)

    def train():
        nonlocal steps
        if not pending:
            return
        for _ in range(8):
            aug = []
            for grid in pending:
                axes = rng.permutation(3)
                arr = grid.transpose(axes)
                aug.append(arr[..., ::-1] if rng.random() < 0.5 else arr)
            volumes = np.stack(aug)
            value, gradients = grad(net, mx.array(views(volumes)), mx.array(volumes.reshape(len(volumes), -1).astype(np.float32)))
            opt.update(net, gradients)
            mx.eval(net.parameters(), opt.state, value)
            steps += 1
        pending.clear()

    initial_checkpoint = resume / "shape-model.safetensors" if resume else out / "initial.safetensors"
    if not resume:
        net.save_weights(str(initial_checkpoint))

    def checkpoint():
        net.save_weights(str(out / "shape-model.safetensors"))
        (out / "progress.json").write_text(json.dumps(dict(training=objects, heldout=len(holdout),
            rejected={" | ".join(key): count for key, count in failures.items()}, attempts=attempts,
            downloaded_bytes=transfer, updates=steps), indent=2))

    jobs = iter(selected_items(pool, per_source))
    with tempfile.TemporaryDirectory(prefix="scratch-", dir=out) as scratch, \
            ThreadPoolExecutor(max_workers=workers) as loader, (out / "credits.jsonl").open("w") as credits:
        while batch := list(itertools.islice(jobs, workers)):
            if shutil.disk_usage(out).free < DISK_FLOOR + workers*MESH_CAP:
                print("Stopped fetching at SSD free-space floor", flush=True)
                break
            results = loader.map(fetch, batch, itertools.repeat(scratch))
            for item, (voxel, size, reason) in zip(batch, results):
                source = item["source"]
                attempts[source] += 1
                transfer += size
                if reason:
                    failures[source, reason] += 1
                    continue
                signature = hashlib.sha256(np.packbits(voxel).tobytes()).hexdigest()
                if signature in seen:
                    failures[source, "duplicate voxel grid"] += 1
                    continue
                group_key = hashlib.sha256(f"{source}:{item['group']}".encode()).digest()
                reserved_group = RESERVED_PACKS.get(source)
                held = item["group"] == reserved_group if reserved_group else group_key[0] < 32
                split = "heldout" if held else "train"
                if split == "heldout" and len(holdout) >= holdout_cap:
                    continue
                seen.add(signature)
                item.update(split=split, downloaded_bytes=size, voxel_sha256=signature,
                            changes="discarded materials; centered; normalized; sampled to a 24-cubed surface grid")
                credits.write(json.dumps(item, ensure_ascii=False) + "\n")
                if split == "heldout":
                    holdout.append((item, voxel))
                else:
                    pending.append(voxel)
                    objects[source] += 1
                    if len(pending) == BATCH:
                        train()
                        if steps % 32 == 0:
                            credits.flush()
                            checkpoint()
                            print("trained", sum(objects.values()), dict(objects), "held out", len(holdout),
                                  "downloaded MiB", round(transfer / 1024**2), flush=True)
        train()
    checkpoint()
    if not holdout or not steps:
        raise RuntimeError("Insufficient data for training and held-out evaluation")
    original = model()
    original.load_weights(str(initial_checkpoint))
    baseline = score(original, holdout, None)
    results = score(net, holdout, out)
    for result, initial in zip(results, baseline):
        result["initial_hidden_iou"] = initial["learned_hidden_iou"]
        result["initial_bce"] = initial["bce"]
    (out / "heldout-results.json").write_text(json.dumps(results, indent=2))
    summary = {"all": results}
    for source in sorted({row["source"] for row in results}):
        summary[source] = [row for row in results if row["source"] == source]
    aggregate = {name: dict(count=len(rows), **{key: float(np.mean([row[key] for row in rows]))
                    for key in rows[0] if key not in ("source", "id")}) for name, rows in summary.items()}
    (out / "evaluation.json").write_text(json.dumps(aggregate, indent=2))
    print(out, aggregate["all"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("artifacts/streamed-shapes"))
    parser.add_argument("--supplement-from", type=Path,
                        help="Continue an existing checkpoint on low-poly models from Kenney, Quaternius, and Google Poly")
    parser.add_argument("--expand-from", type=Path, help="Continue on all collections with fresh items")
    parser.add_argument("--prior-run", type=Path, action="append", default=[],
                        help="Exclude objects and voxel grids already used in this archived run")
    parser.add_argument("--holdout", type=int, default=HELDOUT_CAP)
    parser.add_argument("--per-source", type=int, default=320)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--objaverse-shards", type=int, default=8)
    args = parser.parse_args()
    if args.per_source < 1 or not 1 <= args.workers <= 20 or not 1 <= args.objaverse_shards <= 32:
        parser.error("use positive sample limits, 1–20 workers and 1–32 metadata shards")
    if args.expand_from and args.supplement_from:
        parser.error("choose one checkpoint to continue")
    if args.expand_from and not args.prior_run:
        parser.error("supply the preceding data archives with --prior-run")
    if args.holdout < 1:
        parser.error("holdout must be positive")
    run(args.output, args.per_source, args.workers, args.objaverse_shards,
        args.expand_from or args.supplement_from, args.prior_run, args.holdout, expanded=args.expand_from is not None)
