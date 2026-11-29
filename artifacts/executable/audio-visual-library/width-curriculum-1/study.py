"""Run the paired width study serially on the Mac."""
from pathlib import Path
import importlib.util
import json
import subprocess
import sys

out=Path(__file__).resolve().parent
lab=out.parent
primary=lab/"weight-transfer-1"
fixed=lab/"audio-source-distillation-1/weight-transfer"
def read(p):
    return json.loads(p.read_text())
def save(p,data):
    p.write_text(json.dumps(data,indent=2)+"\n")
def evaluate(actor):
    entry=importlib.util.spec_from_file_location("visual_evaluator",primary/"experiment.py")
    evaluator=importlib.util.module_from_spec(entry)
    entry.loader.exec_module(evaluator)
    evaluator.out=out
    evaluator.run(actor)

def run():
    python=Path.cwd()/".venv-executable/bin/python"
    def stage(name,args):
        save(out/"status.json",dict(state="running",stage=name))
        with (out/f"{name}.log").open("xb") as log:
            result=subprocess.run([str(python),"-B",*map(str,args)],stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:
            save(out/"status.json",dict(state="stopped",stage=name,returncode=result.returncode))
            raise SystemExit(result.returncode)
    fresh=out/"fresh-visual/run.py"
    for actor in ("base","fixed-7101","fixed-7102"):
        stage("fresh-"+actor,[fresh,actor])
    for seed in (7101,7102):
        actor=f"audio-{seed}"
        adapter=out/"adapters"/actor
        stage(f"train-{seed}",["-m","executable.train","--data",out/"corpus","--model-manifest",
                               "artifacts/executable/model-qwen3-4b-upstream-template.json","--output",adapter,
                               "--iters","40","--seed",seed,"--loss-policy","assistant"])
        stage(f"evaluate-{seed}",[__file__,"evaluate",actor])
        stage(f"audit-{seed}",[primary/"audit_transfer_arm.py",actor,out])
        stage(f"fresh-mixed-{seed}",[fresh,f"mixed-{seed}"])
    results={}
    for seed in (7101,7102):
        actor=f"audio-{seed}"
        costs={k:read(path/"adapters"/actor/"provenance.json")["token_lengths"] for k,path in (("fixed",fixed),("mixed",out))}
        groups={}
        for subset in ("original","fresh"):
            if subset=="original":
                files=[primary/"base-audit.json",fixed/f"{actor}-audit.json",out/f"{actor}-audit.json"]
                rows=[read(p)["rows"] for p in files]
            else:
                rows=[read(out/"fresh-visual"/cond/"results.json") for cond in ("base",f"fixed-{seed}",f"mixed-{seed}")]
            lookup=[{(r.get("context","none"),r["kind"],r["seed"]):r["passed"] for r in rs} for rs in rows]
            base,original,adapted=lookup
            assert base.keys()==original.keys()==adapted.keys()
            for context,width,_ in base:
                key=f"{subset}/{context}/{width}"
                if key in groups:
                    continue
                keys=[k for k in base if k[:2]==(context,width)]
                groups[key]=dict(tasks=len(keys),base=sum(base[k] for k in keys),fixed=sum(original[k] for k in keys),
                                 mixed=sum(adapted[k] for k in keys),mixed_only=[k[2] for k in keys if adapted[k] and not original[k]],
                                 fixed_only=[k[2] for k in keys if original[k] and not adapted[k]])
        results[str(seed)]=dict(groups=groups,token_costs=costs)
    save(out/"comparison.json",results)
    save(out/"status.json",dict(state="audited"))

if __name__=="__main__":
    if sys.argv[1]=="evaluate":
        evaluate(sys.argv[2])
    else:
        run()
