"""Recover new one-bend time warps from sparse speech amplitude pairs."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import blind_audio_retrieval as bank
from . import speech_probe_study as speech


def reachable(candidates, neighbors, radius):
    # Lists are sorted integer indices. A witness must fall in the closed interval.
    left = np.searchsorted(neighbors, candidates - radius)
    right = np.searchsorted(neighbors, candidates + radius, side="right")
    return candidates[left < right]


def constrain(matches, positions):
    # Forward and backward passes retain exactly the states on a feasible chain.
    feasible = matches.copy()
    for i in range(1, len(matches)):
        radius = 5 * (positions[i] - positions[i - 1]) + 1
        feasible[i] = reachable(feasible[i], feasible[i - 1], radius)
    for i in reversed(range(len(matches) - 1)):
        radius = 5 * (positions[i + 1] - positions[i]) + 1
        feasible[i] = reachable(feasible[i], feasible[i + 1], radius)
    return feasible


def evaluate(features, positions, matches, target, knot, levels):
    certain = np.array([len(x) == 1 for x in matches])
    observed = np.array([x[0] for x in matches if len(x) == 1], dtype=int)
    assert np.array_equal(observed, target[certain])
    result = dict(certain=int(certain.sum()), agreement=None)
    if len(observed) >= 4:
        t = positions[certain] / (bank.N - 1)
        y = observed / (bank.N - 1)
        _, error = bank.fit(features, t, y)
        h = features[bank.select(error)]
        h, r = bank.previous.audio.optimize(bank.design(t), y[:, None], h[:, None])
        result["agreement"] = float(bank.score((h[:, 0], r[:, 0]), knot, levels))
    return result


def run():
    out = Path(tempfile.mkdtemp(prefix="speech-warp-", dir=bank.ROOT))
    paths = speech.recordings()
    assert len(paths) == 37
    plan = dict(seed=487261, clips=[str(p.relative_to(speech.tr.study.photos.PROJECT)) for p in paths],
                tasks_per_clip=2, budgets=[16, 40], noise=[0, 2], source_length=bank.N,
                queries="one uniform location per equal time stratum, matched across methods",
                candidate_rule="absolute amplitude error <= noise, known unity gain",
                chain="absolute slope <= 5 plus one source index for rounding",
                model="one visual-bank hinge selected then numerically tuned; minimum four certain labels",
                primary="mean exact held-out index agreement (abstain scores zero), noise 2, 40 queries",
                test_lengths=bank.LENGTHS, comparisons=["scalar", "chain", "oracle"])
    (out / "protocol.json").write_text(json.dumps(plan, indent=2))
    features = bank.load_bank()
    rows = []
    for file_id, path in enumerate(paths):
        full = speech.signal(path)
        for episode in range(2):
            rng = np.random.default_rng([plan["seed"], file_id, episode])
            offset = int(rng.integers(len(full) - bank.N + 1))
            pcm = full[offset:offset + bank.N]
            knot = rng.uniform(.2, .8)
            levels = rng.uniform([.6, .03, .6], [.95, .35, .95])
            for budget in plan["budgets"]:
                edges = np.linspace(0, bank.N, budget + 1, dtype=int)
                positions = rng.integers(edges[:-1], edges[1:])
                target = np.rint(np.interp(positions / (bank.N - 1), [0, knot, 1], levels) * (bank.N - 1)).astype(int)
                for noise in plan["noise"]:
                    obs = pcm[target] + rng.integers(-noise, noise + 1, budget)
                    matches = [np.flatnonzero(abs(pcm - amplitude) <= noise) for amplitude in obs]
                    chain = constrain(matches, positions)
                    assert all(i in feasible for i, feasible in zip(target, chain))
                    methods = {"scalar": matches, "chain": chain, "oracle": [[i] for i in target]}
                    for method, possible in methods.items():
                        rows.append(dict(file=file_id, episode=episode, offset=offset, knot=knot,
                                         levels=levels.tolist(), budget=budget, noise=noise, method=method,
                                         **evaluate(features, positions, possible, target, knot, levels)))
    (out / "results.json").write_text(json.dumps(rows))
    print(out)
    for budget in plan["budgets"]:
        for noise in plan["noise"]:
            for method in plan["comparisons"]:
                group = [r for r in rows if (r["budget"], r["noise"], r["method"]) == (budget, noise, method)]
                print(budget, noise, method, len(group), sum(r["agreement"] is not None for r in group),
                      round(np.mean([r["certain"] for r in group]), 2),
                      round(np.mean([r["agreement"] or 0 for r in group]), 5))


if __name__ == "__main__":
    run()
