# Source–filter native identifiability control

This completes the first native baseline, not the speech-learning objective. No neural model, stock speech engine, pretrained media generator or human vowel label participates in this experiment. The historical learned periodic vowel model remains unchanged.

The [registered 45-case experiment](../artifacts/source_filter/native-identifiability-1/plan.json) uses a three-resonator all-pole filter at 16 kHz. Three supplied center sets share bandwidths of 70, 100 and 140 Hz. Nine clips use seeded broadband excitation; 36 use band-limited periodic excitation at 90, 140, 220 or 300 Hz, with three starting phases for each filter/pitch pair. Initial filter transients are removed. A native sixth-order least-squares autoregressive fit receives only each waveform, without its true parameters.

Pitch and resonance parameters are separate because the architecture explicitly makes them separate. This is supplied mathematical structure, not a learned discovery. Pole-angle centers are the measured target, rather than the largest sampled spectral peak of a harmonic waveform or a perceptually identified vowel formant. This all-pole preflight is not a reproduction of DDSP's harmonic-plus-filtered-noise neural architecture.

## Results

All nine broadband cases pass the predeclared limits of 50 Hz maximum center error and 80 Hz maximum bandwidth error. All 45 fits yield three stable conjugate pole pairs. The three-phase periodic cases are deterministic numerical controls, not independent model-training seeds.

| Excitation | Cases | Median maximum center error, Hz | Worst center error, Hz | Median maximum bandwidth error, Hz |
|---|---:|---:|---:|---:|
| Broadband | 9 | 1.86 | 3.19 | 3.98 |
| Periodic 90 Hz | 9 | 7.00 | 7.63 | 10.28 |
| Periodic 140 Hz | 9 | 10.31 | 15.32 | 29.34 |
| Periodic 220 Hz | 9 | 27.46 | 28.27 | 45.52 |
| Periodic 300 Hz | 9 | 36.03 | 51.65 | 61.04 |

On these synthetic cases, higher-pitch periodic excitation makes the native fit less accurate even though the supplied filter parameters stay fixed. The fit's white-innovation assumption matches broadband excitation and is violated by periodic input. Thus a later neural parameter error needs to be interpreted alongside signal identifiability and a native fit, rather than immediately blamed on learned arithmetic. This finite result does not establish that all formant estimators fail at high pitch or that this estimator is optimal.

Three software tests pass: pole angles/widths/stability, cascade versus independent sixth-order recurrence, and waveform-only fitting on a separate broadband fixture. A further [artifact audit](../artifacts/source_filter/native-identifiability-1/audit.json) reconstructs every excitation, applies an inverse filter to every saved waveform, verifies stable pole/width consistency, checks least-squares normal equations and recomputes the recorded metrics. All 45 cases pass. WAV files have an explicit per-clip playback scaling; fitting uses the original floating-point samples. No listening or speech-intelligibility result is claimed.

The [complete metrics](../artifacts/source_filter/native-identifiability-1/metrics.json), [descriptive table](../artifacts/source_filter/native-identifiability-1/descriptive-analysis.json), floating-point signals, WAV files, source archive and all seeds are retained. Concurrent numerical-controller training makes these unsuitable as throughput measurements. No additional dependency was installed and no external implementation was incorporated.

## Controlled next steps

Use fresh, registered synthetic parameter draws for any learned predictor and independent test sets, preserving these now-inspected controls. Compare amortized learned parameter estimation with native fitting on identical clips and report pitch, center, bandwidth and multiresolution spectral errors separately. Do not pass true pitch to only the preferred method. Compare the existing learned cycle renderer when the current neural-training study has exited, without silently replacing its learned sine approximation with exact native sine.

Teacher-voice fitting, learned controls, unvoiced/voiced mixtures, transitions, consonants and connected speech remain unfinished. A successful native filter or saved WAV is not evidence of neural acquisition, multimodal transfer or unified computation. The next learner must provide an advantage beyond this supplied DSP baseline before a larger speech architecture is justified.
