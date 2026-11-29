"""Fit a small speech-like periodic waveform bank from stock TTS labels."""

import argparse
import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np

from experiment import environment
from primitives import errors, load_model, write_image
from vowel_synthesis import HARMONICS, TOKENS, harmonic_features, make_voice, predict_waveforms


def prepare_corpus(directory, voice):
    if not all(shutil.which(command) for command in ['say', 'ffmpeg']):
        raise ValueError('Preparing vowel labels requires macOS say and ffmpeg')
    directory.mkdir(parents=True, exist_ok=True)
    records = []
    for token in TOKENS:
        source = directory / f'{token}.aiff'
        subprocess.run(['say', '-v', voice, '-r', '100', '-o', str(source), token], check=True, capture_output=True)
        converted = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(source), '-ac', '1', '-ar', '16000',
                                    '-f', 'f32le', '-'], check=True, capture_output=True)
        audio = np.frombuffer(converted.stdout, dtype='<f4').astype(np.float64)
        if len(audio) < 2048 or not np.all(np.isfinite(audio)):
            raise ValueError(f'Insufficient teacher audio for {token}')
        starts = np.arange(0, len(audio) - 1024, 64)
        energies = np.array([np.mean(audio[start:start + 1024] ** 2) for start in starts])
        window_start = int(starts[np.argmax(energies)])
        window = audio[window_start:window_start + 1024]
        window = window - np.mean(window)
        correlation = np.correlate(window, window, mode='full')[1023:]
        if correlation[0] < 1e-8:
            raise ValueError('Teacher voice generated silence')
        # Fixed 80..400 Hz search range, with no phoneme-specific tuning.
        lags = np.arange(40, 201)
        candidates = lags[(correlation[lags] > correlation[lags - 1]) & (correlation[lags] >= correlation[lags + 1])]
        if not len(candidates):
            raise ValueError(f'No periodic teacher region for {token}')
        best = float(np.max(correlation[candidates]))
        period = int(candidates[correlation[candidates] >= 0.9 * best][0])
        start = max(0, min(window_start + 512 - 4 * period, len(audio) - 8 * period))
        block = audio[start:start + 8 * period].reshape(8, period)
        cycle = np.mean(block, axis=0)
        cycle = cycle - np.mean(cycle)
        coherence = float(np.sqrt(np.mean(cycle ** 2)) / max(np.sqrt(np.mean(block ** 2)), 1e-12))
        if coherence < 0.1 or np.max(np.abs(cycle)) < 1e-5:
            raise ValueError(f'Unstable periodic teacher extraction for {token}')
        cycle = 0.9 * cycle / np.max(np.abs(cycle))
        phase = np.arange(1024) / 1024
        target = np.interp(phase, np.arange(period + 1) / period, np.r_[cycle, cycle[0]])
        records.append({'token': token, 'source': str(source), 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                        'teacher_samples': len(audio), 'sample_rate': 16000, 'window_start': window_start,
                        'estimated_period_samples': period, 'estimated_pitch_hz': 16000 / period,
                        'cycle_coherence': coherence, 'cycle': target.tolist()})
    corpus = {'teacher': 'macOS stock speech synthesis', 'voice': voice, 'records': records,
              'limits': 'Teacher words are not phoneme-aligned. Software selects and averages a periodic voiced region, normalizes amplitude and resamples one cycle. Targets are these periodic cycles, not full speech waveforms.'}
    (directory / 'corpus.json').write_text(json.dumps(corpus, indent=2) + '\n')
    return corpus


def periodic_targets(corpus, phase):
    return np.column_stack([np.interp(phase % 1, np.arange(1025) / 1024, record['cycle'] + record['cycle'][:1])
                            for record in corpus['records']]).astype(np.float32)


def main():
    root = Path(__file__).parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--steps', type=int, default=3000)
    parser.add_argument('--voice', default='Samantha')
    parser.add_argument('--corpus', type=Path, default=root / 'artifacts/speech-teacher')
    parser.add_argument('--primitives', type=Path, default=root / 'artifacts')
    parser.add_argument('--output', type=Path, default=root / 'artifacts/vowels')
    parser.add_argument('--load', action='store_true')
    args = parser.parse_args()
    if args.steps < 1:
        parser.error('--steps must be positive')
    corpus_path = args.corpus / 'corpus.json'
    corpus = json.loads(corpus_path.read_text()) if corpus_path.is_file() else prepare_corpus(args.corpus, args.voice)
    if [r['token'] for r in corpus['records']] != TOKENS:
        raise ValueError('Unexpected corpus token ordering')
    if corpus['voice'] != args.voice:
        raise ValueError('Cached corpus voice differs from requested teacher voice')
    args.output.mkdir(parents=True, exist_ok=True)
    mx.random.seed(args.seed)
    sine = load_model(args.primitives / 'compute.safetensors')
    model = make_voice()
    checkpoint = args.output / 'vowel-head.safetensors'
    phase = np.arange(1024) / 1024
    features = harmonic_features(sine, phase)
    targets = periodic_targets(corpus, phase)
    optimizer = optim.Adam(learning_rate=0.01)

    def loss_fn(model, x, y):
        return mx.mean((model(x) - y) ** 2)

    loss_and_grad = nn.value_and_grad(model, loss_fn)
    start = time.perf_counter()
    if args.load:
        model.load_weights(str(checkpoint))
        seconds = None
    else:
        rng = np.random.default_rng(args.seed)
        for step in range(args.steps):
            indices = rng.integers(0, len(phase), 256)
            loss, grads = loss_and_grad(model, mx.array(features[indices]), mx.array(targets[indices]))
            optimizer.update(model, grads)
            mx.eval(model.parameters(), optimizer.state, loss)
            if step % 500 == 0 or step == args.steps - 1:
                print(f'Vowel head step {step}: loss {loss.item():.8f}', flush=True)
        seconds = time.perf_counter() - start
        model.save_weights(str(checkpoint))
    # Coordinates differ from the training phase grid, including the seam.
    test_phase = np.linspace(0, 1, 4097)
    actual = predict_waveforms(sine, model, test_phase)
    restored = make_voice()
    restored.load_weights(str(checkpoint))
    reloaded = predict_waveforms(sine, restored, test_phase)
    if not np.array_equal(actual, reloaded):
        raise RuntimeError('Vowel checkpoint reload changed waveforms')
    expected = periodic_targets(corpus, test_phase)
    metrics = {token: errors(expected[:, i], actual[:, i]) for i, token in enumerate(TOKENS)}
    spectra = []
    for i, token in enumerate(TOKENS):
        reference_fft = np.abs(np.fft.rfft(expected[:-1, i]))
        actual_fft = np.abs(np.fft.rfft(actual[:-1, i]))
        similarity = float(np.dot(reference_fft, actual_fft) / (np.linalg.norm(reference_fft) * np.linalg.norm(actual_fft)))
        spectra.append({'token': token, 'magnitude_spectrum_cosine_similarity': similarity})
    write_image(args.output / 'learned-waveforms.png', np.repeat(actual.T, 32, axis=0))
    passed = all(m['rmse'] < 0.03 and m['max_absolute_error'] < 0.15 for m in metrics.values()) and all(s['magnitude_spectrum_cosine_similarity'] > 0.98 for s in spectra)
    report = {
        'experiment': 'learned_stock_voice_periodic_vowel_bank', 'environment': environment(),
        'seed': args.seed, 'steps': None if args.load else args.steps, 'training_seconds': seconds,
        'parameters': HARMONICS * 2 * len(TOKENS), 'harmonics': HARMONICS,
        'corpus_sha256': hashlib.sha256(corpus_path.read_bytes()).hexdigest(),
        'sine_sha256': hashlib.sha256((args.primitives / 'compute.safetensors').read_bytes()).hexdigest(),
        'waveform_errors': metrics, 'spectral_similarity': spectra,
        'periodic_reconstruction_gates_passed': bool(passed), 'checkpoint_reload_max_error': 0.0,
        'limits': 'A learned linear head combines features supplied by the previously learned sine network. It reconstructs five software-extracted periodic stock-TTS cycles. It does not learn language, phoneme segmentation, rhythm, consonants or natural connected speech. Pitch changes also move formants. Numerical/spectral verification does not establish perceived vowel identity or intelligibility.',
    }
    suffix = '-reloaded' if args.load else ''
    (args.output / f'vowel-metrics{suffix}.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
    if not passed:
        raise SystemExit('Periodic reconstruction gate failed; inspect vowel-metrics.json')


if __name__ == '__main__':
    main()
