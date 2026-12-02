# Choosing repairs from visual lessons and audio feedback

Can a computational system learn which repairs to try? These experiments fit four frequency sweeps in environmental recordings. A frozen proposal network and a numerical fitter generate candidate track sets. A small learned selector can then nominate alternatives. The audio verifier picks among the nominations. The release covers 23 experiments on direction, repair, background noise, visual transfer, measurement choice and feedback-based learning.

## Latest result

A linear selector trained to predict the within-recording rank of withheld audio error nominated useful repairs without trajectory labels for this stage. Each shortlist kept the original magnitude winner and added three alternatives. The same verifier made the final choice. Training used 30 recording sources and evaluation used 18 disjoint sources. Each evaluation column contains 144 injected tracks, matched within a mean trajectory error of 10 Hz.

| Nomination rule or training target | Parallel sweeps | Off-center crossings | Near misses |
|---|---:|---:|---:|
| Existing magnitude rule | 95 | 119 | 109 |
| Raw withheld magnitude error | 93 | 119 | 108 |
| Within-recording rank of withheld error | 100 | 121 | 109 |
| True matched track count | 101 | 121 | 108 |

The raw-error arm was the primary comparison. Its crossing result tied the existing rule. The rank-based control gained two tracks. The previous studies used these evaluation recordings, and distinct spectrogram bins can share raw waveform samples. The fitter, repair operations and track count were supplied. An earlier image-trained selector improved the contents of shortlists on new field sources; the audio verifier often failed to realize those gains. The research log includes failed controls, crossing reversals and the cost of additional searches.

[Research log](artifacts/growing-coordinates/RESULTS.md) · [Literature review and experimental agenda](docs/RESEARCH_FRONTIER_2026-12-02.md) · [Latest protocol and per-arm results](artifacts/growing-coordinates/measurement-nominations-k5l0zfbm/summary.json) · [Separate-source visual nomination test](artifacts/growing-coordinates/nomination-holdout-eeq6qh14/summary.json)

## Replay the latest experiment on Apple Silicon

From this directory, run the commands below. The released candidate pools contain all 49 hypotheses' feature vectors, match counts and two magnitude-error measurements per scene. The first module trains from those cached arrays and prints the new output directory. Pass that directory to the second module for the scale and reverse-split audit.

```sh
shasum -a 256 -c SHA256SUMS
python3 -m venv .venv
.venv/bin/pip install numpy==2.5.5 mlx==0.32.4 pillow==13.0.0
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -m media_library.measurement_nominations
```

For example, after setting `replay` to the new output directory:

```sh
.venv/bin/python -m media_library.measurement_scale_audit "$replay"
cmp "$replay/results.json" artifacts/growing-coordinates/measurement-nominations-k5l0zfbm/results.json
cmp "$replay/scale-audit.json" artifacts/growing-coordinates/measurement-nominations-k5l0zfbm/scale-audit.json
```

Earlier waveform experiments also require FFmpeg on PATH. The source recordings are the 78 ESC-10 WAVs used across this series. Their SHA-256 digests and pinned URLs appear in the four cohort manifests. Attribution to Karol J. Piczak and the individual field recordists and the ESC-10 CC BY 3.0 terms are included. [Recording credits and license](artifacts/acoustic-backgrounds/esc10-test/LICENSE) · [First cohort](artifacts/acoustic-backgrounds/esc10-test/manifest.json) · [Second cohort](artifacts/acoustic-backgrounds/esc10-test/manifest-followup.json) · [30-source cohort](artifacts/growing-coordinates/floor-holdout-hghul_du/manifest.json) · [18-source cohort](artifacts/growing-coordinates/nomination-holdout-eeq6qh14/manifest.json)
