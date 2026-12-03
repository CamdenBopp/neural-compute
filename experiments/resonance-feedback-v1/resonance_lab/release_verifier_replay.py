"""Verify equal-energy transient concentration and a known timing shift."""
import json

import numpy as np
from scipy.signal import butter, sosfiltfilt

from .release_verifier import RATE, burst_features


def run():
    rng = np.random.default_rng(6401)
    size = round(.25 * RATE)
    time = np.arange(size) / RATE
    band = butter(4, (1600, 4700), btype="bandpass", fs=RATE, output="sos")
    noise = sosfiltfilt(band, rng.standard_normal(size))
    span = (round(.07 * RATE), round(.20 * RATE))
    output = {}
    for name, center, width in (("spread", .13, .04), ("timed", .12, .004), ("shifted", .14, .004)):
        wave = noise * np.exp(-.5 * ((time - center) / width)**2)
        wave *= .1 / np.linalg.norm(wave)
        output[name] = burst_features(wave, span)
    assert output["timed"]["peak_fraction"] > 2 * output["spread"]["peak_fraction"], output
    shift_ms = output["shifted"]["peak_ms"] - output["timed"]["peak_ms"]
    assert abs(shift_ms - 20) < 4, shift_ms
    print(json.dumps(dict(expected_shift_ms=20, detected_shift_ms=shift_ms, measurements=output), indent=2))


if __name__ == "__main__":
    run()
