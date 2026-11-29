"""Independently check measured color order and timing on the additional messages."""
import json
import sys
from pathlib import Path
from executable.verifiers import visual_segments

root = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text())


def measure(folder, spec, message):
    if not (folder / "result.json").is_file():
        return {"observed": False, "reason": "no executable"}
    if not read(folder / "result.json")["ok"]:
        return {"observed": False, "reason": "execution failed"}
    segments = visual_segments(folder, spec)
    alternating = len(segments) % 2 == 0 and all(s[0] in (0, 1) for s in segments[::2]) and all(s[0] == 2 for s in segments[1::2])
    words = [spec["codebook"][letter] for letter in message]
    expected = "".join(words)
    previous = 0
    bits = []
    for color, _, _ in segments[::2]:
        bits.append(str(int(color) ^ previous))
        previous = int(color)
    exact = alternating and "".join(bits) == expected
    result = dict(observed=True, alternating=alternating, exact_payload=exact)
    if exact:
        gaps = [spec["symbol_gap_ms"] if i == len(word) - 1 else spec["bit_gap_ms"] for word in words for i in range(len(word))]
        result["incorrect_pulse_durations"] = sum(abs(end - start - spec["bit_ms"]) > 2.1 for _, start, end in segments[::2])
        result["incorrect_pause_durations"] = sum(abs(end - start - target) > 2.1 for (_, start, end), target in zip(segments[1::2], gaps, strict=True))
    return result


def run(actor):
    specs = [{j["spec"]["seed"]: j["spec"] for j in read(plan)["jobs"]} for plan in
             (root.parent.parent / "fresh-visual/plan.json", root.parent / "plan.json")]
    output = []
    for record in read(root / actor / "results.json"):
        for direction, tables in zip(("before", "after"), specs, strict=True):
            i = int(record["includes_changed"])
            folder = root / actor / str(record["seed"]) / direction / str(i)
            row = measure(folder, tables[record["seed"]], record["message"])
            if record[direction]:
                assert row["exact_payload"] and row["incorrect_pause_durations"] == row["incorrect_pulse_durations"] == 0
            output.append(dict(seed=record["seed"], direction=direction, includes_changed=bool(i), passed=record[direction], **row))
    (root / actor / "payload.json").write_text(json.dumps(output, indent=2) + "\n")
    for side in ("before", "after"):
        items = [r for r in output if r["direction"] == side]
        print(actor, side, "observed / exact bits / passed", *(sum(bool(r.get(k)) for r in items) for k in ("observed", "exact_payload", "passed")))


if __name__ == "__main__":
    run(sys.argv[1])
