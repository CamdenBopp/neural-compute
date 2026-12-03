"""Transfer speech-trained time bends to horizontally warped image columns."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import speech_packet_study as packets

warp = packets.warp
bank = warp.bank
SEED = 742359
WIDTH = 509
TESTS = (127, 257, 641)


def levels(rng):
    return rng.uniform([.6, .03, .6], [.95, .35, .95])


def columns(pos, n, knot, values):
    return np.rint(np.interp(pos / (n-1), [0, knot, 1], values) * (n-1)).astype(int)


def predict(features, t, y, tune=False):
    reads, errors = bank.fit(features, t, y)
    idx = bank.select(errors)
    h, r = features[idx], reads[idx]
    if tune:
        h, r = bank.previous.audio.optimize(bank.design(t), y[:, None], h[:, None])
        h, r = h[:, 0], r[:, 0]
    return h, r


def score(h, r, knot, values):
    scores = []
    for n in TESTS:
        pos = np.arange(n)
        predicted = np.rint(bank.predict(h[None], r[None], pos/(n-1))[0]*(n-1)).clip(0,n-1)
        scores.append(np.mean(predicted == columns(pos, n, knot, values)))
    return float(np.mean(scores))


def run(controls=False):
    out = Path(tempfile.mkdtemp(prefix="speech-to-columns-", dir=bank.ROOT))
    files = warp.speech.recordings()
    plan = dict(seed=SEED, clips=[str(p.relative_to(warp.speech.tr.study.photos.PROJECT)) for p in files],
                episodes=2, audio="40 queries, width 4, native48 then tuned, bounded noise 2 and unity gain",
                image="509 uniquely colored source columns, sparse paired output colors, fresh readout levels",
                budgets=[4,8,16], tests=TESTS, primary="8 labels, aligned vs shuffled speech feature; blind vs equal-sized evenly spaced native bank",
                missing="native tuned fallback for missing keyed features; include every task",
                negative="independently sampled image bend, same speech bank",
                metrics="exact source column fraction, equal weight for each test width and task")
    if controls:
        plan["post_hoc_controls"] = "repeat same seed; tune speech bank and remove matching feature (duplicate the following entry)"
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    native = np.column_stack([np.ones(48), -np.linspace(.18,.82,48)])
    hs, knots, ids = [], [], []
    for i, path in enumerate(files):
        full = warp.speech.signal(path)
        for j in range(2):
            rng = np.random.default_rng([SEED,i,j])
            start = int(rng.integers(len(full)-bank.N+1))
            pcm = full[start:start+bank.N]
            knot = rng.uniform(.2,.8)
            pos = packets.positions(4,rng)
            target = columns(pos, bank.N, knot, levels(rng))
            obs = pcm[target] + rng.integers(-2,3,len(pos))
            chain = warp.constrain([np.flatnonzero(abs(pcm-v)<=2) for v in obs],pos)
            mask = np.array([len(c)==1 for c in chain])
            knots.append(knot)
            if mask.sum() >= 4:
                y = np.array([c[0] for c in chain if len(c)==1])
                assert np.array_equal(y,target[mask])
                h,_ = predict(native,pos[mask]/(bank.N-1),y/(bank.N-1),True)
                hs.append(h)
                ids.append(2*i+j)
    features = np.array(hs)
    np.savez(out/'speech-features.npz', hidden=features, task_ids=ids)
    lookup = dict(zip(ids,features))
    shuffled = dict(zip(ids,np.roll(features,1,axis=0)))
    size = len(features)
    grid = np.column_stack([np.ones(size),-np.linspace(.18,.82,size)])
    rows=[]
    for i,shared in enumerate(knots):
        rng = np.random.default_rng([SEED,999,i])
        independent = rng.uniform(.2,.8)
        values = levels(rng)
        order = rng.permutation(WIDTH)[:16]
        # Each random integer encodes a distinct RGB triplet.
        image = rng.choice(1<<24,WIDTH,replace=False)
        inverse = {v:k for k,v in enumerate(image)}
        for cohort,knot in [('shared',shared),('unrelated',independent)]:
            seen = image[columns(order,WIDTH,knot,values)]
            for b in plan["budgets"]:
                t = order[:b]/(WIDTH-1)
                y = np.array([inverse[v] for v in seen[:b]])/(WIDTH-1)
                choices = [('aligned',lookup.get(i)),('shuffled',shuffled.get(i)),
                           ('blind',features),('grid',grid),('grid-tuned',grid)]
                if controls:
                    removed = features.copy()
                    if i in lookup:
                        slot = ids.index(i)
                        removed[slot] = features[(slot+1) % size]
                    choices.extend([('blind-tuned', features), ('removed', removed)])
                for arm,weights in choices:
                    fallback = weights is None
                    candidates = grid if fallback else np.atleast_2d(weights)
                    h,r = predict(candidates,t,y,arm.endswith('-tuned') or fallback)
                    rows.append(dict(task=i,cohort=cohort,budget=b,arm=arm,fallback=fallback,
                                     agreement=score(h,r,knot,values)))
    (out/'results.json').write_text(json.dumps(rows))
    print(out, size, len(knots))
    for cohort in ('shared','unrelated'):
        for b in plan['budgets']:
            print(cohort,b,{a:round(np.mean([r['agreement'] for r in rows if (r['cohort'],r['budget'],r['arm'])==(cohort,b,a)]),4) for a,_ in choices})


if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--controls', action='store_true')
    run(parser.parse_args().controls)
