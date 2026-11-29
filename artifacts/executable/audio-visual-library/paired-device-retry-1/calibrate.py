from pathlib import Path
import importlib.util
import json
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify
from executable.segment_distance import observed_segments

out=Path(__file__).resolve().parent
path=out.parent/"width-curriculum-1/paired-device-check/run.py"
meta=importlib.util.spec_from_file_location("reference_controller",path)
reference=importlib.util.module_from_spec(meta)
meta.loader.exec_module(reference)
plan=json.loads((out/"plan.json").read_text())
rows=[]
for j in plan["jobs"]:
    seed=j["seed"]
    observations={}
    for medium,backend in plan["backends"].items():
        s=dict(j["spec"],modality=medium)
        dest=out/"reference"/str(seed)/medium
        device=Path(backend["backend"])
        assert sha(device)==backend["backend_sha"]
        assert compile_candidate(reference.controller(s),"c",dest,s,device.read_text())["ok"]
        traces=[]
        for i,msg in enumerate(j["dev"]+j["sealed"]):
            case=dest/str(i)
            v=verify(case,s,msg,execute(dest/"program.wasm",msg,case,seed=seed))
            (case/"verification.json").write_text(json.dumps(v)+"\n")
            assert v["passed"]
            traces.append(observed_segments(case,s))
        observations[medium]=traces
    assert observations["audio"]==observations["visual"]
    rows.append(dict(seed=seed,messages=len(observations["audio"]),segments=sum(map(len,observations["audio"]))))
(out/"calibration.json").write_text(json.dumps(rows,indent=2)+"\n")
print(len(rows),sum(r['messages'] for r in rows),sum(r['segments'] for r in rows))
