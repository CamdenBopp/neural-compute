# Recognizing visual transformations in speech

Can a system recognize a reversal or fold learned from images when someone demonstrates it on speech? This release freezes two image-trained coordinate models, composes their time-index mappings into seven distinct candidates, and lets a selector query amplitudes from a transformed clip. The selector sees the entire input clip and knows the capture gain and noise bounds. It accepts when exactly one candidate can explain every queried amplitude.

## Four measurements per demonstration

| Input | Targeted correct / supported | Random correct / supported | Targeted false accepts / unsupported | Random false accepts / unsupported |
|---|---:|---:|---:|---:|
| Speech | 252/259 | 238/259 | 7/74 | 5/74 |
| Quantized speech | 235/259 | 220/259 | 7/74 | 6/74 |
| Unique calibration values | 259/259 | 259/259 | 0/74 | 0/74 |
| Silence | 0/259 | 0/259 | 0/74 | 0/74 |

Each of 37 recordings from two speakers contributed one 4,093-sample crop, reused across seven supported transformations and two unsupported controls (a one-sample rotation and sign inversion). Correctness required the selected mapping to match an independent integer-index oracle at three other lengths. Targeted probing improved recognition on this cohort while allowing two additional false accepts. The experiment measures recognition of existing functions under simulated gain and noise. New-skill acquisition, speech synthesis quality and performance on other speakers remain unmeasured.

## Replay

From this directory on Apple Silicon, install the tested dependencies into a virtual environment and run the study. The script writes its replay into a new directory under `artifacts/growing-coordinates`. Compare its results.json with the released file using `cmp`.

```sh
python3 -m venv .venv
.venv/bin/pip install numpy==2.5.5 pillow==13.0.0 mlx==0.32.4
.venv/bin/python -m media_library.speech_probe_study
```

The two checkpoints, source recordings, protocol and decisions at budgets of 1, 2, 4 and 8 are included. To check the release files on macOS run `shasum -a 256 -c SHA256SUMS`.

Speech Commands recordings are credited to Pete Warden and contributors under CC BY 4.0. LJ Speech recordings are read by Linda Johnson and annotated by Keith Ito. The publisher identifies them as public domain in the US. The included WAVs are the source clips used by the study. Cropping and quantization happen in memory. [Speech Commands credits](artifacts/source_filter/human-commands-1/ATTRIBUTION.md) · [LJ Speech credits](artifacts/source_filter/lj-limited-1/SOURCE.md)
