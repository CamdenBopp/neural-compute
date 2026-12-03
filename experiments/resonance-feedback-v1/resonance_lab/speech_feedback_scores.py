"""Grade frozen human speech repair outputs with the two existing recognizers."""
import argparse
from pathlib import Path

from media_library import unified_speech_fresh_benchmark as fresh
from media_library.unified_say_diagnostic_asr import recognize_ctc, summarize
from media_library.unified_speech_strategy import load, save


def run(root):
    rows = load(root / "audio.json")
    whisper_file = root / "whisper.json"
    try:
        fresh.whisper_grades(rows, whisper_file, "small.pt", "mps")
    except RuntimeError:
        fresh.whisper_grades(rows, whisper_file, "small.pt", "cpu")
    ctc = recognize_ctc(rows)
    save(root / "ctc-utterances.json", ctc)
    scores = {"whisper": summarize({"all": load(whisper_file)}), "ctc": summarize({"all": ctc})}
    save(root / "scores.json", scores)
    print({judge: {arm: value["errors"] for arm, value in score["all"].items()}
           for judge, score in scores.items()}, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
