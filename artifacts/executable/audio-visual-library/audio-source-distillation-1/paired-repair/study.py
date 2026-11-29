from itertools import zip_longest
from pathlib import Path
import json
import sys
import numpy as np
from executable import experiment
from executable.controller_transfer import MODEL,sha
from executable.model import CodeModel
from executable.prompts import extract_final
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify
from executable.verifiers import audio_segments,frequency_label,visual_segments

out=Path(__file__).resolve().parent
study=out.parent
def read(p):
    return json.loads(p.read_text())
def save(p,v):
    with p.open("x") as f:
        json.dump(v,f,indent=2)
        f.write("\n")
def first_difference(folder,s,msg):
    expected=[]
    prev=0
    for i,c in enumerate(msg):
        word=s["codebook"][c]
        for k,bit in enumerate(word):
            prev ^= int(bit)
            expected.extend([(prev,s["bit_ms"],i,k),(2,s["symbol_gap_ms"] if k==len(word)-1 else s["bit_gap_ms"],i,k)])
    if s["modality"]=="visual":
        seg=visual_segments(folder,s)
    else:
        samples=np.fromfile(folder/"audio.f32",dtype="<f4")
        rate=s["sample_rate"]
        seg=[(frequency_label(w,rate,s["frequencies_hz"]) if active else 2,a,b) for active,a,b,w in audio_segments(samples,rate)]
    observed=[(kind,b-a) for kind,a,b in seg]
    def describe(pair):
        if pair is None:
            return "end of sequence"
        return ("silence" if pair[0]==2 else f"signal {pair[0]}")+f" for {pair[1]:g} ms"
    for index,(want,got) in enumerate(zip_longest(expected,observed)):
        if want is None or got is None or want[0]!=got[0] or abs(want[1]-got[1])>2.1:
            where=f", at input symbol {want[2]+1} ({msg[want[2]]}), bit {want[3]+1}" if want else ""
            return f"First differing segment {index+1}{where}: expected {describe(want)}, measured {describe(got)}."
    return "All measured signal and gap segments match; inspect the completion marker."
def prepare():
    rows=[]
    exclusions=[]
    for actor in ("audio-7101","audio-7102"):
        for modality in ("visual","audio"):
            source=study/"weight-transfer" if modality=="visual" else study/"audio-recall"/actor
            plan=read(source/"plan.json")
            for j in plan["jobs"]:
                s=j["spec"]
                seed=s["seed"]
                case=source/actor/"none"/str(seed) if modality=="visual" else source/"valid"/str(seed)
                if read(case/"metrics.json")["success"]:
                    continue
                a=case/"attempt-0"
                fail=None
                for i,msg in enumerate(j["dev"]):
                    folder=a/f"development-{i}"
                    if folder.exists():
                        v=verify(folder,s,msg,read(folder/"result.json"))
                        assert v==read(folder/"verification.json")
                        if not v["passed"]:
                            fail=(msg,folder,v)
                            break
                if fail is None:
                    exclusions.append(dict(actor=actor,modality=modality,seed=seed,reason="no failed recorded development media"))
                    continue
                msg,folder,v=fail
                feedback=f"The previous program failed the development message {msg!r}. Verifier: {v['error']}. Return a complete corrected C program for the original task."
                rows.append(dict(actor=actor,modality=modality,seed=seed,case=str(case),spec=s,backend=plan["backend"],
                                 backend_sha=plan["backend_sha"],dev=j["dev"],sealed=j["sealed"],bound=j["bound"],
                                 parent_sha=sha(a/"program.wasm"),generic=feedback,
                                 extra=first_difference(folder,s,msg),generation_sha=sha(a/"generation.json")))
    save(out/"plan.json",dict(cases=rows,excluded=exclusions))
def run(actor):
    plan=read(out/"plan.json")
    adapter=study/"weight-transfer/adapters"/actor
    model=CodeModel(str(MODEL),str(adapter))
    experiment.extract=extract_final
    experiment.verify=verify
    rows=[]
    for arm in ("generic","trace"):
        for j in plan["cases"]:
            if actor!=j["actor"]:
                continue
            case=Path(j["case"]);a=case/"attempt-0";s=j["spec"];seed=j["seed"]
            assert sha(a/"generation.json")==j["generation_sha"] and sha(a/"program.wasm")==j["parent_sha"]
            g=read(a/"generation.json")
            assert g["adapter_weights_sha256"]==model.adapter_weights_sha256
            comment=j["generic"]+("\n"+j["extra"] if arm=="trace" else "")
            chat=read(a/"messages.json")+[dict(role="assistant",content=g["text"]),dict(role="user",content=comment)]
            backend=Path(j["backend"])
            assert sha(backend)==j["backend_sha"]
            experiment.compile_program=lambda c,l,d:compile_candidate(c,l,d,s,backend.read_text())
            experiment.evaluation_messages=lambda *_:(j["dev"],j["sealed"])
            dest=out/actor/arm/j["modality"]/str(seed)
            assert not dest.exists()
            res=experiment.trial(model,s,dest,seed,attempts=1,temperature=0,starting_messages=chat,
                                 generation_seed=98001,parent_trial=case,evaluation_profile="paired-repair",
                                 evaluation_policy_id=arm,components=[dict(backend=sha(backend),source=None)])
            checks=[]
            for phase,key in [("development","dev"),("sealed","sealed")]:
                for i,msg in enumerate(j[key]):
                    d=dest/"attempt-0"/f"{phase}-{i}"
                    if d.exists():
                        verdict=verify(d,s,msg,read(d/"result.json"))
                        assert verdict==read(d/"verification.json")
                        checks.append(verdict["passed"])
            assert res["success"]==(len(checks)==6 and all(checks))
            extra=[]
            if (dest/"attempt-0/program.wasm").exists():
                rng=np.random.default_rng([66701,seed])
                seen=set(j["dev"]+j["sealed"])
                for i,n in enumerate((5,8,12,17,j["bound"])):
                    while True:
                        msg="".join(rng.choice(list("ABCD"),n))
                        if msg not in seen:
                            seen.add(msg)
                            break
                    d=dest/"fresh"/str(i)
                    verdict=verify(d,s,msg,execute(dest/"attempt-0/program.wasm",msg,d,seed=seed))
                    save(d/"verification.json",verdict)
                    extra.append(verdict["passed"])
            rows.append(dict(actor=actor,arm=arm,modality=j["modality"],seed=seed,passed=res["success"],stress=extra))
    save(out/actor/"results.json",rows)
if __name__=="__main__":
    if sys.argv[1]=="prepare":
        prepare()
    else:
        run(sys.argv[1])
