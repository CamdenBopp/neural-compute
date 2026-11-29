"""Paired local model repairs for rejected visual pulse controllers."""
from pathlib import Path
import json
import re
import sys
from executable import experiment
from executable.controller_transfer import MODEL,sha
from executable.model import CodeModel
from executable.prompts import extract_final
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
fresh=out.parent
lab=fresh.parent.parent
def read(p):
    return json.loads(p.read_text())
def save(p,v):
    with p.open("x") as f:
        json.dump(v,f,indent=2)
        f.write("\n")
def prepare():
    plan=read(fresh/"plan.json")
    controls=read(fresh/"singleton-pauses/repair-controls/stress.json")
    rows=[]
    for actor in ("base","fixed-7101","fixed-7102"):
        for job in plan["jobs"]:
            seed=job["spec"]["seed"]
            if job["kind"]!="neutral-variable":
                continue
            a=fresh/actor/str(seed)/"attempt-0"
            comp=read(a/"compilation.json")
            if comp["ok"]:
                continue
            errors=set(re.findall(r"error: ([^\n]+)",comp["diagnostics"]))
            assert errors=={"nc_bit_pulse requires signal_ms > 0 and gap_ms > 0"}
            queries=[row["messages"] for row in controls if (row["actor"],row["seed"])==(actor,seed)]
            assert len(queries)==2 and queries[0]==queries[1]
            rows.append(dict(actor=actor,seed=seed,spec=job["spec"],dev=job["dev"],sealed=job["sealed"],
                             additional=queries[0],generation=sha(a/"generation.json"),source=sha(a/"candidate.c"),
                             error=errors.pop()))
    assert len(rows)==8
    save(out/"plan.json",dict(rows=rows,backend=plan["backend"],backend_sha=plan["backend_sha"],model_sha=sha(MODEL),
                              hint="The pulse call emits both the signal and its following pause. Put the longer pause on the final actual bit of each symbol."))
def run(actor):
    plan=read(out/"plan.json")
    backend=Path(plan["backend"])
    assert sha(backend)==plan["backend_sha"] and sha(MODEL)==plan["model_sha"]
    adapter=None if actor=="base" else str(lab/"audio-source-distillation-1/weight-transfer/adapters"/actor.replace("fixed","audio"))
    model=CodeModel(str(MODEL),adapter)
    experiment.extract=extract_final
    experiment.verify=verify
    rows=[]
    for job in plan["rows"]:
        if job["actor"]!=actor:
            continue
        seed=job["seed"]
        spec=job["spec"]
        parent=fresh/actor/str(seed)
        a=parent/"attempt-0"
        assert sha(a/"generation.json")==job["generation"] and sha(a/"candidate.c")==job["source"]
        g=read(a/"generation.json")
        assert g["adapter_weights_sha256"]==model.adapter_weights_sha256
        for arm in ("compiler","hint"):
            feedback="Compiler error: "+job["error"]+". Return a complete corrected C program for the original request."
            if arm=="hint":
                feedback+="\n"+plan["hint"]
            chat=read(a/"messages.json")+[dict(role="assistant",content=g["text"]),dict(role="user",content=feedback)]
            dest=out/actor/str(seed)/arm
            assert not dest.exists()
            experiment.compile_program=lambda c,l,d:compile_candidate(c,l,d,spec,backend.read_text())
            experiment.evaluation_messages=lambda *_:(job["dev"],job["sealed"])
            res=experiment.trial(model,spec,dest,seed,attempts=1,temperature=g["temperature"],starting_messages=chat,
                                 generation_seed=g["seed"],parent_trial=parent,evaluation_profile="compiler-repair",
                                 evaluation_policy_id=arm,components=[dict(backend=plan["backend_sha"],source=None)])
            attempt=dest/"attempt-0"
            gen=read(attempt/"generation.json")
            assert gen["max_tokens"]==g["max_tokens"] and gen["adapter_weights_sha256"]==g["adapter_weights_sha256"]
            binary=attempt/"program.wasm"
            checks=[]
            if binary.is_file():
                for i,msg in enumerate(job["dev"]+job["sealed"]+job["additional"]):
                    case=dest/"independent"/str(i)
                    verdict=verify(case,spec,msg,execute(binary,msg,case,seed=seed))
                    save(case/"verification.json",verdict)
                    checks.append(verdict["passed"])
            assert res["success"]==(len(checks)==8 and all(checks[:6]))
            rows.append(dict(seed=seed,arm=arm,compiled=binary.is_file(),checks=checks,accepted=res["success"]))
    assert rows
    save(out/actor/"results.json",rows)
if __name__=="__main__":
    if sys.argv[1]=="prepare":
        prepare()
    else:
        run(sys.argv[1])
