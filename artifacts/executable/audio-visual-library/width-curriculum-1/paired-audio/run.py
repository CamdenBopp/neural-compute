"""Fresh audio counterparts of the reserved visual requests with matched prompts."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from executable.controller_transfer import sha
from executable.topology_transfer import messages

out=Path(__file__).resolve().parent
visual=out.parent/"fresh-visual"
lab=out.parent.parent
def read(p):
    return json.loads(p.read_text())
def save(p,v):
    with p.open("x") as f:
        json.dump(v,f,indent=2)
        f.write("\n")

def prepare():
    original=read(visual/"plan.json")
    source=read(lab/"audio-source-distillation-1/plan.json")
    jobs=[]
    for j in original["jobs"]:
        spec=dict(j["spec"],modality="audio")
        chat=messages(spec,j["kind"])
        old=j["chat"]
        assert chat[0]==old[0]
        diff=[(v,a) for v,a in zip(old[1]["content"].splitlines(),chat[1]["content"].splitlines(),strict=True) if v!=a]
        assert len(diff)==1 and all(line.startswith("The supplied backend emits") for line in diff[0])
        jobs.append(dict(j,spec=spec,chat=chat))
    save(out/"plan.json",dict(original,jobs=jobs,backend=source["backend"],backend_sha=source["backend_sha"],
                              parent_visual_plan_sha256=sha(visual/"plan.json")))

def run(actor):
    mod=importlib.util.spec_from_file_location("matched_fresh_tasks",visual/"run.py")
    evaluator=importlib.util.module_from_spec(mod)
    mod.loader.exec_module(evaluator)
    evaluator.out=out
    assert read(out/"plan.json")["parent_visual_plan_sha256"]==sha(visual/"plan.json")
    evaluator.run(actor)

def all_actors():
    actors=read(out/"plan.json")["actors"]
    for actor in actors:
        assert len(read(visual/actor/"results.json"))==8
        with (out/f"{actor}.log").open("xb") as log:
            subprocess.run([str(Path.cwd()/".venv-executable/bin/python"),"-B",__file__,actor],
                           stdout=log,stderr=subprocess.STDOUT,check=True)
    summary={}
    for actor in actors:
        sets=[]
        for root in (out,visual):
            r=read(root/actor/"results.json")
            sets.append({(v["kind"],v["seed"]):v["passed"] for v in r})
        audio,frames=sets
        assert audio.keys()==frames.keys()
        summary[actor]={}
        for width in ("all","neutral-four","neutral-variable"):
            keys=[k for k in audio if width=="all" or k[0]==width]
            summary[actor][width]=dict(tasks=len(keys),audio=sum(audio[k] for k in keys),visual=sum(frames[k] for k in keys),
                                       audio_only=[k[1] for k in keys if audio[k] and not frames[k]],
                                       visual_only=[k[1] for k in keys if frames[k] and not audio[k]])
            if actor!="base":
                s=summary[actor][width]
                b=summary["base"][width]
                s["audio_gain"]=s["audio"]-b["audio"]
                s["visual_gain"]=s["visual"]-b["visual"]
                s["paired_gain_difference"]=s["audio_gain"]-s["visual_gain"]
    save(out/"comparison.json",summary)
if __name__=="__main__":
    if sys.argv[1]=="prepare":
        prepare()
    elif sys.argv[1]=="all":
        all_actors()
    else:
        run(sys.argv[1])
