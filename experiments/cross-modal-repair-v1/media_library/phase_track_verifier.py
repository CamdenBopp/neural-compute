"""Compare phase-preserving and phase-discarding scores on identical excerpts."""
import json
import tempfile
from pathlib import Path

import numpy as np

from . import local_track_nominations as local

study = local.study
ROOT = local.prior.ROOT


def block_scores(p, indices, mix):
    t = indices[:, :, None] / study.audio.RATE
    freq = study.audio.LOW + study.audio.BAND*p[:,0]
    slope = study.audio.BAND*(p[:,1]-p[:,0])
    phase = 2*np.pi*(freq*t + slope*t*t/2)
    design = np.concatenate([np.cos(phase),np.sin(phase)],axis=2)
    losses = []
    for x,segment in zip(design,mix[indices],strict=True):
        weights = np.linalg.lstsq(x[:128],segment[:128],rcond=1e-5)[0]
        pred = x[128:] @ weights
        observed = segment[128:]
        # Same fit and samples. Parseval gives waveform MSE for complex FFT error.
        a,b = np.fft.fft(pred,norm='ortho'),np.fft.fft(observed,norm='ortho')
        phase_loss = np.mean(abs(a-b)**2)
        np.testing.assert_allclose(phase_loss,np.mean((pred-observed)**2))
        losses.append([phase_loss,np.mean((abs(a)-abs(b))**2)])
    return np.array(losses)


def run(pairs=None):
    out = Path(tempfile.mkdtemp(prefix='phase-track-verifier-',dir=ROOT))
    pairs = pairs or {'shifted':('local-nominations-4zahneqs','fitted-track-verifier-oipsjwwv','repair-category-shift-e3un_esn'),
             'environmental':('local-nominations-ceez0n_w','component-replication-5lkpreos','floor-holdout-hghul_du')}
    protocol = dict(cohorts=pairs,primary='10 Hz selected matches for complex vs magnitude-only FFT error, component-diverse shortlist. Same four blocks, same fitted coefficients and best-candidate acceptance guard. Report both cohorts separately.',
                    method='Four nonoverlapping excerpts of 256 samples near 12.5,37.5,62.5,87.5 percent of the mixture. In each, fit linear sine and cosine coefficients on first half and predict the second half. Retain incumbent unless paired mean block gain exceeds one block standard error. Threshold is a heuristic.',
                    secondary='Ungated decisions and global-error shortlist; published spectrogram guard uses a different observation budget. Neither arm receives clean foreground audio.')
    (out/'protocol.json').write_text(json.dumps(protocol,indent=2))
    indices = (np.arange(4)[:,None]*2000+1000)+np.arange(-128,128)
    results = []
    for cohort,(nom, fits, manifest) in pairs.items():
        shortlist = json.loads((ROOT/nom/'results.json').read_text())
        fitted = json.loads((ROOT/fits/'results.json').read_text())
        files = json.loads((ROOT/manifest/'manifest.json').read_text())
        bysource = {r['src_file']:(i,r) for i,r in enumerate(files)}
        noise = {s:study.rep.rank.study.field.recorded(study.rep.data/r['filename']) for s,(_,r) in bysource.items() if not r['silent']}
        key = lambda r:(r['source'],r['seed'],r['layout'])
        fits_by_key = {key(r):r for r in fitted}
        for row in shortlist:
            source,seed,layout = key(row)
            fit = fits_by_key[key(row)]
            idx = 3*bysource[source][0] + list(study.rep.prior.query.layouts).index(layout)
            _,_,_,_,sound = study.rep.rank.study.study.recording(seed,idx,40,include_waveform=True,pair_gaps=study.rep.prior.query.layouts[layout])
            background = noise[source]
            mixture = sound+background*np.sqrt((sound@sound)/(background@background))
            pool = study.verifier.study.trials(np.asarray(fit['coords']))
            hits = np.asarray(fit['hits'])
            arms = {}
            for name in ('per_component','global_error'):
                ref = row['arms'][name]
                ids = np.array(ref['ids'])
                scores = np.array([block_scores(pool[k],indices,mixture) for k in ids])
                choices = {}
                for col,method in enumerate(('phase','magnitude')):
                    error = scores[:,:,col]
                    best = int(np.argmin(error.mean(1)))
                    gain = error[0]-error[best]
                    keep = best if gain.mean()>gain.std(ddof=1)/2 else 0
                    for rule,k in [(method,best),(method+'_guard',keep)]:
                        choices[rule] = hits[ids[k]].tolist()
                arms[name] = dict(scores=scores.tolist(),selected=choices,incumbent=hits[0].tolist(),spectrogram=ref['selected'])
            results.append(dict(cohort=cohort,source=source,seed=seed,layout=layout,arms=arms))
    assert len(results)==len({(r['cohort'],r['source'],r['seed'],r['layout']) for r in results})
    (out/'results.json').write_text(json.dumps(results))
    totals = {}
    for cohort in pairs:
        totals[cohort] = {}
        for arm in results[0]['arms']:
            group = [r['arms'][arm] for r in results if r['cohort']==cohort]
            metrics = {k:np.sum([a['selected'][k] for a in group],axis=0).tolist() for k in group[0]['selected']}
            for k in ('spectrogram','incumbent'):
                metrics[k] = np.sum([a[k] for a in group],axis=0).tolist()
            totals[cohort][arm] = metrics
    (out/'summary.json').write_text(json.dumps(totals,indent=2))
    print(out,totals)


if __name__=='__main__':
    run()
