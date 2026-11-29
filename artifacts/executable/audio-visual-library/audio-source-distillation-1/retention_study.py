"""Reuse the eighteen frozen historical requests for both final audio adapters."""
from datetime import datetime, timezone
import json
from pathlib import Path
from executable.controller_transfer import sha
from executable.experiment import save
from executable.request_retention import run

study = Path(__file__).resolve().parent
history = Path("artifacts/executable/request-diversity/retention-1/single-7101")
evaluation = study / "weight-transfer"
root = study / "retention"
def read(path):
    return json.loads(path.read_text())

def prepare():
    original = read(history / "plan.json")
    checks = read(history / "baseline-reuse.json")["checks"]
    assert len(checks) == len(original["jobs"]) == 18
    root.mkdir()
    actors = []
    for actor in ("audio-7101", "audio-7102"):
        adapter = evaluation / "adapters" / actor
        digest = sha(adapter / "adapters.safetensors")
        assert digest == read(evaluation / f"{actor}-audit.json")["adapter"]
        target = root / actor
        (target / "base").mkdir(parents=True)
        jobs = []
        for job, check in zip(original["jobs"], checks, strict=True):
            name = job["name"]
            assert name == check["job"]
            base = history / "base" / name
            generation = base / "attempt-0/generation.json"
            assert sha(generation) == check["generation_sha256"]
            assert sha(base / "evaluation_manifest.json") == check["evaluation_manifest_sha256"]
            assert sha(Path(job["frozen_prompt"])) == check["messages_sha256"] == job["frozen_prompt_sha256"]
            (target / "base" / name).symlink_to(base.resolve(), target_is_directory=True)
            jobs.append(job)
        save(target / "plan.json", dict(original, jobs=jobs, adapter=str(adapter),
             adapter_sha256=digest, library_root=str(root / "library"),
             registered_utc=datetime.now(timezone.utc).isoformat(),
             scope=(study / "RETENTION_PROTOCOL.md").read_text()))
        actors.append(dict(id=actor, adapter_sha256=digest))
    save(root / "plan.json", dict(actors=actors, jobs=original["jobs"], baseline_checks=checks,
                                  protocol_sha256=sha(study / "RETENTION_PROTOCOL.md")))

if __name__ == "__main__":
    prepare()
    run(root)
