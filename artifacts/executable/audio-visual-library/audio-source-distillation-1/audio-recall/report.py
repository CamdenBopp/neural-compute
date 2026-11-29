"""Summarize the paired validation behavior with the exact six gradient-training targets."""
from pathlib import Path
import json
from hashlib import sha256

out=Path(__file__).resolve().parent
study=out.parent
def read(p):
    return json.loads(p.read_text())
def digest(p):
    return sha256(p.read_bytes()).hexdigest()

plan=read(study/"plan.json")
by_seed={j["spec"]["seed"]:j for j in plan["jobs"]}
manifest=read(study/"weight-transfer/corpus/manifest.json")
train=[r for r in manifest["inventory"] if r["split"]=="train"]
valid=[r for r in manifest["inventory"] if r["split"]=="valid"]
assert len(train)==6 and len(valid)==4
keys=lambda items:{tuple(by_seed[r["task_seed"]]["spec"]["codebook"][c] for c in "ABCD") for r in items}
assert len(keys(train))==6 and len(keys(valid))==4 and keys(train).isdisjoint(keys(valid))
train_ids={r["source_sha256"] for r in train}
targets=study/"weight-transfer/corpus/train.jsonl"
sources=[json.loads(line)["messages"][-1]["content"] for line in targets.read_text().splitlines()]
assert len(sources)==6 and all(src=="```c\n"+(Path(r["source"])/"candidate.c").read_text().rstrip()+"\n```" for src,r in zip(sources,train,strict=True))
base={r["seed"]:r["passed"] for r in read(study.parent/"base-audio-acquisition-1/results.json")}
with_source={r["seed"]:r["passed"] for r in read(study/"results.json")}
rows=[]
for actor in ("audio-7101","audio-7102"):
    assert digest(targets)==digest(study/"weight-transfer/adapters"/actor/"corpus/train.jsonl")
    audited=read(out/actor/"audit.json")
    for r in audited:
        seed=r["seed"]
        assert seed in {v["task_seed"] for v in valid}
        if r["accepted"]:
            assert all(r["acceptance_checks"]) and r["stress"]==[True]*5 and r["all_state_probes"]==[True]*2
            c=out/actor/"valid"/str(seed)/"attempt-0/candidate.c"
            assert digest(c) not in train_ids
        rows.append(dict(actor=actor,seed=seed,base=base[seed],base_source=with_source[seed],
                         trained=r["accepted"],identical_validation_source=r["identical_teacher_source"]))
lines=["# Can six audio programs teach the model to write another?","",
       "The frozen base, each final audio adapter and the source-assisted acquisition condition share four validation tasks and their original codebooks. Only acquisition displayed the example program. The six gradient-training codebooks and source hashes are disjoint from all four validation codebooks and targets. The validation examples were available for monitoring loss; the protocol fixed the final checkpoint in advance.","",
       "| Audio codebook | Base, no example | Base, example shown | Seed 7101, no example | Seed 7102, no example |","|---|---:|---:|---:|---:|"]
label=lambda b:"Pass" if b else "Fail"
for key in sorted(keys["task_seed"] for keys in valid):
    v=[r for r in rows if r["seed"]==key]
    lines.append("| "+" | ".join([str(key),*[label(b) for b in (v[0]["base"],v[0]["base_source"],v[0]["trained"],v[1]["trained"])]])+" |")
counts=[sum(r["trained"] for r in rows if r["actor"]==actor) for actor in ("audio-7101","audio-7102")]
lines+=["",f"The base passed {sum(base[r['task_seed']] for r in valid)}/4 without an example. With the example removed, the two adapters passed {counts[0]}/4 and {counts[1]}/4. Each accepted program passed thirteen decoded audio messages, including two messages exercising every symbol with both incoming states. No accepted source exactly matched any of the six training programs.","",
        "The requests use the same four-bit encoding rule, source interface, renderer and prompt style as training. This is evidence that changing the weights enabled reuse within that setting. The visual comparison on eight other codebooks showed no aggregate gain. The matched fresh audio and visual study holds the computational requirements and prompt wording constant apart from the renderer sentence.","",
        "[Seed 7101 verified outputs](audio-7101/audit.json) · [Seed 7102 verified outputs](audio-7102/audit.json) · [Visual comparison](../weight-transfer/RESULTS.md) · [Fresh paired protocol](../../width-curriculum-1/paired-audio/PROTOCOL.md)"]
(out/"RESULTS.md").write_text("\n".join(lines)+"\n")
(out/"paired.json").write_text(json.dumps(rows,indent=2)+"\n")
