"""Measure how much energy stays near the source partials in the routine demos."""
import argparse
import wave
from pathlib import Path

import numpy as np


def audit_clip(path):
    with wave.open(str(path), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth()) != (1, 1):
            raise ValueError(f"Expected mono 8-bit PCM in {path}")
        rate = wav.getframerate()
        wav.setpos(32)  # Skip the calibration bytes inserted by the experiment.
        samples = np.frombuffer(wav.readframes(wav.getnframes() - 32), dtype=np.uint8)
    centered = samples - samples.mean()
    frequencies = np.fft.rfftfreq(len(samples), 1 / rate)
    power = np.abs(np.fft.rfft(centered * np.hanning(len(samples)))) ** 2
    if power.sum() == 0:
        raise ValueError(f"No measurable signal in {path}")
    source_bands = np.min(np.abs(frequencies[:, None] - [110, 220, 330]), axis=1) <= 3
    return 100 * power[source_bands].sum() / power.sum(), frequencies[power.argmax()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    directory = parser.parse_args().directory
    for path in [directory / "audio-input.wav", *sorted(directory.glob("audio-reuse-*.wav"))]:
        retained, strongest = audit_clip(path)
        print(f"{path.name}  {retained:6.2f}% in original bands  {strongest:7.1f} Hz strongest")


if __name__ == "__main__":
    main()
