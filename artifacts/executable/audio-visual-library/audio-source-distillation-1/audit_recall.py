"""Check source-free audio recall, paired messages, validation-target identity and additional state coverage."""
from difflib import SequenceMatcher
import importlib.util
import json
from pathlib import Path
import sys

from executable.controller_transfer import sha
from executable.runtime import execute
from executable.topology_verifier import verify

study=Path(__file__).resolve().parent
def read(p):
    return json.loads(p.read_text())
def load_probe():
    spec=importlib.util.spec_from_file_location("coverage",study/"state-coverage/probe.py")
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def run(actor):
    recall=study/"audio-recall"/actor
    jobs=read(recall/"plan.json")["jobs"]
    rows=read(recall/"results.json")
    coverage=load_probe()
    output=[]
    for j,r in zip(jobs,rows,strict=True):
        task=j["spec"]
        seed=task["seed"]
        assert seed==r["seed"] and j["split"]=="valid"
        case=recall/"valid"/str(seed)
        a=case/"attempt-0"
        base=study.parent/"base-audio-acquisition-1/valid"/str(seed)/"attempt-0"
        teacher=study/"valid"/str(seed)/"attempt-0"
        chat=read(a/"messages.json")
        assert chat==j["chat"]==read(base/"messages.json")
        assert "Previous verified audio program" not in chat[1]["content"]
        g=read(a/"generation.json")
        assert g["adapter_weights_sha256"]==sha(study/"weight-transfer/adapters"/actor/"adapters.safetensors")
        assert g["generated_token_ids"]==list(map(int,(a/"response.partial.txt.token_ids.jsonl").read_text().splitlines()))
        checks=[]
        seen=set()
        for phase,key in [("development","dev"),("sealed","sealed")]:
            for i,msg in enumerate(j[key]):
                seen.add(msg)
                p=a/f"{phase}-{i}"
                if p.exists():
                    v=verify(p,task,msg,read(p/"result.json"))
                    assert v==read(p/"verification.json")
                    checks.append(v["passed"])
        assert (len(checks)==6 and all(checks))==r["passed"]
        extra=[]
        for i,passed in enumerate(r["extra"]):
            p=case/"stress"/str(i)
            msg=read(p/"verification.json")["expected"]
            seen.add(msg)
            v=verify(p,task,msg,read(p/"result.json"))
            assert v==read(p/"verification.json") and v["passed"]==passed
            extra.append(passed)
        probes=[]
        if (a/"program.wasm").exists():
            for i,alphabet in enumerate(["ABCD","DCBA"]):
                msg=coverage.cover(task,alphabet)
                while msg in seen:
                    msg+=alphabet[0]
                assert len(msg)<=j["bound"] and coverage.coverage(task,[msg])==8
                seen.add(msg)
                p=case/"recall-state-coverage"/str(i)
                execution=execute(a/"program.wasm",msg,p,seed=seed)
                v=verify(p,task,msg,execution)
                (p/"verification.json").write_text(json.dumps(v)+"\n")
                probes.append(v["passed"])
        tree=a/"candidate.c"
        generated=tree.read_text() if tree.exists() else ""
        target=(teacher/"candidate.c").read_text()
        output.append(dict(seed=seed,accepted=r["passed"],acceptance_checks=checks,stress=extra,all_state_probes=probes,
                           identical_teacher_source=generated==target,generated_tokens=g["generated_tokens"],
                           source_line_similarity=SequenceMatcher(None,generated.splitlines(),target.splitlines(),autojunk=False).ratio()))
    (recall/"audit.json").write_text(json.dumps(output,indent=2)+"\n")
    print(actor,[(r["seed"],r["accepted"],r["identical_teacher_source"]) for r in output])

if __name__=="__main__":
    run(sys.argv[1])
