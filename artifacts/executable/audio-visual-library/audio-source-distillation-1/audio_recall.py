"""Evaluate held-out audio requests in the no-reference condition at both final checkpoints."""
import importlib.util
import json
from pathlib import Path
from executable.controller_transfer import sha
from executable.model import CodeModel

study = Path(__file__).resolve().parent
primary = study.parent / "base-audio-acquisition-1"
plan = json.loads((primary / "plan.json").read_text())
jobs = [job for job in plan["jobs"] if job["split"] == "valid"]
assert len(jobs) == 4
root = study / "audio-recall"
root.mkdir()
for actor in ("audio-7101", "audio-7102"):
    adapter = study / "weight-transfer/adapters" / actor
    digest = sha(adapter / "adapters.safetensors")
    assert digest == json.loads((study / f"weight-transfer/{actor}-audit.json").read_text())["adapter"]
    target = root / actor
    target.mkdir()
    module = importlib.util.spec_from_file_location("frozen_audio_acquisition", primary / "run.py")
    runner = importlib.util.module_from_spec(module)
    module.loader.exec_module(runner)
    runner.out = target
    runner.save(target / "plan.json", dict(plan, jobs=jobs, adapter_sha256=digest))
    runner.CodeModel = lambda path: CodeModel(path, str(adapter))
    runner.run()
    for job in jobs:
        name = str(job["spec"]["seed"])
        initial = primary / "valid" / name / "attempt-0"
        adapted = target / "valid" / name / "attempt-0"
        assert runner.read(initial / "messages.json") == runner.read(adapted / "messages.json")
        old, new = [runner.read(folder / "generation.json") for folder in (initial, adapted)]
        assert new["adapter_weights_sha256"] == digest
        for key in ("prompt_token_ids", "seed", "temperature", "max_tokens", "model_revision"):
            assert old[key] == new[key]
