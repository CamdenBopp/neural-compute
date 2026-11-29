from pathlib import Path
import json

out=Path(__file__).resolve().parent
study=out.parent
def read(path):
    return json.loads(path.read_text())
base_replay=read(study/"retention/media-replay.json")
totals={}
families={}
for actor in ("base","audio-7101","audio-7102"):
    standard={r["job"]:r["base" if actor=="base" else "adapted"]["accepted"] for r in base_replay["audio-7101" if actor=="base" else actor]}
    results={}
    for j in read(out/actor/"results.json"):
        assert j["accepted"]==standard[j["name"]]
        checks=j["checks"]
        assert len(checks)==8*int(j["accepted"])
        ok=bool(checks) and all(v["passed"] and v.get("sine",{}).get("passed",True) for v in checks)
        results[j["name"]]=ok
    for j in read(study/"dtmf-coverage"/actor/"results.json"):
        assert j["accepted"]==standard[j["name"]]
        assert len(j["cases"])==17*int(j["accepted"])
        results[j["name"]]=bool(j["cases"]) and all(v["pcm_passed"] and v["wav_passed"] for v in j["cases"])
    assert results.keys()==standard.keys() and len(results)==18
    totals[actor]=(sum(standard.values()),sum(results.values()))
    families[actor]={family:[sum(v for k,v in s.items() if k.rsplit("-",1)[0]==family) for s in (standard,results)] for family in sorted({k.rsplit("-",1)[0] for k in standard})}
print(totals)
(out/"paired-counts.json").write_text(json.dumps(dict(totals=totals,families=families),indent=2)+"\n")
lines=["# Retention of previously evaluated executable tasks","",
       "The original six-message evaluation was replayed from archived output for all 18 paired requests and both final adapters. Only programs passing that screen received the longer new tests. These are six task families with three stochastic proposals per family. The columns count successful programs on the original screen and programs passing both the original screen and all additional tests.","",
       "| Task family | Base, original / extended | Audio seed 7101 | Audio seed 7102 |","|---|---:|---:|---:|"]
for family in families["base"]:
    counts=[" / ".join(map(str,families[actor][family])) for actor in families]
    lines.append("| "+" | ".join([family,*counts])+" |")
lines+=["| **Total** | "+" | ".join(" / ".join(map(str,totals[a])) for a in families)+" |","",
        "The extra keypad checks rejected one source-assisted seed-7101 candidate. Every other initially accepted candidate passed its additional tests. All accepted oscillator programs also passed the separate sine amplitude, timing, silence and waveform-residual checks at eight fresh frequencies. Neither seed improved the total on these previous requests. The selected families and stochastic proposals do not estimate general forgetting or isolate audio-specific interference.","",
        "[Original paired media replay](../retention/media-replay.json) · [Extended counts](paired-counts.json) · [Keypad results and audio](../dtmf-coverage/RESULTS.md) · [Additional checks](PROTOCOL.md)"]
(out/"RESULTS.md").write_text("\n".join(lines)+"\n")
