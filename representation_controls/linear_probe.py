"""Fixed-budget ridge baselines for the grouped ARM64 representation corpus."""
import json
from pathlib import Path
import numpy as np
from representation_controls.corpus import sha
from representation_controls.features import inputs, VIEWS, OUTPUT_SCALE, VOCABULARY_SIZE

SOURCE = Path("artifacts/representation_controls/features-1")
OUT = Path("artifacts/representation_controls/linear-probe-1")
LAMBDAS = (1., .1, .001, .00001, .00000001)

def context(data, kind, mode, seed):
    support, tokens, lengths = inputs(data, np.arange(len(data["targets"])), kind, mode)
    hashed = np.zeros((len(support), 256))
    if mode != "io_only":
        rng = np.random.default_rng(seed)
        salts = rng.integers(0, 2**32, (3, VOCABULARY_SIZE), dtype=np.uint32)
        for i, n in enumerate(lengths):
            seq = tokens[i, :n]
            for width in range(1, min(3, n)+1):
                size = n-width+1
                key = salts[0, seq[:size]].copy()
                for offset in range(1,width):
                    key ^= salts[offset, seq[offset:offset+size]]
                bins = key % 256
                signs = np.where((key >> 31) == 0, 1., -1.)
                hashed[i] += np.bincount(bins, weights=signs, minlength=256)
        norms = np.linalg.norm(hashed, axis=1, keepdims=True)
        hashed /= np.maximum(norms, 1.)
    return np.column_stack((support.reshape(len(support),-1), hashed))

def main():
    plan = json.loads((SOURCE/"plan.json").read_text())
    assert sha(SOURCE/"features.npz") == plan["features_sha256"]
    rows = plan["rows"]
    data = np.load(SOURCE/"features.npz", allow_pickle=False)
    y = data["targets"].astype(np.float64)*OUTPUT_SCALE
    q = np.column_stack((np.ones(y.shape[1]),data["query_x"].ravel()))
    # Orthonormal coordinates for the space of affine query functions.
    basis,_ = np.linalg.qr(q)
    splits = np.array([r["split"] for r in rows])
    opts = np.array([r["optimization"] for r in rows])
    results = []
    for seed in (104729,130363):
        for kind,mode in [("raw","io_only"),*((v,m) for v in VIEWS for m in ("code_only","code_and_io"))]:
            x = context(data,kind,mode,seed)
            for scenario in ("all","unseen_Oz"):
                fit_mask = np.ones(len(x),bool) if scenario=="all" else opts!="Oz"
                eval_mask = np.ones(len(x),bool) if scenario=="all" else opts=="Oz"
                train = np.flatnonzero((splits=="train") & fit_mask)
                valid = np.flatnonzero((splits=="validation") & fit_mask)
                test = np.flatnonzero((splits=="test") & eval_mask)
                mean_x = x[train].mean(axis=0)
                target = y[train] @ basis
                mean_y = target.mean(axis=0)
                u,s,vt = np.linalg.svd(x[train]-mean_x,full_matrices=False)
                coeff = u.T @ (target-mean_y)
                candidates=[]
                for reg in LAMBDAS:
                    weights = vt.T @ ((s/(s*s+reg))[:,None]*coeff)
                    pred = ((x[valid]-mean_x) @ weights+mean_y) @ basis.T
                    candidates.append((float(np.mean((pred-y[valid])**2)),reg,weights))
                mse,reg,weights=min(candidates,key=lambda c:c[0])
                bias=mean_y-mean_x @ weights
                pred=(x[test]@weights+bias) @ basis.T
                error=pred-y[test]
                groups={}
                for pos,index in enumerate(test):
                    groups.setdefault(rows[index]["semantic_id"],[]).append(pos)
                variation=[np.mean(np.var(pred[pos],axis=0)) for pos in groups.values()]
                condition=f"{scenario}-{kind}-{mode}-{seed}"
                np.savez_compressed(OUT/f"{condition}.npz", weights=weights,bias=bias,basis=basis,
                                    test_indices=test,predictions=pred,per_build_rmse=np.sqrt(np.mean(error**2,axis=1)))
                results.append(dict(scenario=scenario,view=kind,mode=mode,seed=seed,lambda_selected=reg,
                                    validation_rmse=mse**.5,rmse=float(np.mean(error**2)**.5),
                                    rounded_exact=float(np.mean(np.rint(pred)==y[test])),
                                    within_function_rms=float(np.mean(variation)**.5),train=len(train),
                                    validation=len(valid),test=len(test),fit_sha256=sha(OUT/f"{condition}.npz")))
    (OUT/"results.json").write_text(json.dumps(dict(results=results,features_sha256=plan["features_sha256"],
                                            program_sha256=sha(Path(__file__))),indent=2)+"\n")

if __name__=="__main__":
    main()
