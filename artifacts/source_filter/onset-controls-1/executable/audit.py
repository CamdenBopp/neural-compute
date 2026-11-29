import itertools
import json
from pathlib import Path
import wave
import numpy as np
from executable.controller_transfer import sha
from executable.runtime import execute

out=Path(__file__).resolve().parent
def read(p):
    return json.loads(p.read_text())
rows=read(out/"results.json")
words=["see","she","fee","tea"]
group={}
for control in ("00","01","10","11"):
    subset=[r for r in rows if r["control"]==control]
    assert len(subset)==8 and {(r["word"],r["teacher_rate"]) for r in subset}==set(itertools.product(words,(110,190)))
    expected=sum(r["word"]==r["nearest"] for r in subset)
    null=[]
    for permutation in itertools.permutations(words):
        assignment=dict(zip(words,permutation))
        null.append(sum(assignment[r["word"]]==r["nearest"] for r in subset))
    group[control]=dict(matches=expected,chance_assignments_equal_or_better=sum(s>=expected for s in null),
                        total_label_assignments=len(null),mean_db=float(np.mean([r["own_rmse"] for r in subset])),
                        per_word={word:float(np.mean([r["own_rmse"] for r in subset if r["word"]==word])) for word in words})
for word in words:
    for control in group:
        ref=out/word/control
        case=out/"repeat"/word/control
        assert not case.exists()
        result=execute(out/"build/program.wasm",word+control,case,seed=98171)
        assert result["ok"] and sha(ref/"audio.wav")==sha(case/"audio.wav") and sha(ref/"audio.f32")==sha(case/"audio.f32")
        for r in rows:
            if (r["word"],r["control"])!=(word,control):
                continue
            sample=np.array(read(ref/"features.json")["profile"])
            for label,loss in r["distances"].items():
                target=np.array(read(out.parent/str(r["teacher_rate"])/label/"features.json")["profile"])
                assert np.isclose(np.sum((sample-target)**2)/sample.size,loss)
(out/"audit.json").write_text(json.dumps(dict(repeat_wavs_verified=16,groups=group),indent=2)+"\n")
print([(k,v['chance_assignments_equal_or_better'],v['per_word']) for k,v in group.items()])
