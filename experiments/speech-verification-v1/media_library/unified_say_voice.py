"""Named-voice conditioning in the existing shared CAD, speech and 3D checkpoint."""
import argparse
import json
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import numpy as np
from scipy.io.wavfile import write

from . import unified_core as core
from . import unified_v2 as v2


def zero(layer):
    layer.weight = mx.zeros_like(layer.weight)
    layer.bias = mx.zeros_like(layer.bias)
    return layer


class VoiceAdapter(nn.Module):
    def __init__(self, voices):
        super().__init__()
        self.speakers = nn.Embedding(voices, 72)
        self.context = zero(nn.Linear(72, core.WIDTH))
        self.latent = zero(nn.Linear(72, v2.LATENT))
        self.profile = nn.Sequential(nn.Linear(72 + v2.LATENT, 160), nn.GELU(),
                                     zero(nn.Linear(160, core.BANDS * 8 + 1)))

    def profile_values(self, latent, speaker, speaker_id=None):
        result = self.profile(mx.concatenate([latent, speaker], axis=-1))
        return result[:, :-1].reshape(-1, core.BANDS, 8), result[:, -1]


class SayVoice(v2.UnifiedV2):
    def __init__(self, words, voices):
        super().__init__(words)
        self.voice_adapter = VoiceAdapter(voices)

    def named_speech(self, ids, flags, speaker_id):
        feature = mx.concatenate([self.words(ids).reshape(len(ids), -1), flags], axis=-1)
        speaker = self.voice_adapter.speakers(speaker_id)
        context = self.speech_input(feature) + self.temporal.context_delta(feature) + self.voice_adapter.context(speaker)
        latent = self.temporal.bridge(self.core(context)) + self.voice_adapter.latent(speaker)
        spectrum = self.temporal.spectrum(latent)
        profile, length = self.voice_adapter.profile_values(latent, speaker, speaker_id)
        time = mx.linspace(0, 7, core.SPEECH_FRAMES)
        low = mx.floor(time).astype(mx.int32)
        high = mx.minimum(low + 1, 7)
        phase = time - low
        residual = profile[:, :, low] * (1 - phase) + profile[:, :, high] * phase
        base_duration = core.Unified.__call__(self, "speech", (ids, flags))[:, -1]
        return spectrum + .6 * residual, base_duration + .7 * length


def emit(network, text, vocab, speaker, output):
    ids, flags = (mx.array(x) for x in core.speech_inputs(text, 1, vocab))
    spectra, duration = network.named_speech(ids, flags, mx.full((len(ids),), speaker, dtype=mx.int32))
    audio = core.waveform(np.array(spectra), np.exp(np.clip(np.array(duration), -3, 1)))
    write(output, core.RATE, np.rint(audio * 32767).astype("<i2"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("checkpoint", type=Path)
    cli.add_argument("text", nargs="?")
    cli.add_argument("output", type=Path, nargs="?")
    cli.add_argument("--voice")
    cli.add_argument("--list-voices", action="store_true")
    args = cli.parse_args()
    root = args.checkpoint.parent
    vocab = json.loads((root / "vocabulary.json").read_text())
    inventory = json.loads((root / "voices.json").read_text())
    if args.list_voices:
        for voice in inventory:
            print(f"{voice['name']} ({voice['locale']})  {voice['train']} recordings")
    else:
        indices = {row["name"]: index for index, row in enumerate(inventory)}
        if args.voice not in indices or args.text is None or args.output is None:
            cli.error("Provide text, an output file and a supported --voice, or use --list-voices")
        network = SayVoice(len(vocab), len(inventory))
        network.load_weights(str(args.checkpoint))
        emit(network, args.text, vocab, indices[args.voice], args.output)
