"""Execute one table-driven reference controller through both reserved device backends."""
from pathlib import Path
import json
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.segment_distance import expected_segments, observed_segments
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify

out = Path(__file__).resolve().parent
def read(path):
    return json.loads(path.read_text())

def controller(s):
    words = ", ".join(json.dumps(s["codebook"][k]) for k in "ABCD")
    return f"""
void run(void) {{
    const char *words[] = {{{words}}};
    char input[4096];
    int size = input_read(input, sizeof(input));
    int state = 0;
    int cursor = 0;
    for (int i = 0; i < size; ++i) {{
        if (input[i] < 'A' || input[i] > 'D') return;
        const char *word = words[input[i] - 'A'];
        for (int j = 0; word[j]; ++j) {{
            state ^= word[j] - '0';
            int pause = word[j + 1] ? {s["bit_gap_ms"]} : {s["symbol_gap_ms"]};
            cursor = nc_bit_pulse(state, cursor, {s["bit_ms"]}, pause);
        }}
    }}
    nc_finish_sequence(cursor);
}}
"""

def main():
    plans = [read(out.parent / folder / "plan.json") for folder in ("fresh-visual", "paired-audio")]
    for plan in plans:
        assert sha(Path(plan["backend"])) == plan["backend_sha"]
    pairs = []
    for visual, audio in zip(*(plan["jobs"] for plan in plans), strict=True):
        assert {**visual["spec"], "modality": "audio"} == audio["spec"]
        messages = visual["dev"] + visual["sealed"]
        assert messages == audio["dev"] + audio["sealed"]
        assert len(messages) == 6
        source = controller(visual["spec"])
        assert source == controller(audio["spec"])
        task = out / str(visual["spec"]["seed"])
        outputs = []
        for job, plan in zip((visual, audio), plans, strict=True):
            s = job["spec"]
            work = task / s["modality"]
            compiled = compile_candidate(source, "c", work, s, Path(plan["backend"]).read_text())
            assert compiled["ok"], compiled
            side = []
            for i, msg in enumerate(messages):
                case = work / str(i)
                res = execute(work / "program.wasm", msg, case, seed=s["seed"])
                checked = verify(case, s, msg, res)
                (case / "verification.json").write_text(json.dumps(checked) + "\n")
                side.append((checked["passed"], observed_segments(case, s)))
            outputs.append(side)
        checks = []
        for msg, (vp, frames), (ap, pcm) in zip(messages, *outputs, strict=True):
            expected = expected_segments(visual["spec"], msg)
            same = len(frames) == len(pcm) == len(expected)
            differences = [abs(v[1] - a[1]) for v, a in zip(frames, pcm)]
            checks.append(dict(message=msg, visual=vp, audio=ap, segments=len(expected),
                               equal_identities=same and all(v[0] == a[0] == e[0] for v,a,e in zip(frames,pcm,expected)),
                               max_duration_difference_ms=max(differences, default=None)))
        row = dict(seed=visual["spec"]["seed"], source_sha=sha(task / "audio/candidate.c"), checks=checks)
        (task / "checks.json").write_text(json.dumps(row, indent=2) + "\n")
        pairs.append(row)
    (out / "results.json").write_text(json.dumps(pairs, indent=2) + "\n")

if __name__=="__main__":
    main()
