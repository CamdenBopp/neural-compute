"""Compare control capacity and source-specific compression on frozen speech timings."""
import argparse
from pathlib import Path

import numpy as np
from scipy.linalg import svd

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_say_timing as timing
from media_library import unified_speech_strategy as speech
from media_library import unified_speech_word_repair as repair

from .experiment import save
from .split_excitation import RANK, SplitProduction, measured_controls
from .word_production import BANK, WIDTH, sentence


def fit_controls(tracks, rank):
    cells, frames, features = tracks.shape
    mean = tracks.mean(axis=0)
    scale = tracks.reshape(-1, features).std(axis=0).clip(min=.08)
    centered = ((tracks - mean) / scale).reshape(cells, -1)
    u, singular, directions = svd(centered, full_matrices=False, lapack_driver="gesdd")
    coefficients = u[:, :rank] * singular[:rank]
    basis = directions[:rank]
    reconstructed = (coefficients @ basis).reshape(tracks.shape) * scale + mean
    checkpoint = dict(coefficients=coefficients, basis=basis, mean=mean, scale=scale)
    return reconstructed, checkpoint


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    samples = connected.samples(BANK / "connected-word-bank")
    keys = sorted(samples)
    measured = np.stack([measured_controls(timing.trim_unit(samples[key])) for key in keys])
    del samples

    cells, frames, features = measured.shape
    frozen = Path("artifacts/resonance/split-excitation-1")
    with np.load(frozen / "split-controls.npz") as archive:
        if archive["keys"].tolist() != [list(map(str, key)) for key in keys]:
            raise ValueError("The carrier bank differs from the frozen rank-96 experiment")
        old_coefficients = archive["coefficients"]
        old_basis = archive["basis"]
        old_mean = archive["mean"]
        old_scale = archive["scale"]
    previous = (old_coefficients @ old_basis).reshape(measured.shape) * old_scale + old_mean
    if not np.array_equal(old_mean, measured.mean(axis=0)):
        raise ValueError("Measured controls differ from the saved experiment")
    limit = old_coefficients.size + old_basis.size + old_mean.size + old_scale.size
    contour_indices = [WIDTH, 2 * WIDTH + 1, 2 * WIDTH + 2]
    noise_start = WIDTH + 1
    contours = measured[:, :, contour_indices]
    # Reserve exact gain and pitch trajectories within the old parameter budget.
    lane_rank = (limit - contours.size - 2 * WIDTH * (frames + 1)) // (2 * (cells + frames * WIDTH))
    harmonic, harmonic_params = fit_controls(measured[:, :, :WIDTH], lane_rank)
    noise, noise_params = fit_controls(measured[:, :, noise_start:noise_start + WIDTH], lane_rank)
    structured = measured.copy()
    structured[:, :, :WIDTH] = harmonic
    structured[:, :, noise_start:noise_start + WIDTH] = noise
    structured_params = {f"{lane}_{name}": value for lane, parameters in
                         (("harmonic", harmonic_params), ("noise", noise_params))
                         for name, value in parameters.items()}
    structured_params["contours"] = contours
    wider, wide_params = fit_controls(measured, 2 * RANK)
    contour_oracle = previous.copy()
    contour_oracle[:, :, contour_indices] = contours
    variants = {"split-rank192": wider, "source-specific": structured, "rank96-exact-contours": contour_oracle}
    counts = {"split-rank96": limit, "split-rank192": sum(v.size for v in wide_params.values()),
              "source-specific": sum(v.size for v in structured_params.values()),
              "rank96-exact-contours": limit + contours.size}
    if counts["source-specific"] > limit:
        raise ValueError("Source-specific model exceeded the original parameter budget")
    np.savez_compressed(out / "rank192-controls.npz", keys=np.array(keys).astype(str), **wide_params)
    np.savez_compressed(out / "source-specific-controls.npz", keys=np.array(keys).astype(str), **structured_params)
    lookup = {key: i for i, key in enumerate(keys)}
    source = {row["uid"]: row for row in speech.load(BANK / "fresh-50/candidates.json")}
    engine = SplitProduction()
    rows = []
    for ordinal, row in enumerate(speech.load(frozen / "audio.json")):
        uid = row["uid"]
        spec = source[uid]
        voice = spec["voice_index"]
        paths = {name: row["files"][name] for name in ("recorded", "say")}
        for name, trajectories in variants.items():
            wave = sentence(engine, spec, lambda word: trajectories[lookup[voice, word]], ordinal)
            path = out / f"{uid}-{name}.wav"
            repair.emit(path, wave)
            paths[name] = str(path)
        rows.append(dict(row, files=paths))
        if ordinal % 6 == 5:
            print(ordinal + 1, "matched capacity renders", flush=True)
    save(out / "audio.json", rows)
    save(out / "protocol.json", dict(cases=len(rows), known_training_cells=cells, spectral_frames=frames,
         structured_rank_per_lane=lane_rank, float_parameters_excluding_keys=counts,
         normalized_training_mse={name: float(np.mean(((tracks - measured) / old_scale)**2))
                                  for name, tracks in {"split-rank96": previous, **variants}.items()},
         inference="Fixed schedules, familiar voices and whole-word keys. All acoustic controls come from "
                   "word-bank targets or fits. The audio renderer receives no speech samples or captured phase.",
         diagnostic="The exact-contour intervention changes only stored gain and pitch trajectories "
                    "and has a larger budget. Source-specific compression reserves those same contours "
                    "within the rank-96 budget by fitting the spectra independently."))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
