"""Fresh confirmation of the four-sample layout with matched visual and native hinges."""
import json
from pathlib import Path
import tempfile

import numpy as np

from . import speech_packet_study as packet

warp = packet.warp


def run():
    seed = 771352
    out = Path(tempfile.mkdtemp(prefix="packet-transfer-", dir=warp.bank.ROOT))
    files = warp.speech.recordings()
    plan = dict(seed=seed, files=[str(p.relative_to(warp.speech.tr.study.photos.PROJECT)) for p in files],
                tasks_per_file=3, layouts=[1, 4], budget=40, banks=["visual48", "native48"],
                native="48 fixed equally spaced knots in [.18,.82], followed by identical numerical tuning",
                endpoints="new one-bend warps, same known gain and bounded integer noise as packet study",
                primary="width 4 vs 1; visual vs native at width 4; mean held-out exact index agreement including abstentions")
    (out / "protocol.json").write_text(json.dumps(plan, indent=2))
    banks = {"visual48": warp.bank.load_bank(),
             "native48": np.column_stack([np.ones(48), -np.linspace(.18, .82, 48)])}
    rows = []
    for i, path in enumerate(files):
        full = warp.speech.signal(path)
        for episode in range(3):
            rng = np.random.default_rng([seed, i, episode])
            start = int(rng.integers(len(full) - warp.bank.N + 1))
            pcm = full[start:start + warp.bank.N]
            knot = rng.uniform(.2, .8)
            levels = rng.uniform([.6, .03, .6], [.95, .35, .95])
            noise = rng.integers(-2, 3, len(pcm))
            for width in plan["layouts"]:
                pos = packet.positions(width, np.random.default_rng([seed, i, episode, width]))
                target = np.rint(np.interp(pos / (len(pcm)-1), [0, knot, 1], levels) * (len(pcm)-1)).astype(int)
                obs = pcm[target] + noise[pos]
                chain = warp.constrain([np.flatnonzero(abs(pcm-a) <= 2) for a in obs], pos)
                for name, features in banks.items():
                    rows.append(dict(file=i, episode=episode, width=width, bank=name,
                                     **warp.evaluate(features, pos, chain, target, knot, levels)))
    (out / "results.json").write_text(json.dumps(rows))
    print(out)
    for width in plan["layouts"]:
        for name in banks:
            sel = [r for r in rows if r["width"] == width and r["bank"] == name]
            print(width, name, sum(r["agreement"] is not None for r in sel), np.mean([r["agreement"] or 0 for r in sel]))


if __name__ == "__main__":
    run()
