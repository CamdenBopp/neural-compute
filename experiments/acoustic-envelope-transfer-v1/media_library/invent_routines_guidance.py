"""Measure whether fine-tuning guides search on held-out audio without a library."""
import argparse
import json
from pathlib import Path

from . import invent_routines as study


def run(directory):
    records = json.loads((directory / "results.json").read_text())
    _, pcm = study.media_inputs()
    rows = []
    for record in records:
        seed = record["seed"]
        for arm in ("unrelated", "distilled"):
            model = study.model()
            model.load_weights(str(directory / f"{arm}-{seed}.safetensors"))
            for case in record["tests"]:
                outcome = study.record_search(case["task"], pcm, model, (), 1100, 1300)
                rows.append(dict(seed=seed, arm=arm, task=case["task"], **outcome))
    (directory / "guidance.json").write_text(json.dumps(rows))
    for arm in ("unrelated", "distilled"):
        print(arm, sum(row["success"] for row in rows if row["arm"] == arm))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    run(parser.parse_args().directory)
