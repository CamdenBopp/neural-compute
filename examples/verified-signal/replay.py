"""Run from the repository root with PYTHONPATH=. and the executable requirements."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from executable.runtime import execute
from executable.topology_verifier import verify

sample = Path(__file__).resolve().parent
spec = json.loads((sample / "spec.json").read_text())
with TemporaryDirectory() as tmp:
    folder = Path(tmp)
    result = execute(sample / "program.wasm", "BBAC", folder, seed=spec["seed"])
    verdict = verify(folder, spec, "BBAC", result)
    assert verdict["passed"], verdict
    assert (folder / "audio.wav").read_bytes() == (sample / "audio.wav").read_bytes()
    print("Decoded BBAC. The regenerated WAV matches the released recording byte for byte.")
