"""Render fresh, one-per-call teacher WAVs for the word-error diagnostic."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile

from scipy.io.wavfile import write

from .unified_say_collect import RATE, acoustic_target, speak

GROUPS = {
    "conversational": ("Ava (Premium)", "Alex", "Daniel (English (UK))", "Nathan (Enhanced)",
                       "Rachel", "Samantha (English (US))", "Tessa", "Zoe (Premium)"),
    "dectalk": ("DECtalk Betty", "DECtalk Paul"),
    "effects": ("Bells", "Bubbles", "Fred", "Whisper"),
}


def capture(out, checkpoint, bank):
    import numpy as np

    voices = json.loads((checkpoint / "voices.json").read_text())
    prompts = [row for row in json.loads((bank / "prompts.json").read_text()) if row["split"] == "test"]
    groups = {voice: group for group, members in GROUPS.items() for voice in members}
    selected = [(index, record["name"], prompt) for index, record in enumerate(voices)
                if record["name"] in groups for prompt in prompts]
    assert len(selected) == sum(len(v) for v in GROUPS.values()) * len(prompts)
    with np.load(bank / "phonetic-alignment-reference.npz", allow_pickle=False) as source:
        features = {name: source[name] for name in source.files}
    (out / "direct").mkdir(parents=True, exist_ok=True)

    def one(specification):
        i, voice, prompt = specification
        uid = f"{i:03d}-{prompt['id']}"
        with tempfile.TemporaryDirectory() as scratch:
            raw = speak(voice, [prompt], Path(scratch))[0]
        n = int(prompt["id"])
        a, b = features["offsets"][n:n+2]
        spectra, durations, pcm, method = acoustic_target(raw, features["spectra"][a:b], features["durations"][a:b])
        write(out / "direct" / f"{uid}.wav", RATE, pcm)
        np.savez_compressed(out / "direct" / f"{uid}.npz", spectra=spectra, durations=durations)
        return dict(uid=uid, voice_index=i, voice=voice, id=prompt["id"], text=prompt["text"],
                    group=groups[voice], alignment=method)

    with ThreadPoolExecutor(max_workers=14) as pool:
        records = list(pool.map(one, selected))
    (out / "manifest.json").write_text(json.dumps(records, indent=2))
    print(len(records), "single-prompt reference recordings", flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    cli.add_argument("checkpoint", type=Path)
    cli.add_argument("bank", type=Path)
    args = cli.parse_args()
    capture(args.out, args.checkpoint, args.bank)
