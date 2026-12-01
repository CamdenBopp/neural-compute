"""Render text from the six-thousand-sentence acoustic checkpoint on CPU."""
import argparse
import json
import re
from pathlib import Path

import numpy as np
import torch
from safetensors.torch import load_file
from scipy.io.wavfile import write
from torch import nn
from torch.nn import functional as F

RATE, FFT, HOP = 11025, 256, 55


class AcousticModel(nn.Module):
    def __init__(self, vocabulary_size):
        super().__init__()
        self.voice = nn.Module()
        self.voice.embedding = nn.Embedding(vocabulary_size, 96)
        self.voice.timeline = nn.Linear(96, 48 * 24)
        self.voice.acoustics = nn.Sequential(nn.Conv1d(48, 96, 5, padding=2), nn.GELU(),
                                            nn.Conv1d(96, 96, 5, padding=2), nn.GELU(),
                                            nn.Conv1d(96, FFT // 2 + 1, 1))
        self.voice.duration = nn.Linear(96, 1)
        self.context = nn.Sequential(nn.Linear(291, 96), nn.Tanh(), nn.Linear(96, 96))
        self.speaker = nn.Embedding(4, 96)

    def forward(self, ids, flags, speaker):
        emb = self.voice.embedding(ids)
        context = self.context(torch.cat([emb.flatten(1), flags], dim=1))
        latent = emb[:, 1] + context + self.speaker(speaker)
        timeline = F.interpolate(self.voice.timeline(latent).reshape(-1, 48, 24),
                                 96, mode="linear", align_corners=True)
        return self.voice.acoustics(timeline), self.voice.duration(latent).flatten()


@torch.inference_mode()
def render(text, voice, directory):
    config = json.loads((directory / "config.json").read_text())
    vocabulary = config["words"]
    tokens = re.findall("[a-z]+", text.lower())
    unknown = sorted(set(tokens) - set(vocabulary))
    if unknown or not tokens:
        raise ValueError("Unsupported or empty input: " + ", ".join(unknown))
    ids = [vocabulary.index(t) for t in tokens]
    last = len(ids) - 1
    breaks = {len(re.findall("[a-z]+", text[:m.start()].lower())) - 1 for m in re.finditer("[,;]", text)}
    neighbors = torch.tensor([[ids[max(0, i-1)], token, ids[min(last, i+1)]] for i, token in enumerate(ids)])
    flags = torch.tensor([[i == 0, i == last, i in breaks] for i in range(len(ids))], dtype=torch.float)
    model = AcousticModel(len(vocabulary))
    model.load_state_dict(load_file(str(directory / "model.safetensors")))
    model.eval()
    spectra, duration = model(neighbors, flags, torch.full((len(ids),), config["voices"].index(voice)))
    lengths = (duration.clamp(.06, 1.5) * RATE / HOP).round().int().tolist()
    spans = [F.interpolate(p[None], n, mode="linear", align_corners=True)[0] for p, n in zip(spectra, lengths)]
    s = torch.cat(spans, 1)
    n = max(FFT, (s.shape[1] - 1) * HOP)
    mag = F.interpolate(s[None], 1 + n // HOP, mode="linear", align_corners=True)[0].clamp(0, 9).expm1() / 8
    phase = torch.polar(torch.ones_like(mag), torch.rand(mag.shape, generator=torch.Generator().manual_seed(190)) * 2 * np.pi)
    window = torch.hann_window(FFT)
    for _ in range(48):
        x = torch.istft(mag * phase, FFT, HOP, window=window, length=n)
        rebuilt = torch.stft(x, FFT, HOP, window=window, return_complex=True)
        phase = rebuilt / rebuilt.abs().clamp_min(1e-8)
    y = torch.istft(mag * phase, FFT, HOP, window=window, length=n).numpy()
    y *= min(.09 / np.sqrt(np.mean(y*y)), .94 / max(abs(y)))
    return np.rint(y * 32767).astype("<i2")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text")
    parser.add_argument("output", type=Path)
    parser.add_argument("--model-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--voice", choices=["LJ", "Ava", "Nathan", "Daniel"], default="Ava")
    args = parser.parse_args()
    torch.set_num_threads(2)
    write(args.output, RATE, render(args.text, args.voice, args.model_dir))
