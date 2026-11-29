"""Train token-matched data-diversity arms and reuse the fresh visual evaluator."""
from pathlib import Path
import importlib.util
import json
import subprocess
import sys

out=Path(__file__).resolve().parent
fresh=out.parent/"width-curriculum-1/fresh-visual"
arms=("repeated","diverse")
seeds=(7101,7102)
def read(p):return json.loads(p.read_text())
def save(p,v):p.write_text(json.dumps(v,indent=2)+"\n")
def evaluate(actor):
    spec=importlib.util.spec_from_file_location("fresh_evaluator",fresh/"run.py")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.out=out
    mod.run(actor,{arm:out/arm for arm in arms})
def main():
    assert len(read(out/"pairs.json"))==24
    actors=[f"{arm}-{s}" for s in seeds for arm in arms]
    source=read(fresh/"plan.json")
    save(out/"plan.json",{**source,"actors":["base",*actors]})
    (out/"base").symlink_to(fresh/"base",target_is_directory=True)
    for seed in seeds:
        for arm in arms:
            actor=f"{arm}-{seed}"
            runs=(("train",["-m","executable.train","--model-manifest","artifacts/executable/model-qwen3-4b-upstream-template.json",
                            "--data",out/arm,"--output",out/arm/"adapters"/f"audio-{seed}","--iters","40","--seed",str(seed),"--loss-policy","assistant"]),
                  ("evaluate",[__file__,actor]))
            for stage,args in runs:
                save(out/"status.json",dict(actor=actor,state=stage))
                with (out/f"{actor}-{stage}.log").open("xb") as f:
                    subprocess.run([sys.executable,"-B",*map(str,args)],stdout=f,stderr=subprocess.STDOUT,check=True)
    groups={}
    for seed in seeds:
        paired=[read(out/f"{arm}-{seed}"/"results.json") for arm in arms]
        assert all(len(r)==8 for r in paired)
        groups[str(seed)]=[{"task":a["seed"],"width":a["kind"],"repeated":a["passed"],"diverse":b["passed"]}
                           for a,b in zip(*paired,strict=True) if a["seed"]==b["seed"]]
        assert len(groups[str(seed)])==8
    save(out/"comparison.json",groups)
    save(out/"status.json",dict(state="complete"))
if __name__=="__main__":
    if len(sys.argv)==2:evaluate(sys.argv[1])
    else:main()
