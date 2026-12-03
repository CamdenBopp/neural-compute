"""Compare fixed and candidate-specific amplitude estimates on identical shortlists."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import track_owner_transfer as study

audio, fit = study.audio, study.fit
SEEDS = (71934, 71935, 71936)


def refit(track, x, y):
    candidate = track.copy()
    candidate[:, 2] = 1
    basis = fit.fields(x, candidate)**2
    powers = np.linalg.lstsq(basis, y**2, rcond=1e-5)[0]
    candidate[:, 2] = np.sqrt(np.clip(powers, .0025, 1.5))
    return candidate


def evaluate(x, y, truth, incumbent):
    pool = study.trials(refit(incumbent, x[:192], y[:192]))
    screen = [np.mean((fit.predict(x[192:288], p, 'rss')-y[192:288])**2) for p in pool]
    ids = np.r_[0, 1+np.argsort(screen[1:], kind='stable')[:4]]
    fixed = pool[ids]
    refitted = [refit(p, x[:192], y[:192]) for p in fixed]
    np.testing.assert_allclose(fixed[0], refitted[0], rtol=0, atol=0)
    matches = (np.abs(fixed[:,:,:2]-truth).mean(axis=2)*audio.BAND <= 10).sum(axis=1)
    row = dict(ids=ids.tolist(), matches=matches.tolist(), choices={})
    for name, candidates in [('fixed', fixed), ('refit', refitted)]:
        residual = np.array([(fit.predict(x[288:], p, 'rss')-y[288:])**2 for p in candidates])
        k = int(np.argmin(residual.mean(1)))
        differences = residual[0]-residual[k]
        # A fixed heuristic threshold. Spectrogram bins can be correlated.
        conservative = k if differences.mean() > differences.std(ddof=1)/np.sqrt(len(differences)) else 0
        row['choices'].update({name:k, name+'_guard':conservative})
    return row


def run():
    rep = study.replication
    root = rep.prior.root
    out = Path(tempfile.mkdtemp(prefix='refit-verifier-', dir=root))
    cohorts = dict(environmental='floor-holdout-hghul_du', shifted='repair-category-shift-e3un_esn')
    protocol = dict(seeds=SEEDS, cohorts=cohorts,
                    primary='Shifted cohort, combined clean and damaged stable-ID matches at 10 Hz, refit vs fixed; report each condition and paired source totals. Environmental cohort checks robustness.',
                    intervention='Fit four amplitudes per shortlisted candidate on original 192 fit bins; global top four edits nominated on 96 bins, frozen for all arms. Five final MSE evaluations on another 96 bins.',
                    guard='Exploratory: require mean paired squared-error reduction larger than one sample standard deviation divided by sqrt(96). Correlated bins preclude interpreting this as a confidence bound.',
                    construction='Same four-offset repair menu with inverse guaranteed, 50% clean paired scenes; new synthesis seeds on previously used recording sources.')
    (out/'protocol.json').write_text(json.dumps(protocol, indent=2))
    _, coords, _ = audio.spectrogram(np.ones(audio.RATE))
    lookup = {tuple(c):i for i,c in enumerate(coords)}
    rows = []
    for cohort, directory in cohorts.items():
        files = json.loads((root/directory/'manifest.json').read_text())
        for index, item in enumerate(files):
            noise = rep.rank.study.field.recorded(rep.data/item['filename'])
            if not np.any(noise):
                continue
            for seed in SEEDS:
                for j,(layout,gaps) in enumerate(rep.prior.query.layouts.items()):
                    scene = 3*index+j
                    rng = np.random.default_rng([seed, scene, 246])
                    x,_,start,end,sound = rep.rank.study.study.recording(seed, scene, 40, include_waveform=True, pair_gaps=gaps)
                    _,_,mag = audio.spectrogram(sound+noise*np.sqrt((sound@sound)/(noise@noise)))
                    y = np.rint(255*mag[[lookup[tuple(c)] for c in x]])/255
                    truth = (np.column_stack((start,end))[rng.permutation(4)]-audio.LOW)/audio.BAND
                    owner = rng.integers(4)
                    shift = rng.choice(study.SHIFTS)
                    for damaged in (False,True):
                        tracks = np.column_stack((truth, np.ones(4)))
                        if damaged:
                            tracks[owner,:2] += shift
                        row = evaluate(x,y,truth,tracks)
                        assert row['matches'][0] == 4-int(damaged)
                        rows.append(dict(cohort=cohort,source=item['src_file'],seed=seed,layout=layout,damaged=damaged,**row))
    (out/'results.json').write_text(json.dumps(rows))
    for cohort in cohorts:
        group = [r for r in rows if r['cohort']==cohort]
        for damaged in (True,False):
            sub = [r for r in group if r['damaged']==damaged]
            print(cohort, damaged, len(sub), {k:sum(r['matches'][r['choices'][k]] for r in sub) for k in sub[0]['choices']},flush=True)
    print(out)


if __name__ == '__main__':
    run()
