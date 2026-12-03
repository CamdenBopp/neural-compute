"""Evaluate the frozen verification rule on errors made by the acoustic fitter."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import tempfile

import numpy as np

from . import refit_repair_verifier as verifier
from .audit_split_precision import counts

rep = verifier.study.replication
audio = verifier.audio
SEEDS = (81709, 81710)


def evaluate_file(job):
    index, record = job
    noise = rep.rank.study.field.recorded(rep.data / record['filename'])
    assert np.any(noise)
    _, grid, _ = audio.spectrogram(np.ones(audio.RATE))
    lookup = {tuple(c): i for i,c in enumerate(grid)}
    nets = rep.prior.query.replicate.checkpoints()
    rows = []
    for seed in SEEDS:
        for j,(layout,gaps) in enumerate(rep.prior.query.layouts.items()):
            scene = 3*index+j
            x,_,start,end,sound = rep.rank.study.study.recording(seed, scene, 40, include_waveform=True, pair_gaps=gaps)
            _,_,mag = audio.spectrogram(sound+noise*np.sqrt((sound@sound)/(noise@noise)))
            y = np.rint(255*mag[[lookup[tuple(c)] for c in x]])/255
            incumbent = rep.rank.study.study.repair.build(x[:192], y[:192], nets[scene%3], seed, scene)
            # Verifier choices are computed from measurements alone. Replace its
            # stable-ID diagnostic with permutation-invariant fit evaluation.
            truth = (np.column_stack((start,end))-audio.LOW)/audio.BAND
            out = verifier.evaluate(x, y, truth, incumbent)
            pool = verifier.study.trials(incumbent)
            hits = [counts(p,start,end) for p in pool]
            rows.append(dict(seed=seed,source=record['src_file'],layout=layout,hits=hits,
                             coords=incumbent.tolist(),ids=out['ids'],choices=out['choices']))
    return rows


def summarize(rows):
    values = {}
    for arm in ['incumbent','fixed','fixed_guard','refit','refit_guard','shortlist_ceiling','pool_ceiling']:
        result = []
        for row in rows:
            hits = np.array(row['hits'])
            ids = row['ids']
            if arm == 'incumbent':
                value = hits[0]
            elif arm == 'pool_ceiling':
                value = hits.max(0)
            elif arm == 'shortlist_ceiling':
                value = hits[ids].max(0)
            else:
                value = hits[ids[row['choices'][arm]]]
            result.append(value)
        values[arm] = np.asarray(result)
    summary = {k:v.sum(0).tolist() for k,v in values.items()}
    primary = (values['refit_guard']-values['fixed'])[:,0]
    for field in ('source','seed','layout'):
        summary[field] = {str(key):int(primary[[r[field]==key for r in rows]].sum()) for key in sorted({r[field] for r in rows})}
    return summary


def run():
    root = rep.prior.root
    out = Path(tempfile.mkdtemp(prefix='fitted-track-verifier-',dir=root))
    protocol = dict(seeds=SEEDS, cohort='repair-category-shift-e3un_esn',
                    primary='Total distinct 10 Hz matches of refit_guard minus fixed on fitter-generated incumbents. Source-paired with seed and layout breakdown.',
                    task='27 non-silent archived backgrounds, fresh synthetic mixtures. Frozen four-step fitter on first 192 bins. Same 16 single-track translations, top four edits on 96 bins and final audit on another 96. No artificial damage or guaranteed inverse.',
                    controls='Untouched incumbent, fixed_guard, refit, ceiling on shortlist and on full pool. Also report 25 Hz one-to-one matches. No verifier retuning.')
    (out/'protocol.json').write_text(json.dumps(protocol,indent=2))
    files = json.loads((root/protocol['cohort']/'manifest.json').read_text())
    jobs = [(i,r) for i,r in enumerate(files) if not r['silent']]
    with ProcessPoolExecutor(max_workers=4) as workers:
        rows = [r for group in workers.map(evaluate_file,jobs) for r in group]
    assert len(rows)==len({(r['source'],r['seed'],r['layout']) for r in rows})==162
    (out/'results.json').write_text(json.dumps(rows))
    summary = summarize(rows)
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(out,summary)


if __name__=='__main__':
    run()
