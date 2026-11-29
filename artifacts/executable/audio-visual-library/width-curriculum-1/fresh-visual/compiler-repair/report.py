"""Check the registered repairs against execution records and report paired outcomes."""
from pathlib import Path
from hashlib import sha256
import json
from collections import Counter

root = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text())


def check(job, arm):
    actor, seed = job["actor"], str(job["seed"])
    parent = root.parent / actor / seed / "attempt-0"
    case = root / actor / seed / arm
    attempt = case / "attempt-0"
    source = read(parent / "generation.json")
    repair = read(attempt / "generation.json")
    assert sha256((parent / "candidate.c").read_bytes()).hexdigest() == job["source"]
    feedback = "Compiler error: " + job["error"] + ". Return a complete corrected C program for the original request."
    if arm == "hint":
        feedback += "\n" + plan["hint"]
    assert read(attempt / "messages.json") == read(parent / "messages.json") + [
        {"role": "assistant", "content": source["text"]}, {"role": "user", "content": feedback}]
    for key in ("adapter_weights_sha256", "model_revision", "seed", "max_tokens", "temperature"):
        assert source[key] == repair[key]
    assert repair["generated_tokens"] == len(repair["generated_token_ids"])
    binary = attempt / "program.wasm"
    compiled = binary.is_file()
    verdicts = []
    if compiled:
        digest = sha256(binary.read_bytes()).hexdigest()
        for i, msg in enumerate(job["dev"] + job["sealed"] + job["additional"]):
            probe = case / "independent" / str(i)
            request = read(probe / "request.json")
            assert request["message"] == msg and request["module_sha256"] == digest
            verdicts.append(read(probe / "verification.json")["passed"])
    row = next(r for r in read(case.parents[1] / "results.json") if r["seed"] == job["seed"] and r["arm"] == arm)
    assert row["compiled"] == compiled and row["checks"] == verdicts
    assert row["accepted"] == (len(verdicts) == 8 and all(verdicts[:6]))
    return compiled, len(verdicts) == 8 and all(verdicts), sum(verdicts)


plan = read(root / "plan.json")
lines = ["# Can a checkpoint fix a visual program after compilation fails?", "",
         "Each of the eight original proposals received one repair attempt per feedback condition. Each executable ran on two development messages, four sealed messages and two additional messages covering every symbol in both incoming states.", "",
         "| Checkpoint | Codebook | Compiler alone: compiled | Messages passed | With boundary hint: compiled | Messages passed |",
         "|---|---:|---|---:|---|---:|"]
counts = Counter()
for job in plan["rows"]:
    pair = [check(job, arm) for arm in ("compiler", "hint")]
    cells = []
    for arm, (compiled, passed, num) in zip(("compiler", "hint"), pair):
        counts[arm, "compiled"] += compiled
        counts[arm, "passed"] += passed
        cells.extend(["yes" if compiled else "no", f"{num}/8" if compiled else "—"])
    lines.append("| " + " | ".join([job["actor"], str(job["seed"]), *cells]) + " |")
lines.extend(["", f"With compiler feedback alone, {counts['compiler','compiled']}/8 repairs compiled and {counts['compiler','passed']}/8 passed every message. With the boundary hint, {counts['hint','compiled']}/8 compiled and {counts['hint','passed']}/8 passed every message.",
              "", "The eight original failures span four codebooks. The frozen checkpoint contributed one eligible failure and the two audio-trained checkpoints contributed seven. The selected failures differ between checkpoints, so these rates cannot estimate the effect of training on the full population. The hint came from earlier diagnostics on this cohort.",
              "", "[Registered protocol](PROTOCOL.md) · [Single-edit replay on codebook 222000](second-symbol-check/RESULTS.md) · [Externally corrected programs](../singleton-pauses/repair-controls/RESULTS.md)"])
(root / "RESULTS.md").write_text("\n".join(lines) + "\n")
