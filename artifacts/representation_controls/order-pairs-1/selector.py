import json
from pathlib import Path
import numpy as np

out=Path(__file__).resolve().parent
corpus=json.loads((out/"corpus.json").read_text())
xs=np.arange(256)
indices=np.setdiff1d(xs,[0,64,128,192])
records=[]
for family in corpus:
    for build in family["variants"]:
        ins=build["instructions"]
        operands={op["mnemonic"]:int(op["operands"].rsplit("#",1)[1],0) for op in ins if "#" in op["operands"]}
        plus=operands["add"]
        mask=operands["and"]
        choices=np.stack([np.bitwise_and(xs+plus,mask),np.bitwise_and(xs,mask)+plus])
        y=np.array(build["outputs"])
        assert np.all(choices[0,[0,64,128,192]]==choices[1,[0,64,128,192]])
        records.append(dict(split=family["split"],code=bytes.fromhex(build["bytes"]),first=ins[0]["mnemonic"],
                            choices=choices,y=y))
train=[i for i,r in enumerate(records) if r["split"]=="train"]
test=[i for i,r in enumerate(records) if r["split"]=="test"]
labels=[]
for i in train:
    r=records[i]
    match=np.all(r["choices"]==r["y"],axis=1)
    assert match.sum()==1
    labels.append(1. if match[1] else -1.)
scores={}
for mode in ("no_order","sorted_words","ordered_bytes","first_opcode"):
    x=np.zeros((len(records),12*256))
    for i,r in enumerate(records):
        code=r["code"]
        if mode=="sorted_words":
            code=b"".join(sorted(code[k:k+4] for k in (0,4,8)))
        if mode in ("sorted_words","ordered_bytes"):
            x[i,256*np.arange(12)+np.frombuffer(code,np.uint8)]=1.
        elif mode=="first_opcode":
            x[i,int(r["first"]=="and")]=1.
    xt=x[train]
    weights=xt.T@np.linalg.solve(xt@xt.T+np.eye(len(train)),labels)
    decisions=(x[test]@weights>1e-10).astype(int)
    successes=[]
    sensitive=[]
    correct_programs=0
    for i,choice in zip(test,decisions):
        r=records[i]
        correct=r["choices"][choice]==r["y"]
        diff=r["choices"][0]!=r["choices"][1]
        successes.extend(correct[indices])
        sensitive.extend(correct[diff])
        correct_programs+=int(all(correct))
    scores[mode]=dict(exact=int(sum(successes)),queries=len(successes),sensitive_exact=int(sum(sensitive)),
                      sensitive_queries=len(sensitive),programs_correct=correct_programs,programs=len(test))
    np.savez_compressed(out/f"{mode}.npz",weights=weights,test=test,decisions=decisions)
print(scores)
(out/"selector-results.json").write_text(json.dumps(scores,indent=2)+"\n")
