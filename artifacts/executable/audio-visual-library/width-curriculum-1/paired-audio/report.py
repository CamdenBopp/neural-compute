"""Report matched generative outcomes and separate manual backend reuse."""
from pathlib import Path
import json

root=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
lines=["# Matched audio and visual controller generation","","The only prompt difference was the device description. All eight tasks used the same codebooks, timings and input messages in the two media. Each program was generated without a source example or a repair.","","| Model | Audio | Visual | Both | Audio only | Visual only | Additional audio checks on accepted programs |","|---|---:|---:|---:|---:|---:|---:|"]
for actor in read(root/"plan.json")["actors"]:
    audio={r["seed"] for r in read(root/actor/"results.json") if r["passed"]}
    visual={r["seed"] for r in read(root.parent/"fresh-visual"/actor/"results.json") if r["passed"]}
    pairs=read(root/"comparison.json")[actor]["all"]
    assert set(pairs["audio_only"])==audio-visual and set(pairs["visual_only"])==visual-audio
    extended=[r for r in read(root/"extra-messages"/actor/"results.json") if r["accepted"]]
    assert {r["seed"] for r in extended}==audio and all(len(r["checks"])==6 for r in extended)
    replays=read(root/"relink-visual"/actor/"results.json")
    assert {r["seed"] for r in replays}==audio
    lines.append(f"| {actor} | {len(audio)}/8 | {len(visual)}/8 | {len(audio&visual)} | {len(audio-visual)} | {len(visual-audio)} | {sum(sum(r['checks']) for r in extended)}/{6*len(audio)} |")
lines+=["","Each extra set included two messages that individually cover all symbols from both incoming states and four repeated-symbol messages at the registered length bound. Compiled failures were also probed and retained. Training seeds share the same eight task specifications.","","[Per-task comparison and gain differences](comparison.json) · [Protocol](PROTOCOL.md) · [Direct relink experiment](FIRST_PAIR.md)"]
(root/"RESULTS.md").write_text("\n".join(lines)+"\n")
