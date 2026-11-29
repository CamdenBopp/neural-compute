"""Paired renderer-description ablation on identical verified target code."""
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path
from executable.controller_transfer import sha

out = Path(__file__).resolve().parent
lab = out.parent
reference = lab / "audio-source-distillation-1/weight-transfer"
primary = lab / "weight-transfer-1"
def read(path):
    return json.loads(path.read_text())
def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")

def prepare():
    corpus = out / "corpus"
    corpus.mkdir()
    original = reference / "corpus"
    manifest = read(original / "manifest.json")
    records = []
    for split in ("train", "valid"):
        rows = []
        for line in (original / f"{split}.jsonl").read_text().splitlines():
            row = json.loads(line)
            user = row["messages"][1]
            assert user["role"] == "user"
            paragraphs = user["content"].splitlines()
            matches = [i for i, text in enumerate(paragraphs) if text.startswith("The supplied backend emits ")]
            assert len(matches) == 1
            index = matches[0]
            removed = paragraphs[index]
            assert "PCM" in removed and "Do not implement waveform synthesis." in removed
            paragraphs[index] = "The supplied backend renders the sequence. Use the linked interface for every segment."
            user["content"] = "\n".join(paragraphs)
            assert user["content"].replace(paragraphs[index], removed) == json.loads(line)["messages"][1]["content"]
            rows.append(json.dumps(row))
            records.append(dict(split=split, row=len(rows), removed=removed))
        (corpus / f"{split}.jsonl").write_text("\n".join(rows) + "\n")
    shutil.copyfile(original / "trajectories.jsonl", corpus / "trajectories.jsonl")
    manifest.update(file_sha256={p.name: sha(p) for p in corpus.iterdir()},
                    policy="Renderer-description ablation of verified audio targets.", parent_manifest_sha256=sha(original/"manifest.json"))
    save(corpus/"manifest.json", manifest)
    save(out/"intervention.json", records)
    shutil.copyfile(primary/"plan.json", out/"plan.json")
    (out/"base").symlink_to(primary/"base", target_is_directory=True)

def evaluate(actor):
    spec = importlib.util.spec_from_file_location("registered_visual", primary/"experiment.py")
    evaluator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(evaluator)
    evaluator.out = out
    evaluator.run(actor)

def run():
    python = str(Path.cwd()/".venv-executable/bin/python")
    for seed in (7101, 7102):
        actor = f"audio-{seed}"
        adapter = out/"adapters"/actor
        stages = {
            "train": ["-m", "executable.train", "--data", out/"corpus", "--model-manifest",
                      "artifacts/executable/model-qwen3-4b-upstream-template.json", "--output", adapter,
                      "--iters", "40", "--seed", seed, "--loss-policy", "assistant"],
            "evaluate": [__file__, "evaluate", actor],
            "audit": [primary/"audit_transfer_arm.py", actor, out],
        }
        for stage, args in stages.items():
            save(out/"status.json", dict(state="running", actor=actor, stage=stage))
            with (out/f"{actor}-{stage}.log").open("xb") as log:
                subprocess.run([python, "-B", *map(str,args)], stdout=log, stderr=subprocess.STDOUT, check=True)
            if stage == "train":
                for split in ("train", "valid"):
                    lengths = [read(folder/"provenance.json")["token_lengths"][split] for folder in (adapter,reference/"adapters"/actor)]
                    assert lengths[0]["target_tokens"] == lengths[1]["target_tokens"]
    save(out/"status.json", dict(state="audited"))

if __name__ == "__main__":
    {"prepare":prepare,"evaluate":evaluate,"run":run}[sys.argv[1]](*sys.argv[2:])
