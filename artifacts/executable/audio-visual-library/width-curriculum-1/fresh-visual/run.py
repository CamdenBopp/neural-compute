"""Reserve and score independent source-free visual tasks using the original task distribution."""
from pathlib import Path
import json
import sys
from executable import experiment
from executable.controller_transfer import MODEL,sha
from executable.model import CodeModel
from executable.prompts import extract_final
from executable.tasks import task
from executable.topology_transfer import variants,messages,acceptance,compile_candidate
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
mixed=out.parent
lab=mixed.parent
fixed=lab/"audio-source-distillation-1/weight-transfer"
def read(p):
    return json.loads(p.read_text())
def save(p,data):
    with p.open("x") as f:
        json.dump(data,f,indent=2)
        f.write("\n")
def book(spec):
    return tuple(spec["codebook"][c] for c in "ABCD")

def prepare():
    primary=read(lab/"weight-transfer-1/plan.json")
    seen={book(j["spec"]) for j in primary["jobs"]}
    for p in Path("artifacts/executable").rglob("spec.json"):
        s=read(p)
        if s.get("kind")=="invented":
            seen.add(book(s))
    for r in read(mixed/"partitions.json"):
        seen.update(tuple(r[k][c] for c in "ABCD") for k in ("original","modified"))
    jobs=[]
    for kind,start in (("neutral-four",221000),("neutral-variable",222000)):
        counts={False:0,True:0}
        for seed in range(start,start+1000):
            s=variants(task("invented",seed,"visual"))[kind]
            same=s["symbol_gap_ms"]==83
            if counts[same]>=2 or book(s) in seen or len({w.count("1")%2 for w in book(s)})<2:
                continue
            dev,sealed,bound=acceptance(s,{kind:s})
            jobs.append(dict(spec=s,kind=kind,dev=dev,sealed=sealed,bound=bound,chat=messages(s,kind)))
            counts[same]+=1
            seen.add(book(s))
            if sum(counts.values())==4:
                break
    assert len(jobs)==8
    save(out/"plan.json",dict(jobs=jobs,model_sha=sha(MODEL),backend=primary["backend"],backend_sha=primary["backend_sha"],
                               actors=["base","fixed-7101","fixed-7102","mixed-7101","mixed-7102"]))

def run(actor, cohort_roots=None):
    plan=read(out/"plan.json")
    assert actor in plan["actors"] and sha(MODEL)==plan["model_sha"]
    backend=Path(plan["backend"])
    assert sha(backend)==plan["backend_sha"]
    adapter=None
    if actor!="base":
        cohort,seed=actor.split("-")
        assert (out/"base/results.json").is_file()
        roots={"fixed":fixed,"mixed":mixed} if cohort_roots is None else cohort_roots
        root=roots[cohort]
        adapter=root/"adapters"/f"audio-{seed}"
        assert read(adapter/"status.json")["returncode"]==0
    digest=sha(adapter/"adapters.safetensors") if adapter else None
    model=CodeModel(str(MODEL),str(adapter) if adapter else None)
    experiment.verify=verify
    experiment.extract=extract_final
    rows=[]
    for j in plan["jobs"]:
        spec=j["spec"]
        seed=spec["seed"]
        case=out/actor/str(seed)
        assert not case.exists()
        experiment.compile_program=lambda c,l,d:compile_candidate(c,l,d,spec,backend.read_text())
        experiment.evaluation_messages=lambda *_:(j["dev"],j["sealed"])
        trial=experiment.trial(model,spec,case,seed,attempts=1,temperature=0,starting_messages=j["chat"],
                               generation_seed=98001,evaluation_profile="fresh-width-transfer",evaluation_policy_id="source-free",
                               components=[dict(backend=sha(backend),source=None)])
        a=case/"attempt-0"
        g=read(a/"generation.json")
        assert g["adapter_weights_sha256"]==digest and g["seed"]==98001 and g["temperature"]==0 and g["max_tokens"]==3600
        assert g["generated_token_ids"]==list(map(int,(a/"response.partial.txt.token_ids.jsonl").read_text().splitlines()))
        assert read(a/"messages.json")==j["chat"]
        if actor!="base":
            original=out/"base"/str(seed)
            assert g["prompt_token_ids"]==read(original/"attempt-0/generation.json")["prompt_token_ids"]
            assert read(case/"evaluation_manifest.json")==read(original/"evaluation_manifest.json")
        checks=[]
        for phase,key in (("development","dev"),("sealed","sealed")):
            for i,msg in enumerate(j[key]):
                folder=a/f"{phase}-{i}"
                if folder.exists():
                    v=verify(folder,spec,msg,read(folder/"result.json"))
                    assert v==read(folder/"verification.json")
                    checks.append(v["passed"])
        assert trial["success"]==(len(checks)==6 and all(checks))
        rows.append(dict(seed=seed,kind=j["kind"],passed=trial["success"],checks=checks,
                         generated_tokens=g["generated_tokens"],adapter=digest))
        experiment.save(out/f"{actor}-status.json",dict(completed=len(rows),total=len(plan["jobs"])))
    save(out/actor/"results.json",rows)

if __name__=="__main__":
    if sys.argv[1]=="prepare":
        prepare()
    else:
        run(sys.argv[1])
