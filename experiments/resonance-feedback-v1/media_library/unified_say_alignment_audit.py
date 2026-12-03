"""Compare template word boundaries with an independent forced aligner."""
import argparse
import json
from pathlib import Path

import numpy as np
import torch
import torchaudio

from .unified_say_diagnostic_asr import read_audio, tokens


@torch.inference_mode()
def run(root):
    torch.set_num_threads(3)
    rows = [r for r in json.loads((root / "audio.json").read_text()) if r["group"] == "conversational"]
    bundle = torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H
    labels = bundle.get_labels()
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    encoder = bundle.get_model().eval().to(device)
    tracks = sorted([(row, read_audio(row["files"]["say-direct"])) for row in rows], key=lambda p: len(p[1]))
    report, failed = [], []
    for i in range(0, len(tracks), 8):
        section = tracks[i:i+8]
        wave = [track for _, track in section]
        batch = torch.nn.utils.rnn.pad_sequence(wave, batch_first=True)
        lengths = torch.tensor([len(item) for item in wave])
        logits, output_length = encoder(batch.to(device), lengths.to(device))
        for (row, _), scores, length in zip(section, logits.cpu(), output_length.cpu()):
            target = "|".join(tokens(row["text"])).upper()
            ids = torch.tensor([[labels.index(char) for char in target]], dtype=torch.int32)
            try:
                character, confidence = torchaudio.functional.forced_align(
                    scores[None, :int(length)].log_softmax(-1).contiguous(), ids)
                runs = torchaudio.functional.merge_tokens(character[0], confidence[0])
                if len(runs) != len(target):
                    raise ValueError("forced alignment length mismatch")
                seconds = [(199.5 + 320 * (runs[pos-1].end - 1 + runs[pos+1].start)/2) / 16000
                           for pos, char in enumerate(target) if char == "|"]
                original = np.cumsum(row["teacher_durations"])[:-1]
                differences = (original - seconds) * 1000
                report.append(dict(uid=row["uid"], voice=row["voice"], text=row["text"],
                                   boundary_difference_ms=differences.tolist(),
                                   dtw_ms=(1000 * original).tolist(),
                                   forced_ms=(1000 * np.asarray(seconds)).tolist()))
            except (ValueError, RuntimeError) as error:
                failed.append(dict(uid=row["uid"], error=str(error)))
    gap = np.abs(np.array([row["boundary_difference_ms"] for row in report]))
    summary = dict(clips=len(report), failures=failed, boundaries=gap.size,
                   median_absolute_ms=float(np.median(gap)), p90_absolute_ms=float(np.quantile(gap, .9)),
                   percent_over_80ms=float(100*np.mean(gap>80)),
                   median_absolute_ms_by_boundary=np.median(gap, axis=0).tolist())
    (root/"alignment-audit.json").write_text(json.dumps(dict(summary=summary, clips=report), indent=2))
    print(summary, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    run(args.directory)
