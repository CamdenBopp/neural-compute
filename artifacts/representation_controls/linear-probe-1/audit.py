"""Replay fits and break code/target correspondence while holding demonstrations fixed."""
from collections import defaultdict
import json
from pathlib import Path
import numpy as np
from representation_controls.linear_probe import OUT,SOURCE,OUTPUT_SCALE,sha,context

def read(path):
    return json.loads(path.read_text())
plan=read(SOURCE/"plan.json")
data=np.load(SOURCE/"features.npz",allow_pickle=False)
targets=data["targets"].astype(float)*OUTPUT_SCALE
records=read(OUT/"results.json")["results"]
assert len(records)==len({(r["scenario"],r["view"],r["mode"],r["seed"]) for r in records})==44
rows=plan["rows"]
summary=[]
for r in records:
    scenario,kind,mode,seed=[r[k] for k in ("scenario","view","mode","seed")]
    path=OUT/f"{scenario}-{kind}-{mode}-{seed}.npz"
    assert sha(path)==r["fit_sha256"]
    fit=np.load(path,allow_pickle=False)
    x=context(data,kind,mode,seed)
    indices=fit["test_indices"]
    ref=[i for i,t in enumerate(rows) if t["split"]=="test" and (scenario=="all" or t["optimization"]=="Oz")]
    assert np.array_equal(indices,ref)
    pred=(x[indices]@fit["weights"]+fit["bias"])@fit["basis"].T
    assert np.allclose(pred,fit["predictions"],rtol=0,atol=1e-10)
    y=targets[indices]
    assert np.isclose(np.mean((pred-y)**2)**.5,r["rmse"])
    assert np.mean(np.rint(pred)==y)==r["rounded_exact"]
    matched=defaultdict(list)
    for pos,i in enumerate(indices):
        t=rows[i]
        matched[t["family_id"],t["variant"],t["optimization"]].append(pos)
    errors=[]
    correct=[]
    for positions in matched.values():
        assert len(positions)==3
        support=data["support"][indices[positions]]
        assert np.array_equal(support,np.repeat(support[:1],3,axis=0))
        # Evaluate all nine pairings; this is the uniform-permutation expectation.
        off=pred[positions,None,:]-y[None,positions,:]
        errors.append(np.mean(off**2))
        correct.append(np.mean(np.rint(pred[positions,None,:])==y[None,positions,:]))
    randomized_mse=float(np.mean(errors))
    if mode=="io_only":
        assert np.isclose(randomized_mse,r["rmse"]**2)
        assert np.isclose(randomized_mse,218/9,atol=1e-5)
    by_family={}
    for family in sorted({rows[i]["family_id"] for i in indices}):
        positions=[k for k,i in enumerate(indices) if rows[i]["family_id"]==family]
        by_family[family]=float(np.mean((pred[positions]-y[positions])**2)**.5)
    summary.append(dict(scenario=scenario,view=kind,mode=mode,seed=seed,rmse=r["rmse"],exact=r["rounded_exact"],
                        shuffled_rmse=randomized_mse**.5,shuffled_exact=float(np.mean(correct)),by_family=by_family))
(OUT/"audit.json").write_text(json.dumps(summary,indent=2)+"\n")
for r in summary:
    if r["mode"]=="code_and_io":
        print(r["scenario"],r["view"],r["seed"],*[round(r[k],2) for k in ("rmse","shuffled_rmse","exact")])
