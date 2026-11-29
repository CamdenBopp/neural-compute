"""Controlled representation ablations using the frozen ARM64 linear probe."""
import json
from collections import defaultdict
from pathlib import Path
import re
import numpy as np
from representation_controls import linear_probe as probe
from representation_controls.features import lexical,encode,view_tokens
from representation_controls.corpus import sha

out=Path(__file__).resolve().parent
source=probe.SOURCE
corpus=source.parent/"aligned-1"
plan=json.loads((source/"plan.json").read_text())
vocab=json.loads((source/"vocabulary.json").read_text())
raw=np.load(source/"features.npz",allow_pickle=False)
original=probe.OUT
imm=re.compile(r"#(-?(?:0x[0-9a-fA-F]+|[0-9]+))\b")
def tokens(view,arm):
    ins=view["decoded_instructions"]
    if arm=="intact":
        return view_tokens(view,"decoded")
    if arm=="literal_multiset":
        values=sorted((v for i in ins for v in imm.findall(i["operands"])),key=lambda x:(int(x,0),x))
        return lexical(" ".join("#"+v for v in values) or "#")
    if arm=="masked":
        ins=[dict(i,operands=imm.sub("#",i["operands"])) for i in ins]
    elif arm=="mnemonics":
        ins=[dict(i,operands="") for i in ins]
    elif arm=="sorted_lines":
        ins=sorted(ins,key=lambda i:(i["mnemonic"],i["operands"]))
    else:
        raise ValueError(arm)
    return view_tokens({"decoded_instructions":ins},"decoded")

assert sha(source/"features.npz")==plan["features_sha256"] and sha(source/"vocabulary.json")==plan["vocabulary_sha256"]
views=[json.loads((corpus/r["id"]/"views.json").read_text()) for r in plan["rows"]]
baselines=json.loads((original/"results.json").read_text())["results"]
base={(r["scenario"],r["mode"],r["seed"]):r for r in baselines if r["view"]=="decoded" or r["mode"]=="io_only"}
report=[]
for arm in ("intact","literal_multiset","masked","mnemonics","sorted_lines"):
    folder=out/arm
    folder.mkdir()
    arrays=[encode(tokens(v,arm),vocab) for v in views]
    lengths=np.array([len(a) for a in arrays],np.int32)
    matrix=np.zeros((len(arrays),int(max(lengths))),np.int32)
    for i,a in enumerate(arrays):
        matrix[i,:len(a)]=a
    if arm=="intact":
        np.testing.assert_array_equal(matrix,raw["tokens_decoded"])
    data={k:raw[k] for k in ("support","targets","query_x")}
    data.update(tokens_decoded=matrix,lengths_decoded=lengths)
    np.savez_compressed(folder/"features.npz",**data)
    (folder/"plan.json").write_text(json.dumps(dict(rows=plan["rows"],features_sha256=sha(folder/"features.npz"))))
    probe.SOURCE=probe.OUT=folder
    probe.VIEWS=("decoded",)
    probe.main()
    records=json.loads((folder/"results.json").read_text())["results"]
    for r in records:
        if arm=="intact" or r["mode"]=="io_only":
            b=base[r["scenario"],r["mode"],r["seed"]]
            for metric in ("rmse","rounded_exact","validation_rmse"):
                assert abs(r[metric]-b[metric])<1e-9
    for scenario in ("all","unseen_Oz"):
        groups=defaultdict(list)
        for i,row in enumerate(plan["rows"]):
            if row["split"]=="test" and (scenario=="all" or row["optimization"]=="Oz"):
                groups[row["family_id"],row["variant"],row["optimization"]].append(i)
        distinct=[len({tuple(arrays[i]) for i in g}) for g in groups.values()]
        assert all(len(g)==3 for g in groups.values())
        report.append(dict(arm=arm,scenario=scenario,groups=len(groups),fully_distinct=sum(n==3 for n in distinct),
                           oracle_exact_ceiling=sum(distinct)/(3*len(groups)),
                           fits=[r for r in records if r["scenario"]==scenario]))
(out/"comparison.json").write_text(json.dumps(report,indent=2)+"\n")
