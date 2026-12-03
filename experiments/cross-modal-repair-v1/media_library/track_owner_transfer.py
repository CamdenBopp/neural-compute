"""Measure the value of knowing which trajectory needs a scoped edit."""
import json
from pathlib import Path
import tempfile

import numpy as np

from . import source_replication_nominations as replication
from . import window_track_fit as fit

audio = fit.audio
SEED = 927146
SHIFTS = np.array([-60., -30., 30., 60.]) / audio.BAND


def trials(tracks):
    pool = [tracks]
    for j in range(4):
        for shift in SHIFTS:
            edit = tracks.copy()
            edit[j, :2] += shift
            pool.append(edit)
    return np.array(pool)


def features(loss):
    improvement = loss[0] - loss[1:].reshape(4, 4)
    return np.column_stack((np.sort(improvement, axis=1),
                            (improvement[:, 0] + improvement[:, 3]),
                            (improvement[:, 1] + improvement[:, 2])))


def render_image(x, tracks, width):
    centers = (1 - x[:, :1]) * tracks[:, 0] + x[:, :1] * tracks[:, 1]
    return np.max(tracks[:, 2] * np.exp(-.5*((x[:, 1:] - centers)/width)**2), axis=1)


def train_visual(rng):
    examples, labels = [], []
    for _ in range(512):
        centers = rng.uniform(.12, .88, 4)
        slopes = rng.uniform(-.18, .18, 4)
        tracks = np.column_stack((centers-slopes/2, centers+slopes/2, rng.uniform(.4, 1, 4)))
        x = rng.uniform(size=(192, 2))
        width = rng.uniform(.012, .035)
        target = render_image(x, tracks, width) + rng.normal(0,.035,len(x))
        owner = rng.integers(4)
        tracks[owner, :2] += rng.choice(SHIFTS)
        loss = np.array([np.mean((render_image(x,p,width)-target)**2) for p in trials(tracks)])
        examples.append(features(loss))
        labels.append(np.eye(4)[owner]-.25)
    x = np.array(examples)
    x = (x - x.mean(1,keepdims=True)).reshape(-1,6)
    weights = []
    labels = np.array(labels)
    for target in (labels, np.array([rng.permutation(row) for row in labels])):
        weights.append(np.linalg.solve(x.T @ x + .001*np.eye(6), x.T @ target.ravel()))
    return weights


def run():
    root = replication.prior.root
    directory = Path(tempfile.mkdtemp(prefix="track-owner-", dir=root))
    files = json.loads((root/"repair-category-shift-e3un_esn/manifest.json").read_text())
    files = [r for r in files if not r["silent"]]
    plan = dict(seed=SEED, followup="Best single first-pass edit determines owner as an additional heuristic, after original run track-owner-nkphr2bz.", primary="On damaged scenes, fixed true-owner vs first-pass global top four, 10 Hz stable-ID recovery, paired across recording sources.",
                secondary="Visually trained ridge and shuffled-label ridge, random owner, clean-control regressions. Four second-pass edits plus incumbent; global ranks all edits on first pass. Oracle knows owner alone. Clean oracle has independent sham owner.",
                setup="Same previously used 27 background clips; new mixture seed. For each layout inject one rigid displacement into one of four exact, randomly reordered trajectories. Correct shift in vocabulary. Fit nuisance amplitudes once at incumbent on independent 192 bins. Nominate on 96 bins and select solely on last 96. Adjacent bins may share waveform samples.")
    (directory/"protocol.json").write_text(json.dumps(plan,indent=2))
    rng = np.random.default_rng(SEED)
    learned, shuffled = train_visual(rng)
    np.savez(directory/"weights.npz", learned=learned, shuffled=shuffled)
    _, coords, _ = audio.spectrogram(np.ones(audio.RATE))
    lookup = {tuple(c):i for i,c in enumerate(coords)}
    rows = []
    for i,r in enumerate(files):
        noise = replication.rank.study.field.recorded(replication.data/r["filename"])
        for j,(layout,gaps) in enumerate(replication.prior.query.layouts.items()):
            x,_,start,end,sound = replication.rank.study.study.recording(SEED,3*i+j,40,include_waveform=True,pair_gaps=gaps)
            mix = sound + noise * np.sqrt((sound@sound)/(noise@noise))
            _,_,mag = audio.spectrogram(mix)
            y = np.rint(255*mag[[lookup[tuple(c)] for c in x]])/255
            truth = (np.column_stack((start,end))[rng.permutation(4)]-audio.LOW)/audio.BAND
            owner, random_owner = rng.integers(4,size=2)
            shift = rng.choice(SHIFTS)
            for damaged in (True,False):
                tracks = np.column_stack((truth,np.ones(4)))
                if damaged:
                    tracks[owner,:2] += shift
                basis = fit.fields(x[:192],tracks)**2
                power = np.linalg.lstsq(basis,y[:192]**2,rcond=1e-5)[0]
                tracks[:,2] = np.sqrt(np.clip(power,.0025,1.5))
                pool = trials(tracks)
                losses = np.array([((fit.predict(x[192:],p,'rss')-y[192:])**2).reshape(2,96).mean(1) for p in pool])
                f = features(losses[:,0])
                owners = dict(oracle=owner,random=random_owner,visual=np.argmax(f@learned),shuffled=np.argmax(f@shuffled),
                              best_edit_owner=np.argmin(losses[1:,0])//4)
                arms = {arm:np.arange(1+4*k,5+4*k) for arm,k in owners.items()}
                arms["global"] = 1+np.argsort(losses[1:,0],kind="stable")[:4]
                outcomes = {}
                for arm,ids in arms.items():
                    options = np.r_[0,ids]
                    choice = options[np.argmin(losses[options,1])]
                    errors = np.abs(pool[choice,:,:2]-truth).mean(1)*audio.BAND
                    outcomes[arm] = dict(matches=int(sum(errors<=10)), chosen=int(choice),
                                         ceiling=int(max(sum(np.abs(pool[k,:,:2]-truth).mean(1)*audio.BAND<=10) for k in options)))
                rows.append(dict(source=r['src_file'],layout=layout,damaged=damaged,owner=int(owner),
                                 displacement_hz=float(shift*audio.BAND) if damaged else 0,
                                 owners={k:int(v) for k,v in owners.items()},outcomes=outcomes))
    assert len(rows)==162
    assert all(r['outcomes']['oracle']['ceiling']==4 for r in rows)
    (directory/"results.json").write_text(json.dumps(rows))
    for damaged in (True,False):
        group = [r for r in rows if r['damaged']==damaged]
        for arm in group[0]['outcomes']:
            print(damaged, arm, [sum(r['outcomes'][arm][key] for r in group) for key in ('matches','ceiling')],
                  sum(r['owners'].get(arm)==r['owner'] for r in group))
    print(directory)


if __name__ == "__main__":
    run()
