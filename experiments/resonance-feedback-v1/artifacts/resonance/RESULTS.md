# Learned resonance, feedback and recorded-word comparison

This experiment adds an independently controlled resonance operator to the existing learned sine oscillator. It keeps pitch, formant position and bandwidth separate. A learned curve maps normalized detuning to gain. Software provides phase accumulation and addressing, noise entropy, harmonic routing, filtering coordinates, numerical scaling and additive assembly. A separate analyzer reads the resulting waveform. The tested speech in the second half uses the earlier recordings as a teacher or a paired control.

The cortical speech study motivates separate harmonic and noise paths. DIVA motivates training feedback against tolerable regions, which we evaluated alongside exact proportional targets. DDSP motivates using inspectable intermediate audio controls. The study here is a computational experiment with those ideas. [Feedforward and feedback speech study](https://pmc.ncbi.nlm.nih.gov/articles/PMC10589651/) · [DIVA auditory targets](https://pmc.ncbi.nlm.nih.gov/articles/PMC3650855/) · [DDSP](https://openreview.net/pdf?id=B1x1ma4tDr)

## Closed-loop resonance

Three seeds produced separate training waveforms and parameters. Each test condition contains 80 cases per seed. The mode train/test split withholds the combination of the first two resonance centers. The harder split also moves pitch and bandwidth outside the training range. The plant applies an unknown bounded command bias. An observer can see only the generated waveform. Recovery requires every center to land within 5% of its configured range and every bandwidth within 10% of its configured range. These are range-based tolerances. The raw run files also report observer relative error in Hz coordinates and waveform envelope error.

| Controller and observer | Held combinations | Held pitch and bandwidth |
|---|---:|---:|
| Open loop | 0/240 | 0/240 |
| Proportional correction, DSP observer | 240/240 | 240/240 |
| Learned correction, DSP observer | 240/240 | 227/240 |
| Learned correction, direct learned observer | 189/240 | 33/240 |

Normalized acoustic-control error went from 0.135 open loop to 0.0155 with learned correction and DSP feedback on the harder split. Simple proportional correction was stronger at 0.0028. The test included 360 synthetic vowel-like tokens across the three seeds. All matched their prescribed prototype region. This is a synthetic acoustic classification test.

Removing broadband excitation broke both original observers. Their FFT front end had treated off-harmonic energy as a probe. Pitch detection still worked, while all measured pure-periodic recovery cases failed under the old observer. Allowing an observer to read the measured harmonic amplitudes instead recovered the planted formants under the simulated source. A network trained as a direct sparse observer still extrapolated poorly. Reusing the learned resonance kernel as an inverse model reached **192/192** on both harder combination tests, with four proportional corrections. Inversion starts with the direct network estimate and solves for controls from measured harmonics. The steps and projection are explicit. The learned kernel is shared between synthesis and this analysis. In a single matched benchmark the analytic fit was comparable. Timing observations cover 64-case batches and are not device benchmarks.

[Seed 40101](feedback-seed-40101/results.json) · [Seed 40117](feedback-seed-40117/results.json) · [Seed 40129](feedback-seed-40129/results.json) · [Excitation ablation](excitation-stress.json) · [Sparse harmonic observer](harmonic-feedback.json) · [Learned inverse](learned-inverse.json) · [Listen before and after four corrections](resonance-before-after.wav)

The same frozen normalized kernel was applied to independently generated test tones in two frequency regions. Median level error per seed was 0.200–0.224 dB against an IIR resonator on the musical example and 0.082–0.095 dB on the radio-baseband example. The control has a different digital filter topology. Both examples use known input tones in simulation. [Signal transfer and native comparisons](independent-filter-transfer.json)

## Recorded words versus learned controls

All methods below use the same 24 held-out sentences, the same familiar voices, and the same stored full-sentence timings. The vocabulary is 57 known words. The two trained decoders used the same number of clips, one per word and voice across eight voices. One was taught from recordings inside carrier phrases and the other from separately spoken words. The native voice runs locally as teacher data. Neural inference performs additive harmonic and noise synthesis using the existing oscillator and the learned resonance kernel. It makes zero external TTS calls and does not concatenate prerecorded waveform segments. The descriptor oracle reads only extracted acoustic descriptors from the connected-word clips. It supplies a control for the conditional prediction stage.

| Method | Whisper errors out of 216 | Wav2vec2 errors out of 216 |
|---|---:|---:|
| Recorded words from carrier phrases | 33 | 77 |
| Neural production trained on isolated recordings | 102 | 183 |
| Neural production trained on connected recordings | 81 | 154 |
| Measured descriptors fed into the same neural oscillator renderer | 34 | 113 |
| Rank-16 learned trajectory basis | 142 | 177 |
| Rank-96 learned trajectory basis | 41 | 122 |
| Native full sentence reference | 3 | 12 |

The larger basis retained 96.2% of variation in the training control trajectories. It stored roughly 708 kB of fitted control coefficients and directions. The model uses a whole-word key to retrieve its learned coefficients. The synthesis process runs on those controls with generated phase. The descriptor oracle lagged recorded clips on wav2vec2. Thus the waveform synthesis path also loses pronunciation cues, above the losses from predicting descriptors. One of 24 rank-96 clips and one of 24 recorded clips passed the current join threshold. The rank-96 result supports retaining the detailed acoustic information in the individual recordings rather than relying on the smaller decoder to smooth it.

[Original matched comparison](matched-word-1/scores.json) · [Trajectory comparison](trajectory-1/scores.json) · [Recorded words followed by the generated version](recorded-then-generated.wav)

## New word types and human speech

In a stricter phonetic trial, eight word types were removed from the recordings used for training. All input phonetic symbols still occur in other training words. A fixed pronunciation sequence supplies the phonetic input. None of the corresponding withheld waveforms can be replayed by a neural arm. Phone boundaries are approximate and recording-derived spectral trajectories provide the acoustic teacher. Context and recurrent state lowered the training objective while harming held-out transcription in this experiment. The connected-word comparator has stored recordings of those eight words and serves as a ceiling rather than a matched training competitor.

| Method | Whisper errors out of 230 | Wav2vec2 errors out of 230 |
|---|---:|---:|
| Recorded controls with access to the withheld words | 33 | 91 |
| Learned phoneme planner with within-word context | 103 | 173 |
| Learned phoneme planner with across-word context | 165 | 205 |
| Recurrent phoneme planner with across-word context | 154 | 198 |

The acoustic labels for phonemes were not independently aligned. The prior that neighboring sounds determine articulation does not establish that these crude timings and context examples teach that behavior. [Phoneme held-out results](phoneme-production-1/scores.json)

A separate analysis/resynthesis test trained a 14-component acoustic basis on Linda Johnson recordings from LJ Speech. Evaluation uses three reserved LJ clips and three *Lodore* clips from another work with the same reader. Whisper counted 3 errors of 66 on the learned basis, 2 on the full descriptor oracle, and 5 on the source audio. Wav2vec2 counted 5, 7, and 2 respectively. The recognizers disagree. In all derived conditions the system used descriptors measured from the corresponding human input, so these numbers do not establish that it can produce those words from text. No human voice waveform or phase is copied into the derived audio. This is an initial check of the representation on real speech. [Human analysis/resynthesis results](human-controls-1/scores.json) · [LJ Speech attribution](https://keithito.com/LJ-Speech-Dataset/) · [LibriVox source](https://librivox.org/lodore-by-mary-wollstonecraft-shelley/)

## Reproduction and open criteria

The code is in `resonance_lab` in the neural-compute workspace. The three closed-loop runs are `python -m resonance_lab.experiment artifacts/resonance/feedback-seed-SEED --seed SEED`, with seeds 40101, 40117 and 40129 and 960 training cases per seed. Run `stress`, `harmonic_feedback` and `learned_inverse` in the same module package on `artifacts/resonance` in that order. The speech comparison uses the already collected word banks and frozen benchmark timing, and the source protocols identify these inputs. Rendering uses the MLX environment. Word scoring uses the local Whisper and TorchAudio environment through Python 3.11.

The study has not established robust phoneme recognition independent of sentence context, natural coarticulation, or natural connected text-to-speech. The evidence separates teacher-aided acoustic reproduction, memorized known-word controls, and phonetic generalization. Formal human listening remains open.

## Learned timing and reference-free inference

The final comparison reused the existing named-voice checkpoint's duration predictions and kept the rank-96 acoustic production weights. It recomputed the 24 sentences from text and voice ID. The renderer read no reference waveform, timed word boundaries, or recordings. It called no external TTS service. Whisper made **39/216** errors with learned timing compared with **41/216** for the same generator on supplied timings. Wav2vec2 counted **122/216** in both arms. The two-error Whisper difference is descriptive. With this model and sample, removing the teacher clock did not increase the aggregate error. The recorded comparator on teacher timing remains stronger on wav2vec2.

[Free synthesis scores](free-speech-1/scores.json) · [Free synthesis protocol](free-speech-1/protocol.json) · [Listen to a fully generated familiar-word sentence](free-speech-1/new-23-free.wav)

## Acoustic boundary refinement

A one-pass monotonic alignment estimated phone durations from the word recordings, then trained a within-word planner to use those boundaries. The estimated duration prior is learned only from the training word types. This follow-up did not repair the withheld-word problem. The alignment variant made 332 Whisper word edits, including 222 insertions, and 167 wav2vec2 edits out of 230 reference words. The equal-time within-word model made 103 and 173 edits. The large Whisper insertion count and the small wav2vec2 improvement make this a failed refinement for intelligibility. [Refinement results](phoneme-alignment-1/scores.json)

## Independently timed phone supervision

The previous alignment refinement derived its boundaries from the same controller it was trying to improve. This follow-up uses eSpeak’s phoneme events and constrained spectral DTW to transfer boundaries onto 392 connected-word training clips. All 49 donor pronunciations matched the existing phone sequences after normalization. The eight withheld words received no donor audio or pronunciation timings. At inference, the phone timing prior learned on training recordings and the existing oscillator and resonance weights generate the waveform without eSpeak or waveform-unit retrieval.

On the same 20 sentences and 230 words, this version made 101 Whisper edits and 172 wav2vec2 edits. The equal-time within-word baseline made 103 and 173. The earlier self-alignment version made 332 and 167. On the 35 occurrences of withheld words, Whisper substitutions and deletions fell from 33 to 28. This small targeted gain did not materially change the sentence-wide counts. The independent teacher also avoided the Whisper insertion spike. The recorded comparator scored 33 and 91. This leaves pronunciation and waveform detail as unresolved even with a stronger alignment teacher.

[Donor audit](teacher-boundaries-1/donor-audit.json) · [Independent alignment results](teacher-boundaries-1/scores.json) · [Training and inference protocol](teacher-boundaries-1/protocol.json)

## Individual recordings versus the resonance renderer

This comparison runs on the same 24 new sentences and 216 words used in the earlier recorded-word test. Every arm uses the same saved full-sentence timing and familiar stock voices. The isolated arm stretches individual recordings to those timings. The carrier arms use words from other sentences. The automatic carrier arm reuses the frozen repair decisions, which were allowed to consult Whisper base.en and wav2vec2. Whisper small remained held back. The two hand-repaired clips from the earlier listening follow-up were excluded as methods because they have no across-sentence repair procedure.

| Method | Held-back Whisper word edits | Wav2vec2 word edits | Passed join check |
|---|---:|---:|---:|
| Individual recordings | 23 | 75 | 0/24 |
| Carrier recordings, fixed joins | 33 | 77 | 1/24 |
| Carrier recordings, automatic repair | 33 | 66 | 7/24 |
| Original learned rank-96 controls | 41 | 122 | 1/24 |
| Separate harmonic and residual, learned rank-96 controls | 56 | 134 | 0/24 |
| Original measured acoustic controls | 34 | 113 | 1/24 |
| Separate harmonic and residual, measured controls | 32 | 94 | 1/24 |
| Same new renderer, tied spectral envelopes, measured controls | 29 | 97 | 1/24 |
| Full-sentence teacher reference | 3 | 12 | 24/24 |

Individual recordings had the fewest held-back Whisper edits among the non-reference arms. All 24 failed the numerical join check. Automatic repair cleared seven joins with unchanged aggregate held-back word errors versus fixed carrier joins. Its wav2vec2 score is descriptive because the router already used that recognizer. These are scores on a subset of the previously frozen 50-sentence benchmark. The join metric detects acoustic resets relative to the teacher and has no listener calibration for this comparison.

The new resonance renderer estimates a harmonic component and a residual from each training segment using a windowed, regularized sinusoidal fit. In synthesis, both sources use generated phase and the existing learned oscillator and resonance kernel. An oracle supplies measured controls. In the matched ablation, only the lane spectral envelopes are tied together. Each lane keeps its own measured gain. Frame density, pitch, phase seeds, timelines and the renderer are identical. The two recognizers disagree on the small separate-envelope effect. Several differences from the original renderer contribute to the larger oracle gain. The rank-96 fit retained 85.7% of control variance on the new targets, down from 96.2% for the original targets. The additional controls increased synthesis error when driven by the learned fit. This is a matched-rank comparison, and the new two-envelope representation has more parameters at the same rank.

Recorded audio remains the practical reference for preserving articulation. Whole-word lookup, known speakers and supplied timings limit all of these arms. The earlier separate held-out-word benchmark remains the test of phonetic composition. The measured controls do not establish text-only synthesis. The neural arms use the recordings to extract training targets or, for the oracle, acoustic descriptors. They replay no recorded waveform during synthesis.

The rendering entry points are `python -m resonance_lab.split_excitation OUT` and `python -m resonance_lab.recording_comparison OUT`. Run `python3.11 -m resonance_lab.word_scores OUT` on both output directories. The five-part listening reel uses the same timing for each clip of “Put the green cup with the blue coat.” The example is for listening and is excluded from claims of human preference.

[Recorded comparison scores](recording-comparison-1/scores.json) · [Resonance comparison scores](split-excitation-1/scores.json)

## What gets lost when compressing the acoustic controls

All branches use the same 456 voice-word training cells, 65 acoustic frames per word, split-excitation renderer, phase seeds, and 24 held-out sentences with fixed timings. The structured model fits the harmonic and noise spectra separately with 73 components each. It allocates part of the parameter budget to storing the two measured gain contours and pitch exactly. The exact-contour intervention instead keeps the original joint rank-96 spectral predictions and replaces only the gain and pitch. No branch gets the evaluation utterance waveform.

| Split-excitation controls | Stored floats | Normalized fit MSE | Whisper edits / 216 | Wav2vec2 edits / 216 | Passes / 24 |
|---|---:|---:|---:|---:|---:|
| Original joint rank 96 | 466,278 | 0.129 | 56 | 134 | 0 |
| Rank 96 with exact contours | 555,198 | 0.124 | 53 | 121 | 1 |
| Source-specific fit with exact contours | 463,400 | 0.120 | 51 | 120 | 1 |
| Joint rank 192 | 928,134 | 0.061 | 52 | 114 | 0 |
| Measured controls | — | — | 32 | 94 | 1 |

Restoring the contours alone recovered 13 wav2vec2 edits and three held-back Whisper edits. The source-specific fit improved both recognizers on the original parameter budget. Doubling the joint rank cut training reconstruction error roughly in half but left 20 extra word edits in each recognizer relative to measured controls. Even the structured fit trails the older single-envelope model on Whisper (51 versus 41 errors), and all fits still depend on whole-word keys. These interventions improve known-word acoustic storage. They leave open which contours and excitation details matter for human perception and for novel word production. [Capacity results](control-capacity-1/scores.json) · [Fit protocol and reconstruction errors](control-capacity-1/protocol.json)

## Can individual recordings teach new words?

The independent-alignment experiment was repeated with the 392 isolated recordings in place of the same 392 voice-word cells cut from carrier sentences. The eSpeak donor set, eight withheld word types, MLP, seed, training update count, original renderer and 20 evaluation sentences were the same. DTW estimates the training phone boundaries separately in each source bank. The phone prior follows those boundaries, so the comparison measures changing the bank through the complete training pipeline. No recordings for the withheld words enter either fit.

| Training word source | Whisper edits / 230 | Wav2vec2 edits / 230 | Whisper substitutions or deletions on withheld occurrences / 35 |
|---|---:|---:|---:|
| Carrier recordings | 101 | 172 | 28 |
| Individual recordings | 118 | 204 | 32 |

The original clips work well when replaying familiar words. In this controlled test, carrier recordings gave the better phoneme teacher for generating new words. Both phoneme planners still fail too often on the withheld vocabulary. [Isolated training protocol](teacher-isolated-1/protocol.json) · [Isolated training scores](teacher-isolated-1/scores.json) · [Carrier training scores](teacher-boundaries-1/scores.json)

Rebuild the capacity models with `python -m resonance_lab.control_capacity OUT` after producing the frozen split-excitation baseline. Rebuild the isolated phoneme run with `python -m resonance_lab.teacher_boundaries OUT --library /path/to/libespeak-ng.dylib --recording-bank isolated`. Use `python3.11 -m resonance_lab.word_scores OUT` for both result directories.

## A repeating envelope in the noise source

The split-excitation renderer originally used 166 evenly spaced sinusoids for unvoiced sound. A spacing of 23.73 Hz creates an amplitude-envelope recurrence every 42.1 ms even with random initial phase. In 12 stationary noise-only trials, the median envelope correlation at that lag was 0.929. Jittering the frequency grid brought it to 0.006, and windowed FFT shaping of seeded Gaussian noise brought it to −0.003. Median source RMS stayed within 0.00013 of the 0.1 target for all three methods. A separate oscillator-only control fixed the initial phases across conditions and reproduced the recurrence reduction, from 0.935 to −0.003. This confirms a periodic artifact in the original noise generator under stationary controls. Its audibility in speech needs separate testing.

The speech comparison freezes control trajectories, voiced synthesis, the learned resonance kernel, word boundaries and sample rates. The primary jitter implementation uses a different realization of the initial phases because offsets are drawn from the same random stream. The broadband implementation uses conventional FFT block processing, seeded noise and the shared learned resonance envelope. The grid and jitter branches both synthesize the noise from the learned sine primitive. The loop also checks that the baseline still reproduces the archived PCM exactly.

| Control input | Unvoiced source | Whisper edits / 216 | Wav2vec2 edits / 216 | Join passes / 24 |
|---|---|---:|---:|---:|
| Measured | Even grid | 32 | 94 | 1 |
| Measured | Jittered grid | 30 | 101 | 2 |
| Measured | Broadband | 36 | 100 | 1 |
| Source-specific learned fit | Even grid | 51 | 120 | 1 |
| Source-specific learned fit | Jittered grid | 46 | 118 | 2 |
| Source-specific learned fit | Broadband | 54 | 119 | 1 |

The jittered learned fit cut five Whisper edits and two wav2vec2 edits. Whisper favored it on eight sentences and favored the original on six, with ten ties. Wav2vec2 scored the jittered measured-control version worse. Removal of the stationary recurrence produced a small and inconsistent change in recognition. This leaves the cause of the perceived sentence-level rasp unresolved.

From the study root, run `python -m resonance_lab.noise_recurrence OUT` and `python3.11 -m resonance_lab.word_scores OUT`. The run consumes frozen `split-excitation-1` and `control-capacity-1` alongside the already collected recordings. The synthesis changes only the unvoiced branch.

[Stationary noise probe](noise-recurrence-2/stationary-probe.json) · [Matched-phase probe](noise-recurrence-2/identical-phase-probe.json) · [Scores](noise-recurrence-2/scores.json)

## Human speech spectral feedback

The observer trained on 24 human recordings from LJ Speech with randomized stationary gain, tilt and two broad resonance-like shifts. The feedback test used six other utterances by Linda Johnson, three from LJ Speech and three from a reserved chapter of *Lodore*. The experimental channel applies hidden shifts. Both methods inspect the waveform after each attempt and take the same bounded proportional action. A small neural observer learns to estimate the shifts from spectral differences. The DSP baseline fits the same known spectral modes by least squares. A different band grid measures error. Three seeds vary the observer fit and perturbations. Each reported mean covers six clips per seed.

| Target on the large-distortion condition | Initial error | After learned feedback | After DSP feedback |
|---|---:|---:|---:|
| Clean human recording | 7.44 dB | 0.05 dB | 0.05 dB |
| Clean frozen neural resynthesis | 7.44 dB | 0.05 dB | 0.05 dB |
| Human reference from frozen neural resynthesis | 7.40 dB | 1.51 dB | 1.47 dB |

In the first seed, distortion raised wav2vec2 edits from five to seven on 66 words. Both correction methods brought that count back to five. Whisper counted three errors before and after repair. Matching the human spectral profile also left the transcript counts unchanged. This experiment measures equalization of a stationary channel on speech. The target is a stored acoustic reference profile. Phoneme timing, excitation and pitch remain fixed. The learned observer matched the DSP baseline on channel recovery and did not improve on its human-target result.

Run `python -m resonance_lab.speech_feedback OUT --seed SEED` with seeds 21049, 21067 and 21081 and the existing human resynthesis archive. Score a result directory using `python3.11 -m resonance_lab.speech_feedback_scores OUT`. The first render attempt showed clipping on two exported distortions. The scored run uses one shared gain adjustment within each utterance to keep every waveform below clipping without altering the feedback measurements.

[Seed 21049](speech-feedback-2/results.json) · [Seed 21067](speech-feedback-seed-21067/results.json) · [Seed 21081](speech-feedback-seed-21081/results.json) · [Transcription scores](speech-feedback-2/scores.json)

## Listener report on the map and gate example

The listener heard “bath” and “cave” in the learned recordings of “We will stop near the map near the gate,” and described the sound as resembling a low-bitrate call. Whisper also transcribed *bath* in all three learned noise conditions. Wav2vec2 returned variants such as *math*, *nat*, *gay* and *gat*. In the last 48 ms of *gate*, the jittered render had about 33 dB less energy at 4–5.3 kHz than the native reference. The renderer itself operates at 8,192 samples per second, so its useful band ends near 4 kHz. The equivalent missing-energy finding does not hold for *map*. The comparison is one utterance and does not establish a common cause for both substitutions.

I replaced only the final 32 ms of *map* or 48 ms of *gate* with independently recorded same-voice carrier segments. All other PCM samples were verified identical. The map patch restored the correct Whisper transcript. Wav2vec2 still made two errors. Replacing both endings produced three wav2vec2 errors. The donor replacements are diagnostics and do not belong to learned inference. A wider-band renderer with explicit short consonant releases remains a testable hypothesis.

[Carrier patch protocol and energy readings](release-probe-1/protocol.json) · [Recognizer grades](release-probe-1/scores.json)

## Generated high-frequency consonant energy

This comparison adds independently generated noise from 4.0 to 5.23 kHz to the same jittered renderer on all 24 sentences. Three bands have time-varying gain contours extracted from independent carrier words. The measured arm uses these contours directly. The learned arm compresses the contours for 456 known word and voice pairs into a rank-16 basis. Both use the same seeded noise, utterance schedule and lower-band waveform. No donor waveform is added. The native reference filtered near 4 kHz is a bandwidth control. Across both wideband arms and all sentences, the median share of the added signal's energy above 3.9 kHz was 99.98%.

| Method | Whisper edits / 216 | Wav2vec2 edits / 216 | Join passes / 24 |
|---|---:|---:|---:|
| Jittered narrowband generator | 46 | 118 | 2 |
| Added band with measured controls | 37 | 110 | 1 |
| Added band with rank-16 controls | 40 | 109 | 1 |
| Native reference filtered near 4 kHz | 4 | 18 | 21 |
| Native reference | 3 | 12 | 24 |

Both generated high-band variants restored about 14 dB of 4–5.3 kHz energy in the last 48 ms of *gate*. For the listener's example, Whisper recovered the complete sentence in both variants. Wav2vec2 recovered *gate* but still heard *math* in place of *map*. The low-pass native reference remains substantially clearer across the set. The added band helps retain some cues at fixed timing and with familiar vocabulary. The remaining word errors and join scores motivate a test of transient shape and phonetic sequencing beyond bandwidth alone.

Run `python -m resonance_lab.highband_release OUT` from the study root with the prior jittered-renderer outputs and carrier bank available. Run `python3.11 -m resonance_lab.word_scores OUT` to grade it. The optional playback example orders the original narrowband render, the learned high-band render, the measured high-band render and the native reference.

[Full scores](highband-release-1/scores.json) · [Protocol](highband-release-1/protocol.json)
