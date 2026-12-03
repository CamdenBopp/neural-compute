# Can an image curriculum supply a callable byte routine?

Across three seeds, compression of verified image programs recovered the planted three-instruction routine each time. Keeping that routine callable raised exact recovery of held-out byte functions applied to PCM from 5/72 to 72/72 at the prespecified search budget. With a larger budget both conditions recovered every target function. The acoustic audit below found that the rendered examples lost most of their energy at the source frequencies.

## Experiment

Each curriculum contained a different recurring sequence drawn from six byte operations. A frozen neural predictor ranked candidate instructions. Search solved 36 image lessons per seed. A compression algorithm inspected the solutions and could give one repeated sequence a callable name if the definition saved instructions overall. The 24 audio tests per seed wrapped the recurring sequence on both sides, whereas each image lesson wrapped it on only one side. The held-out functions were distinct from the training functions across the full byte domain. All arms received the same calibration values. Success required agreement on every possible input byte and the entire rendered output.

## Results

| Available at audio test | Exact recovery out of 72 |
|---|---:|
| Frozen model with primitive search | 5 |
| Frozen model with primitive search and a random three-operation routine | 5 |
| Frozen model with primitive search and the mined routine | 72 |
| Frozen model with primitive search and the planted routine supplied directly | 72 |
| Fine-tuned on verified image solutions, primitive search | 5 |
| Fine-tuned on unrelated programs, primitive search | 5 |

Each arm had a budget of 1,100 candidate extensions and 1,300 primitive evaluations per test. A call to a mined routine counted as one candidate extension but consumed its full primitive cost. In 68 of the 72 successful mined-library solutions the program actually called the routine. The mined library used 14,716 total candidate extensions against 74,449 with primitives alone, charging each unsolved task its full candidate budget. These totals exclude acquisition and training.

| Candidate budget | Recurring, primitives | Recurring, with library | Unrelated, primitives | Unrelated, with library |
|---:|---:|---:|---:|---:|
| 250 | 5 | 42 | 0 | 0 |
| 1,100 | 5 | 72 | 0 | 0 |
| 5,000 | 45 | 72 | 50 | 44 |
| 12,000 | 72 | 72 | 72 | 72 |

The specificity audit used 72 additional five-operation targets without the mined sequence and excluded functions expressible in three or fewer operations. The comparisons within each pair of columns use identical targets. Adding the irrelevant routine sometimes consumed budget.

The fine-tuned predictor reproduced all 108 image lessons from its weights in one attempt. On audio it solved 0/72 that way, as did the base and unrelated-training controls. Allowing search with those fine-tuned weights yielded the same total as the base model at the primary budget.

## Interpretation and limits

Callable reuse shortened search for a recurring byte transformation. The experimenter supplied the primitive vocabulary, planted recurrence, and explicitly mapped image intensities and audio samples to the same byte space. The compression algorithm created the routine. These data leave open whether a model can identify corresponding operations across different encodings, invent the abstraction through weight updates, or generalize after training on several distinct routines. There were three independent curricula. The 72 tasks share those three routines.

## Acoustic audit

The listening check described the source as a waving tone and the first transformed clip as more like a car motor. The reference for the original verifier was the target byte operation applied to the PCM. Agreement with that reference established exact execution. It gave no score for preserving the source tone, for producing a specified sound, or for avoiding audible artifacts.

A spectral audit excluded the first 32 calibration samples, removed the DC offset, and measured the fraction of energy within 3 Hz of the source partials at 110, 220, and 330 Hz. It used a Hann window on each saved clip.

| Clip | Energy near source partials | Strongest frequency bin |
|---|---:|---:|
| Source | 99.99% | 110.4 Hz |
| Transformed, seed 1729 | 2.44% | 2199.6 Hz |
| Transformed, seed 3709 | 4.73% | 989.9 Hz |
| Transformed, seed 7919 | 6.94% | 770.0 Hz |

These three saved examples show substantial changes in spectral content. They provide no positive evidence for preserving the tone. The 72/72 result applies to synthetic program recovery only. The experiment specified no acoustic target and produced no acoustic pass rate.

For an acoustic transfer experiment, specify the expected sound independently of the generated program. A gain-envelope task can share the modulation function with a visual brightness task. On held-out carriers, verify pitch, envelope rate and depth, expected sidebands, unexpected spectral energy, and clipping separately. Establish tolerances on independent reference renders and controls with wrong pitch, correct pitch but a wrong envelope, and added distortion. Keep calibration samples out of the listening clips and report listening assessments alongside the numerical scores.

Run the audit with the original run directory.

```sh
.venv/bin/python -m media_library.invent_routines_audio_audit artifacts/invented-routines/discovery-6tasgzyb
```

## Inspect or reproduce

[Protocol](discovery-6tasgzyb/protocol.json) · [Primary metrics](discovery-6tasgzyb/summary.json) · [Budget and recall audit](discovery-6tasgzyb/specificity-summary.json) · [Fine-tuned search outcomes](discovery-6tasgzyb/guidance.json) · [Example image](discovery-6tasgzyb/image-lesson-1729.png) · [Input audio](discovery-6tasgzyb/audio-input.wav) · [Transformed audio](discovery-6tasgzyb/audio-reuse-1729.wav)

Run the following from the project root. The first command produces a fresh run directory. Supply that directory to the audit commands to check a new run.

```sh
.venv/bin/python -m media_library.invent_routines
.venv/bin/python -m media_library.invent_routines_audit artifacts/invented-routines/discovery-6tasgzyb
.venv/bin/python -m media_library.invent_routines_guidance artifacts/invented-routines/discovery-6tasgzyb
```
