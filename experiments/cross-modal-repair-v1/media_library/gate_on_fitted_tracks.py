"""Apply frozen edit policies jointly to naturally occurring errors of the fitter."""
import argparse
import itertools
import json
import tempfile
from pathlib import Path

import numpy as np

from . import abstain_repair as gate

prior=gate.prior
ROOT=prior.ROOT
ORDERS=prior.study.base.ORDERS


def match(paths,truth,tolerance):
    cost=abs(paths[:,None]-truth).mean(2)
    assigned=cost[np.arange(4),ORDERS]
    totals=(assigned<=tolerance).sum(1)
    # Pick the lowest-error assignment among maximum-cardinality assignments.
    best=np.argmin(np.where(totals==totals.max(),assigned.sum(1),np.inf))
    return assigned[best]<=tolerance


def run(audit=False, export_training=False, proposal_test=None):
    out=Path(tempfile.mkdtemp(prefix='gate-on-fits-',dir=ROOT))
    cohorts=dict(shifted=('fitted-track-verifier-oipsjwwv','repair-category-shift-e3un_esn'),
                 environmental=('component-replication-5lkpreos','floor-holdout-hghul_du'))
    if export_training or proposal_test is not None:
        cohorts["third"]=("phase-third-cohort-mg2awel1","nomination-holdout-eeq6qh14")
    protocol=dict(cohorts=cohorts,primary='Frozen learned gate vs unguarded visual and untouched fits, joint one-to-one 10 Hz matches; secondary 25 Hz, clean components with proposed edits and edits vetoed.',
                  definition='Incumbent component counted clean if assigned within 10 Hz under maximum-cardinality matching, with minimum total error as tie-break. Final evaluation rematches all four components. Every component is assessed separately and all accepted edits applied simultaneously.',
                  limitations='Existing cached fits on known four-linear-sweep foregrounds in real backgrounds. No injected damage. No phase verifier or retuning. Gate development used distinct sources.')
    if audit:
        protocol['followup']='Using truth for diagnosis only, compute best subset of proposed visual edits and best joint choice over all 625 combinations. Compare individual proposed edit to incumbent holding other three paths fixed.'
    (out/'protocol.json').write_text(json.dumps(protocol,indent=2))
    with np.load(ROOT/'factorial-routing-tkhgdgli/weights.npz') as f:
        visual=[f['visual'+str(i)] for i in range(4)]
    with np.load(ROOT/'abstain-repair-jmcml9f4/weights.npz') as f:
        weights=dict(f)
    profile=prior.study.lessons()[1]['visual']
    E=prior.edits(prior.TIMES,profile)
    t=np.linspace(0,1,101)
    dense=prior.edits(t,profile)
    results=[]
    rep=prior.study.base.study.rep
    for cohort,(fits,manifest) in cohorts.items():
        records=json.loads((ROOT/manifest/'manifest.json').read_text())
        by_source={r['src_file']:(i,r) for i,r in enumerate(records)}
        noise={s:rep.rank.study.field.recorded(rep.data/r['filename']) for s,(_,r) in by_source.items() if not r['silent']}
        for row in json.loads((ROOT/fits/'results.json').read_text()):
            source,seed,layout=row['source'],row['seed'],row['layout']
            scene=3*by_source[source][0]+list(rep.prior.query.layouts).index(layout)
            _,_,start,end,sound=rep.rank.study.study.recording(seed,scene,40,include_waveform=True,pair_gaps=rep.prior.query.layouts[layout])
            bg=noise[source]
            _,coords,mag=prior.audio.spectrogram(sound+bg*np.sqrt((sound@sound)/(bg@bg)))
            ts=np.unique(coords[:,0])
            fs=prior.audio.LOW+prior.audio.BAND*np.unique(coords[:,1])
            spec=mag.reshape(len(ts),len(fs))
            hi=np.searchsorted(ts,prior.TIMES)
            w=((prior.TIMES-ts[hi-1])/(ts[hi]-ts[hi-1]))[:,None]
            slices=(1-w)*spec[hi-1]+w*spec[hi]
            ends=prior.audio.LOW+prior.audio.BAND*np.asarray(row['coords'])[:,:2]
            observations=[]
            for center in ends[:,:1]+np.diff(ends)*prior.TIMES:
                strip=np.array([np.interp(c+prior.OFFSETS,fs,column) for c,column in zip(center,slices,strict=True)])
                observations.append(prior.evidence(np.rint(255*strip)/255))
            obs=np.array(observations)
            actions=np.array([prior.classify(x,visual) for x in obs])
            # gate.inputs also validates that its recovered scores reproduce these actions.
            examples=[dict(features=x,label=0,choices=dict(visual=int(a))) for x,a in zip(obs,actions,strict=True)]
            _,_,features=gate.inputs(examples,visual,E)
            score=(features-weights['mean'])/weights['scale']@weights['w']+weights['bias']
            policies=dict(untouched=np.zeros(4,int),visual=actions,learned=np.where(score>=weights['learned_cut'],actions,0),
                          margin=np.where(features[:,0]>=weights['margin_cut'],actions,0),
                          template=np.argmin(((obs[:,None]-E)**2).mean(2),axis=1))
            paths=ends[:,:1]+np.diff(ends)*t
            truth=start[:,None]+(end-start)[:,None]*t
            clean=match(paths,truth,10)
            hits={k:[int(match(paths+dense[a],truth,tol).sum()) for tol in (10,25)] for k,a in policies.items()}
            assert hits['untouched']==row['hits'][0]
            diagnostic={}
            if audit:
                residual=np.abs((paths[:,None,:]+dense[None,:,:])[:,:,None,:]-truth).mean(3)
                def score(picks):
                    matrix=residual[np.arange(4),picks]
                    return (matrix[:,np.arange(4),ORDERS]<=10).sum(2).max(1)
                menus=np.array(list(itertools.product(range(5),repeat=4)))
                subsets=np.array(list(itertools.product((0,1),repeat=4)))*actions
                single=score(np.eye(4,dtype=int)*actions)-hits['untouched'][0]
                diagnostic=dict(all_ceiling=int(score(menus).max()),veto_ceiling=int(score(subsets).max()),single_delta=single.tolist())
                assert diagnostic['all_ceiling']>=diagnostic['veto_ceiling']>=max(hits['untouched'][0],hits['visual'][0])
            if export_training:
                from .consequence_gate import waveform_features
                diagnostic.update(features=features.tolist(),
                                  phase=waveform_features(ends,actions,profile,sound+bg*np.sqrt((sound@sound)/(bg@bg))).tolist(),
                                  subset10=score(subsets).tolist(),
                                  subset25=[int(match(paths+dense[a],truth,25).sum()) for a in subsets])
            if proposal_test is not None:
                diagnostic['proposal_test']=proposal_test(ends,obs,actions,truth,profile,
                                                          sound+bg*np.sqrt((sound@sound)/(bg@bg)))
            results.append(dict(**diagnostic,cohort=cohort,source=source,seed=seed,layout=layout,clean=clean.tolist(),
                                actions={k:a.tolist() for k,a in policies.items()},hits=hits))
    assert len(results)==(450 if export_training or proposal_test is not None else 342)
    (out/'results.json').write_text(json.dumps(results))
    summary={}
    for cohort in cohorts:
        group=[r for r in results if r['cohort']==cohort]
        clean=np.array([r['clean'] for r in group])
        table={}
        for k in group[0]['actions']:
            edits=np.array([r['actions'][k] for r in group])!=0
            table[k]=dict(matches=np.sum([r['hits'][k] for r in group],axis=0).tolist(),edits=int(edits.sum()),clean_edits=int((clean&edits).sum()))
        summary[cohort]=table
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(out,summary)
    return out


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--audit',action='store_true')
    run(parser.parse_args().audit)
