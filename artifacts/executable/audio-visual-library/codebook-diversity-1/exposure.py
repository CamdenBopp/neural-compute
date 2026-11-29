"""Replay the installed batch iterator without loading the model weights."""
import hashlib
import json
from pathlib import Path
import numpy as np
from mlx_lm.utils import load_tokenizer
from mlx_lm.tuner.datasets import ChatDataset, CacheDataset
from mlx_lm.tuner.trainer import iterate_batches

root = Path(__file__).resolve().parent
manifest = json.loads(Path("artifacts/executable/model-qwen3-4b-upstream-template.json").read_text())
tokenizer = load_tokenizer(manifest["path"], eos_token_ids=json.loads((Path(manifest["path"]) / "config.json").read_text()).get("eos_token_id"))


def dataset(arm, split):
    rows = [json.loads(line) for line in (root / arm / (split + ".jsonl")).read_text().splitlines()]
    return CacheDataset(ChatDataset(rows, tokenizer, mask_prompt=True))


def replay(arm, seed):
    train = dataset(arm, "train")
    valid = dataset(arm, "valid")
    np.random.seed(seed)
    batches = iterate_batches(train, 1, 4096, loop=True)
    events = []
    for step in range(1, 41):
        batch, lengths = next(batches)
        if step in (1, 20, 40):
            next(iterate_batches(valid, 1, 4096))
        offset, length = lengths.tolist()[0]
        target = np.asarray(batch)[0, offset:length].astype("<i4").tobytes()
        events.append(dict(step=step, prompt=offset, target=length-offset, program=hashlib.sha256(target).hexdigest()))
    return events


record = {}
for seed in (7101, 7102):
    arms = {a: replay(a, seed) for a in ("repeated","diverse")}
    for i,j in zip(*arms.values(), strict=True):
        assert (i["prompt"],i["target"]) == (j["prompt"],j["target"])
    for a, events in arms.items():
        distinct = len({e["program"] for e in events})
        assert distinct == (6 if a=="repeated" else 24)
        print(seed,a,distinct,sum(e["prompt"] for e in events),sum(e["target"] for e in events))
    record[seed] = arms
(root / "exposure.json").write_text(json.dumps(record,indent=2)+"\n")
