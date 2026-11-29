from hashlib import sha256
from pathlib import Path
from itertools import permutations
import json
import sys

from executable.runtime import execute
from executable.topology_verifier import verify

out = Path(__file__).resolve().parent
control = out.parent
width = control.parent


def read(path):
    return json.loads(path.read_text())


def probes(job):
    changed = job["changed_label"]
    book = job["spec"]["codebook"]
    others = sorted(set(book) - {changed})
    states = range(2) if any(book[c].count("1") % 2 for c in others) else range(1)
    for order in permutations(others):
        message = "".join(order) * 2 + "".join(reversed(order)) * 2
        state = 0
        seen = set()
        for c in message:
            seen.add((c, state))
            state ^= book[c].count("1") % 2
        if all((c, s) in seen for c in others for s in states):
            edited = message[:2] + changed + message[2:-2] + changed + message[-2:]
            assert len(edited) <= job["bound"]
            assert all(m not in job["dev"] + job["sealed"] for m in (message, edited))
            return message, edited
    # Visit each symbol after an explicit transition through the odd-parity symbol.
    odd = next(c for c in others if book[c].count("1") % 2)
    message = "".join(c + odd + c + odd if book[c].count("1") % 2 == 0 else c*2 for c in others)
    edited = changed + message + changed
    assert all(m not in job["dev"] + job["sealed"] for m in (message, edited))
    assert len(edited) <= job["bound"]
    return message, edited


def render(binary, spec, msg, folder):
    digest = sha256(binary.read_bytes()).hexdigest()
    if (folder / "result.json").exists():
        request = read(folder / "request.json")
        assert request["message"] == msg and request["module_sha256"] == digest
        result = read(folder / "result.json")
    else:
        result = execute(binary, msg, folder, seed=spec["seed"])
    verdict = verify(folder, spec, msg, result)
    (folder / "verification.json").write_text(json.dumps(verdict, indent=2) + "\n")
    frames = None
    if result["ok"] and (folder / "frames.json").exists():
        frames = [(f["timestamp_ms"], sha256((folder / f["file"]).read_bytes()).hexdigest())
                  for f in read(folder / "frames.json")]
    return verdict["passed"], frames


def run(actor):
    before = {j["spec"]["seed"]: j for j in read(width / "fresh-visual/plan.json")["jobs"]}
    rows = []
    for job in read(control / "plan.json")["jobs"]:
        seed = job["spec"]["seed"]
        programs = [width / "fresh-visual" / actor / str(seed) / "attempt-0",
                    control / actor / str(seed) / "attempt-0"]
        if actor == "reference":
            programs = [width / "paired-device-check" / str(seed) / "visual", control / "reference" / str(seed)]
        else:
            assert all((p / "generation.json").is_file() for p in programs)
        for i,msg in enumerate(probes(job)):
            row = dict(seed=seed, message=msg, includes_changed=bool(i))
            frames = []
            for name,p,j in zip(("before","after"), programs, (before[seed], job), strict=True):
                binary = p / "program.wasm"
                passed, captured = (render(binary, j["spec"], msg, out / actor / str(seed) / name / str(i))
                                    if binary.exists() else (None, None))
                row[name] = passed
                frames.append(captured)
            row["identical_frames"] = (frames[0] == frames[1]) if all(f is not None for f in frames) else None
            if actor == "reference":
                assert row["before"] and row["after"] and row["identical_frames"] == (i == 0)
                assert len(frames[1]) - len(frames[0]) == 4*i
            rows.append(row)
    (out / actor).mkdir(exist_ok=True)
    (out / actor / "results.json").write_text(json.dumps(rows, indent=2) + "\n")


run(sys.argv[1])
