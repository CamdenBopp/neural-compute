"""Replay PCM evidence and quantify the exact paired token budget before fitting."""
from pathlib import Path
import json
from mlx_lm.utils import load_tokenizer
from mlx_lm.tuner.datasets import ChatDataset
from executable.corpus import inspect_corpus
from executable.controller_transfer import MODEL,sha
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
fixed=out.parent/"audio-source-distillation-1/weight-transfer/corpus"
def read(path):
    return json.loads(path.read_text())
model=read(MODEL)
tokenizer=load_tokenizer(model["path"],eos_token_ids=read(Path(model["path"])/"config.json").get("eos_token_id"))
man=read(out/"corpus/manifest.json")
inspect_corpus(out/"corpus",man)
report={}
for split in ("train","valid"):
    rows=[[json.loads(l) for l in (folder/f"{split}.jsonl").read_text().splitlines()] for folder in (fixed,out/"corpus")]
    target_counts=[]
    input_counts=[]
    for rowset in rows:
        dataset=ChatDataset(rowset,tokenizer,mask_prompt=True)
        lengths=[(len(ids),offset) for ids,offset in (dataset.process(row) for row in rowset)]
        assert all(0<offset<n<=4096 for n,offset in lengths)
        target_counts.append([n-offset for n,offset in lengths])
        input_counts.append([offset for n,offset in lengths])
    cases=[r for r in man["inventory"] if r["split"]==split]
    checks=0
    for r in cases:
        work=Path(r["source"])
        assert sha(work/"candidate.c")==r["source_sha256"] and sha(Path(r["parent_source"]))==r["parent_sha256"]
        spec=read(work/"spec.json")
        evidence=read(work/"checks.json")
        for i,msg in enumerate(evidence["messages"]):
            case=work/f"message-{i}"
            verdict=verify(case,spec,msg,read(case/"result.json"))
            assert verdict==read(case/"verification.json") and verdict["passed"]
            checks+=1
    report[split]=dict(fixed_targets=target_counts[0],mixed_targets=target_counts[1],
                       fixed_prompt_tokens=input_counts[0],mixed_prompt_tokens=input_counts[1],pcm_verified=checks)
(out/"corpus-audit.json").write_text(json.dumps(report,indent=2)+"\n")
print(report)
