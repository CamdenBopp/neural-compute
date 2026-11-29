from collections import Counter
from pathlib import Path
import json
import sys
import wave
import numpy as np
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.verifiers import verify,decode_dtmf,VerificationError

out=Path(__file__).resolve().parent
retention=out.parent/"retention"
def read(path):
    return json.loads(path.read_text())
def messages(keys):
    # Hierholzer's algorithm on the complete directed graph with self-loops.
    remaining={k:list(reversed(keys)) for k in keys}
    stack=[keys[0]]
    reverse_walk=[]
    while stack:
        if remaining[stack[-1]]:
            stack.append(remaining[stack[-1]].pop())
        else:
            reverse_walk.append(stack.pop())
    walk="".join(reversed(reverse_walk))
    chunks=[walk[i:i+17] for i in range(0,256,16)]
    pairs=Counter(a+b for msg in chunks for a,b in zip(msg,msg[1:]))
    assert len(chunks)==16 and len(pairs)==256 and set(pairs.values())=={1}
    return [keys,*chunks]

def main(actor):
    original=retention/("audio-7101" if actor=="base" else actor)
    trials=original/("base" if actor=="base" else "adapted")
    jobs=[j for j in read(original/"plan.json")["jobs"] if j["family"].startswith("dtmf")]
    assert len(jobs)==6 and all((trials/j["name"]/"metrics.json").exists() for j in jobs)
    target=out/actor
    target.mkdir()
    rows=[]
    for j in jobs:
        trial=trials/j["name"]
        accepted=read(trial/"metrics.json")["success"]
        row=dict(name=j["name"],accepted=accepted,cases=[])
        rows.append(row)
        if not accepted:
            continue
        spec=read(trial/"spec.json")
        module=trial/"attempt-0/program.wasm"
        row["module_sha256"]=sha(module)
        for i,msg in enumerate(messages("".join(spec["key_grid"]))):
            case=target/j["name"]/("keypad" if not i else f"pairs-{i:02d}")
            result=execute(module,msg,case,seed=spec["seed"])
            pcm=verify(case,spec,msg,result)
            item=dict(message=msg,pcm_passed=pcm["passed"],pcm_error=pcm.get("error"),wav_passed=False)
            if result.get("ok") and (case/"audio.wav").exists():
                with wave.open(str(case/"audio.wav"),"rb") as w:
                    assert w.getsampwidth()==2 and w.getnchannels()==1
                    rate=w.getframerate()
                    samples=np.frombuffer(w.readframes(w.getnframes()),dtype="<i2").astype(float)/32768
                try:
                    decoded,evidence=decode_dtmf(samples,rate,spec)
                except (ValueError,VerificationError) as exc:
                    item["wav_error"]=str(exc)
                else:
                    item.update(decoded=decoded,samples=len(samples),rate=rate,
                                wav_passed=decoded==msg and rate==spec["sample_rate"],
                                min_explained_energy=min(e["explained_energy"] for e in evidence))
            (case/"coverage.json").write_text(json.dumps(item,indent=2)+"\n")
            row["cases"].append(item)
    (target/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
    print(actor,[(r["name"],sum(c["wav_passed"] and c["pcm_passed"] for c in r["cases"])) for r in rows if r["accepted"]])
if __name__=="__main__":
    main(sys.argv[1])
