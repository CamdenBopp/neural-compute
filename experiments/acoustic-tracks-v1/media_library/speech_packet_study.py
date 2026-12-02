"""Allocate a fixed amplitude budget between temporal coverage and local context."""
import json
from pathlib import Path
import tempfile

import numpy as np

from . import speech_warp_learning as warp

WIDTHS = (1, 2, 4, 5, 8)
BUDGET = 40
SEED = 631704


def positions(width, rng):
    edges = np.linspace(0, warp.bank.N, BUDGET // width + 1, dtype=int)
    starts = rng.integers(edges[:-1], edges[1:] - width + 1)
    return (starts[:, None] + np.arange(width)).ravel()


def run():
    out = Path(tempfile.mkdtemp(prefix="speech-packets-", dir=warp.bank.ROOT))
    files = warp.speech.recordings()
    plan = dict(seed=SEED, files=[str(p.relative_to(warp.speech.tr.study.photos.PROJECT)) for p in files],
                tasks_per_file=3, source_length=warp.bank.N, budget=BUDGET, widths=WIDTHS,
                primary="width 2 vs 1 with chain matching, mean exact held-out index agreement; abstention scores zero",
                secondary="width sweep, singleton counts, group coverage and oracle by layout",
                controls="same crop, warp, full bounded noise field, visual bank and fitter per episode",
                noise="unity gain, additive integer noise uniform from -2 through 2",
                evaluation_lengths=warp.bank.LENGTHS)
    (out / "protocol.json").write_text(json.dumps(plan, indent=2))
    bank = warp.bank.load_bank()
    rows = []
    for file_id, path in enumerate(files):
        audio = warp.speech.signal(path)
        for episode in range(plan["tasks_per_file"]):
            rng = np.random.default_rng([SEED, file_id, episode])
            start = int(rng.integers(len(audio) - warp.bank.N + 1))
            pcm = audio[start:start + warp.bank.N]
            knot = rng.uniform(.2, .8)
            levels = rng.uniform([.6, .03, .6], [.95, .35, .95])
            noise = rng.integers(-2, 3, len(pcm))
            for width in WIDTHS:
                pos = positions(width, np.random.default_rng([SEED, file_id, episode, width]))
                target = np.rint(np.interp(pos / (len(pcm)-1), [0, knot, 1], levels) * (len(pcm)-1)).astype(int)
                obs = pcm[target] + noise[pos]
                matches = [np.flatnonzero(abs(pcm - a) <= 2) for a in obs]
                chain = warp.constrain(matches, pos)
                assert all(t in c for t, c in zip(target, chain))
                for arm, candidates in [("scalar", matches), ("chain", chain), ("oracle", [[t] for t in target])]:
                    unique = np.array([len(c) == 1 for c in candidates])
                    result = warp.evaluate(bank, pos, candidates, target, knot, levels)
                    rows.append(dict(file=file_id, episode=episode, offset=start, width=width, arm=arm,
                                     occupied_groups=int(unique.reshape(-1, width).any(axis=1).sum()), **result))
    (out / "results.json").write_text(json.dumps(rows))
    print(out)
    for width in WIDTHS:
        for arm in ("scalar", "chain", "oracle"):
            group = [r for r in rows if (r["width"], r["arm"]) == (width, arm)]
            print(width, arm, len(group), sum(r["agreement"] is not None for r in group),
                  round(np.mean([r["certain"] for r in group]), 2),
                  round(np.mean([r["agreement"] or 0 for r in group]), 5))


if __name__ == "__main__":
    run()
