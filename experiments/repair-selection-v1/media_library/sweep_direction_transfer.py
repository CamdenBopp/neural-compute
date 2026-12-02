"""Test whether a frozen sweep proposal policy can be reused in a reflected frame."""
import json
from pathlib import Path
import tempfile

import numpy as np

from . import variable_acoustic_tracks as count

audio = count.audio
refine = count.refine


def reflect_tracks(tracks):
    reflected = tracks.copy()
    reflected[:, :2] = 1 - reflected[:, :2]
    return reflected


def estimate(x, y, net, scene, reflect_second):
    mirrored = x.copy()
    mirrored[:, 1] = 1 - mirrored[:, 1]
    tracks = np.empty((0, 3))
    choices = []
    for slot in range(4):
        candidates = []
        for branch in range(2):
            reflect = branch == 1 and reflect_second
            proposal, _ = refine.advance(
                mirrored if reflect else x, y, reflect_tracks(tracks) if reflect else tracks,
                np.random.default_rng([91837, scene, slot, branch]), net, 'three distinct',
            )
            candidates.append(reflect_tracks(proposal) if reflect else proposal)
        losses = [np.mean((count.fit.predict(x, p, 'rss') - y) ** 2) for p in candidates]
        best = int(np.argmin(losses))
        choices.append(best)
        tracks = candidates[best]
    return tracks, choices


def run():
    out = Path(tempfile.mkdtemp(prefix='sweep-direction-', dir=audio.m.ROOT))
    tasks = 24
    plan = dict(seed=849377, scenes_per_condition=tasks, counts='four supplied', fit_points=192,
                test_points=192, orientations=['falling','rising','mixed'],
                arms=['direct','reflected','uniform reflected'], proposals_per_slot='two branches of 32',
                primary='matched tracks within 25 Hz in mixed scenes, reflected vs direct',
                control='uniform reflected zeroes output weights and bias of the learned ranker',
                pairing='shared endpoint ranges, phases, amplitudes and sample locations within scene; reverse time endpoints for rising tracks')
    (out/'protocol.json').write_text(json.dumps(plan, indent=2))
    rows = []
    for scene in range(tasks):
        rng = np.random.default_rng([plan['seed'], scene])
        high = audio.LOW + audio.BAND * rng.uniform(.4, .94, 4)
        low = high - audio.BAND * rng.uniform(.06, .38, 4)
        amps = rng.uniform(.45, 1, 4)
        phases = rng.uniform(0, 2*np.pi, 4)
        with np.load(refine.div.SOURCE/f'{scene%3}-image.npz') as f:
            net = dict(f)
        uniform = dict(net, v=np.zeros_like(net['v']), bias=np.zeros_like(net['bias']))
        for direction, rising in [('falling', 0), ('rising', 4), ('mixed', 2)]:
            up = np.arange(4) < rising
            start, end = np.where(up, low, high), np.where(up, high, low)
            _, coords, mag = audio.capture(start, end, amps, phases)
            indices = np.random.default_rng([259823, scene]).choice(len(coords), 384, replace=False)
            x, y = coords[indices], np.rint(mag[indices]*255)/255
            for arm in plan['arms']:
                p, choices = estimate(x[:192], y[:192], uniform if arm=='uniform reflected' else net,
                                      scene, arm!='direct')
                rows.append(dict(scene=scene, direction=direction, arm=arm, hit=count.matches(p,start,end),
                                 test_mse=float(np.mean((count.fit.predict(x[192:],p,'rss')-y[192:])**2)),
                                 chosen_branches=choices, tracks=p.tolist()))
    (out/'results.json').write_text(json.dumps(rows))
    for direction in plan['orientations']:
        for arm in plan['arms']:
            g = [r for r in rows if r['direction']==direction and r['arm']==arm]
            print(direction, arm, sum(r['hit'] for r in g), sum(r['hit']==4 for r in g))
    print(out)


if __name__ == '__main__':
    run()
