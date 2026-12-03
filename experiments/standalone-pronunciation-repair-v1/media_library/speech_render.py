"""Deterministic magnitude-to-PCM reconstruction strategies."""
import numpy as np

RATE, FFT, HOP = 11025, 256, 55
STRATEGIES = ("griffin-49", "griffin-12", "minimum-phase", "minimum-phase-12", "momentum-24")


def interpolate(spectrum, size):
    target = np.linspace(0, spectrum.shape[-1] - 1, size)
    low = np.floor(target).astype(int)
    high = np.minimum(low + 1, spectrum.shape[-1] - 1)
    return spectrum[..., low] * (1 - (target - low)) + spectrum[..., high] * (target - low)


def minimum_phase(magnitude):
    cepstrum = np.fft.irfft(np.log(np.maximum(magnitude, 1e-7)), n=FFT)
    cepstrum[:, 1:FFT//2] *= 2
    cepstrum[:, FFT//2+1:] = 0
    return np.exp(1j * np.fft.rfft(cepstrum).imag)


def synthesize(log_spectra, durations, strategy):
    if strategy not in STRATEGIES:
        raise ValueError(f"Unknown speech strategy {strategy}")
    durations = np.clip(durations, 0.06, 1.4)
    log_mag = np.concatenate([interpolate(s, max(3, round(d * RATE / HOP)))
                              for s, d in zip(log_spectra, durations)], axis=-1)
    magnitude = np.expm1(np.clip(log_mag, 0, 8)).T / 8
    window = np.hanning(FFT + 1)[:-1]
    offsets = np.arange(len(magnitude))[:, None] * HOP + np.arange(FFT)
    samples = int(offsets[-1, -1] + 1)
    normalization = np.bincount(offsets.ravel(), np.tile(window**2, len(offsets)), minlength=samples)
    norm = np.maximum(normalization, 1e-8)
    use_minimum_phase = strategy.startswith("minimum-phase")
    if use_minimum_phase:
        phase = minimum_phase(magnitude)
    else:
        rng = np.random.default_rng(190)
        phase = np.exp(2j * np.pi * rng.random(magnitude.shape))
    iterations = 1 if strategy == "minimum-phase" else int(strategy.rsplit("-", 1)[-1])
    previous = None
    transform_passes = 2 if use_minimum_phase else 0
    for step in range(iterations):
        frames = np.fft.irfft(magnitude * phase, n=FFT)
        audio = np.bincount(offsets.ravel(), (frames * window).ravel(), minlength=samples)
        audio /= norm
        transform_passes += 1
        if step == iterations - 1:
            break
        rebuilt = np.fft.rfft(audio[offsets] * window)
        transform_passes += 1
        update = rebuilt
        if strategy == "momentum-24" and previous is not None:
            update = rebuilt - 0.8 * previous
        phase = update / np.maximum(abs(update), 1e-8)
        previous = rebuilt
    audio = audio[FFT // 2:-FFT // 2]
    scale = min(0.085 / max(np.std(audio), 1e-8), 0.92 / max(np.max(abs(audio)), 1e-8))
    return audio * scale, transform_passes * len(magnitude)


def waveform(log_spectra, durations):
    return synthesize(log_spectra, durations, STRATEGIES[0])[0]
