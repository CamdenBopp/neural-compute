# Learning which audio repairs to propose, verify and keep

Can a model learn an edit from a drawing and apply it to sound? This release follows a visually taught bend from its first grayscale examples through selection and verification on noisy acoustic tracks. The foreground trajectories are synthetic. The background sounds are real field recordings. The project supplies the coordinate mapping, action vocabulary, fitter and waveform model.

| Experiment | Result | Evidence |
|---|---|---|
| Visual bend transfer | On curved audio, a 13-weight profile learned from 128 drawings recovered 245 of 432 tracks within 10 Hz. The exact mathematical bend also recovered 245, translation recovered 232, and shuffled visual training recovered 235. | [Study outcomes](artifacts/growing-coordinates/visual-bend-lsznu8a7/summary.json) |
| Choosing one edit | Across two cohorts the frozen visual proposal and fixed waveform verifier recovered 676 tracks, versus 668 for direct template matching and 647 expected for a random edit on the same targets. | [Proposal controls](artifacts/growing-coordinates/phase-proposal-controls-5k9vvzpx/summary.json) |
| Choosing one track | With one waveform check per scene, an audio-outcome-trained selector recovered 668 of 1,080 tracks on two cohorts, versus 637 using visual confidence and 628 for the untouched fit. | [One-check results](artifacts/growing-coordinates/one-check-localization-lrt4_oea/summary.json) |
| Changing the threshold | On 810 fresh mixtures, a scene-conditioned threshold recovered 1,796 of 3,240 tracks, versus 1,792 with the conservative rule and 1,798 with the simpler relaxed rule. | [Latest evaluation](artifacts/growing-coordinates/context-bend-threshold-d8j8ty92/summary.json) |

These are separate experiments. Comparisons use their own denominators and controls. The [research log](artifacts/growing-coordinates/RESULTS.md) gives the training and evaluation splits, negative results and limits of each claim. The [NVIDIA paper review](docs/NEMOTRON_IMAGE_REVIEW.md) explains the inspiration for testing localized repairs.

## Release contents

Since the repair-selection-v1 release, the project added 33 Python modules, 20 research-log sections, 47 run directories and 32 ESC-10 WAVs. The directories include checkpoints, protocols, per-scene results, random and oracle controls, and replay outputs. Two directories contain only the protocols written before an audit startup failed: curved-repair-audit-g8imezsu and one-check-family-shift-4cgj1b79. The completed [curved repair audit](artifacts/growing-coordinates/curved-repair-audit-7pm9ljrg/summary.json) records the successful replay. Earlier inputs and supporting modules are bundled so the latest evaluation can run directly from this directory.

The package contains 110 ESC-10 recordings. The 32 new clips, including those excluded for silent evaluation windows, have individual checksums. [New recording manifest](artifacts/growing-coordinates/repair-category-shift-e3un_esn/manifest.json) · [ESC-10 attribution and license](artifacts/acoustic-backgrounds/esc10-test/LICENSE)

## Replay on Apple Silicon

Use Python, FFmpeg on PATH and the dependencies below. Run from this directory. The last command trains the two threshold classifiers on archived inputs and regenerates the prospective evaluation in new directories under artifacts/growing-coordinates.

```sh
shasum -a 256 -c SHA256SUMS
python3 -m venv .venv
.venv/bin/pip install numpy==2.5.5 mlx==0.32.4 pillow==13.0.0
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -m media_library.context_bend_threshold
```

Compare the archived and prospective decision files printed by the run with [the released threshold evaluation](artifacts/growing-coordinates/context-bend-threshold-d8j8ty92/summary.json). For a smaller replay using only cached observations, run the command below and compare its totals with [the reference](artifacts/growing-coordinates/learn-phase-confidence-titf2en5/summary.json).

```sh
.venv/bin/python -m media_library.learn_phase_confidence artifacts/growing-coordinates/nonlinear-phase-rw89wtfz
```
