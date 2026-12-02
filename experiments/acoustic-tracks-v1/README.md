# Finding frequency sweeps in field recordings

A frozen neural network ranks candidate sweep locations. A numerical fitter estimates each sweep and a selection rule chooses how many to keep. This release tests whether allowing a smooth environmental background alongside those sweeps helps the system count them.

On fifteen held-out recordings of rain, sea waves and crackling fire, the joint model produced 40 fewer unmatched predictions at equal signal and background power. It also missed three sweeps the baseline recovered in aggregate.

| Held-out condition | Model | Recovered of 75 injected sweeps | Unmatched predictions | Background-only clips assigned tracks |
|---|---|---:|---:|---:|
| 0 dB | Background or sweeps | 59 | 45 | 0/15 |
| 0 dB | Background plus sweeps | 56 | 5 | 1/15 |
| 0 dB | Joint model with one refit | 56 | 5 | 1/15 |
| −15 dB | Background or sweeps | 12 | 8 | Untested |
| −15 dB | Background plus sweeps | 14 | 5 | Untested |
| −15 dB | Joint model with one refit | 13 | 4 | Untested |

Each recording contributed a one-second excerpt. At 0 dB we tested it alone, with one synthetic sweep and with four. The weak-signal test reused the same excerpts and injections. A prediction matched a sweep if its mean frequency error was at most 25 Hz under one-to-one assignment. Only injected sweeps have ground truth. The comparison fixes the neural weights, 192 fit samples, 32 validation samples and per-track penalty. Background selection and fitting are explicit computations. These recordings provide limited evidence about other environments.

[Study protocol](artifacts/growing-coordinates/joint-field-s7uz7k1o/protocol.json) · [Per-recording decisions](artifacts/growing-coordinates/joint-field-s7uz7k1o/results.json) · [Preceding experiments, controls and negative results](artifacts/growing-coordinates/RESULTS.md)

## Replay on Apple Silicon

Install FFmpeg and place it on your PATH. From this directory run the commands below. The program writes a new joint-field directory and prints its name.

```sh
python3 -m venv .venv
.venv/bin/pip install numpy==2.5.5 mlx==0.32.4 pillow==13.0.0
shasum -a 256 -c SHA256SUMS
OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 .venv/bin/python -m media_library.joint_background_tracks
```

Compare the new results.json with the released decisions using cmp. The package includes the frozen proposal weights, locked penalty, original WAVs and source manifests with hashes. Karol J. Piczak and the individual field recordists are credited in the included ESC-50 license. ESC-10 recordings are distributed under CC BY 3.0. [Clip attribution and terms](artifacts/acoustic-backgrounds/esc10-test/LICENSE) · [Original cohort](artifacts/acoustic-backgrounds/esc10-test/manifest.json) · [Held-out cohort](artifacts/acoustic-backgrounds/esc10-test/manifest-followup.json)
