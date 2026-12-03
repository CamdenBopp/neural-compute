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

[Recorded comparison scores](recording-comparison-1/scores.json) · [Resonance comparison scores](split-excitation-1/scores.json) · [Five-part listening reel](recording-comparison-1/listen-new-23.wav) · [Listening order](recording-comparison-1/listen-new-23.json)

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

[Stationary noise probe](noise-recurrence-2/stationary-probe.json) · [Matched-phase probe](noise-recurrence-2/identical-phase-probe.json) · [Scores](noise-recurrence-2/scores.json) · [Listen to grid, jitter and broadband in order](noise-recurrence-2/listen-new-17.wav)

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

[Full scores](highband-release-1/scores.json) · [Protocol](highband-release-1/protocol.json) · [Four-way local listening comparison](highband-release-1/listen-map-gate.wav)

## Predicting high-band energy for withheld words

Two phone-conditioned models learned the three upper-band envelopes from 392 carrier recordings. They use the original eSpeak-transfer alignments, neighboring phones within each word, voice, and relative time. Both use the same training budget. The release-emphasis arm samples the upper third of high-band-energy training frames twice as often as other frames. The experiment freezes the previous whole-sentence word schedule and the previous phone-conditioned low-band WAV. No recorded support for the eight withheld word types enters the learned fits. A separate diagnostic supplies measured upper-band envelopes from carrier recordings that include those word types.

| Method | Whisper edits / 230 | Wav2vec2 edits / 230 | Whisper substitutions/deletions on withheld words / 35 | Wav2vec2 substitutions/deletions on withheld words / 35 |
|---|---:|---:|---:|---:|
| Frozen low-band generator | 101 | 172 | 28 | 35 |
| Added band predicted from phones | 82 | 154 | 30 | 35 |
| Added band with extra emphasis on energetic frames | 97 | 158 | 30 | 35 |
| Measured upper-band envelopes with access to withheld types | 190 | 153 | 30 | 33 |
| Recorded words with access to withheld types | 33 | 91 | 6 | 15 |

The basic upper-band predictor lowered whole-sentence edits for both recognizers. The reduction came from other words and fewer insertions. Pronunciation of withheld words stayed weak. On the separate measured-envelope diagnostic, Whisper inserted 101 tokens in one sentence after repeating a letter. That sentence accounts for most of the measured arm's increase. The full result retains the failure. The largest improvement in its aggregate wav2vec2 result likewise came from other words. No exact within-word phone triple in the eight held-out word types appears in the training bank, though all their individual phones are present. The context audit describes the difficulty of the split. It does not establish that the missing contexts caused all the errors.

Run `python -m resonance_lab.phoneme_highband OUT --library /path/to/libespeak-ng.dylib` with the frozen independent-alignment results and then `python3.11 -m resonance_lab.word_scores OUT`. The scorer outputs separate substitution, deletion and unassigned insertion counts for the withheld-word comparison.

[Word scores](phoneme-highband-1/scores.json) · [Withheld-word audit](phoneme-highband-1/held-word-audit.json) · [Phone context coverage](phoneme-highband-1/phone-context-audit.json) · [Five local versions of the map and gate sentence](phoneme-highband-1/listen-new-17.wav)

## Does one neighboring sound transfer to unseen words?

The low-band planner was retrained on the same 392 independently aligned clips. One arm masks both neighboring phones. The other sees the left or right neighbor separately, and averages those two predictions at synthesis. The architecture, training updates, acoustic target, seed and fixed word and phone durations match the full-context baseline. Each new arm was also scored with the same frozen generated upper-band contribution. That lets the context comparison be measured with and without the preceding bandwidth intervention.

| Controller | Whisper edits / 230 | Wav2vec2 edits / 230 | Whisper substitutions/deletions on withheld words / 35 | Wav2vec2 substitutions/deletions on withheld words / 35 |
|---|---:|---:|---:|---:|
| Full phone context | 101 | 172 | 28 | 35 |
| Center phone only | 126 | 194 | 30 | 35 |
| One neighbor at a time | 89 | 164 | 28 | 34 |
| Full context with the fixed upper band | 82 | 154 | 30 | 35 |
| Center only with the fixed upper band | 111 | 169 | 30 | 35 |
| One neighbor at a time with the fixed upper band | 100 | 162 | 32 | 31 |

The one-neighbor planner improved whole-sentence scores without the upper band. Its withheld-word improvement was one wav2vec2 error, with the Whisper count unchanged. The fixed upper band changed the two recognizers' withheld-word results in opposite directions and yielded weaker aggregate results than the full-context wideband baseline. This implies that the mean performance gains so far do not translate into robust held-out pronunciation. The existing full-context wideband output remains the better aggregate reference.

The next data comparison now has an explicit donor plan. A local pronunciation scan identified 13 donor/control pairs covering 23 of 25 missing phone contexts. It excludes the original vocabulary, held spellings and substrings, full withheld pronunciations, and new individual phones. Controls match donor phone count and contain none of the target triples. All 26 candidates matched the expected phones in a separate pass using timed eSpeak events. Native recordings still need validation to establish realized coverage, particularly on rare spellings. The missing internal contexts are the full sound sequences for *map* and *name*.

Run `python -m resonance_lab.phone_context OUT --library /path/to/libespeak-ng.dylib` and `python3.11 -m resonance_lab.word_scores OUT`. To reproduce the donor selection on macOS, run `python -m resonance_lab.context_donors /usr/share/dict/words OUT/protocol.json OUT/context-donor-plan.json --timed-library /path/to/libespeak-ng.dylib`.

[Word scores](phone-context-1/scores.json) · [Withheld-word counts](phone-context-1/held-word-audit.json) · [Donor plan](phone-context-1/context-donor-plan.json) · [Timed phone verification](phone-context-1/context-donor-events.json)

## Matched recordings of the missing phone contexts

The 13 targeted donors and 13 controls were recorded in the same carrier scaffold in eight stock voices. The carrier text contains none of the withheld words. Each arm added 104 extracted word segments to the same 392 training cells, fit the same controller for 1,600 updates, and used the frozen phone-duration prior. The new words match in phone count by pair. The targeted word list is designed to cover 23 of the 25 missing phone triples. On an acoustic check, 84/104 targeted clips and 79/104 control clips were closer to their intended eSpeak pronunciation than to their respective paired alternative. That relative spectral comparison does not verify exact phones in the stock voice recordings. Both arms retain all recordings.

| Training data and band | Whisper edits / 230 | Wav2vec2 edits / 230 | Whisper substitutions/deletions on withheld words / 35 | Wav2vec2 substitutions/deletions on withheld words / 35 |
|---|---:|---:|---:|---:|
| Original data, narrowband | 101 | 172 | 28 | 35 |
| Matched-control recordings, narrowband | 107 | 170 | 29 | 34 |
| Targeted-context recordings, narrowband | 95 | 161 | 26 | 32 |
| Original data, with generated upper band | 82 | 154 | 30 | 35 |
| Matched-control recordings, with same upper band | 96 | 156 | 27 | 35 |
| Targeted-context recordings, with same upper band | 83 | 159 | 26 | 33 |

The targeted narrowband arm did better than the matched data control on both measures. Most of the withheld-word gain came from *green*. Whisper recognized all four occurrences with targeted training and two with matched-control training. Wav2vec2 recognized three and one, respectively. With the fixed upper band, the targeted arm improved the withheld-word count over the full-context wideband baseline in both recognizers, while the baseline retained lower total edits. The targeted narrowband arm still missed all eight occurrences of *coat* in both judges despite nominal coverage of its three phone contexts. One seed, two frozen recognizers, and this small withheld set support a limited effect of context coverage.

From the study root, use `python3.11 -m resonance_lab.context_recordings PLAN RECORDINGS`, `python -m resonance_lab.context_recording_audit PLAN RECORDINGS --library /path/to/libespeak-ng.dylib`, `python -m resonance_lab.context_training OUT --plan PLAN --recordings RECORDINGS --library /path/to/libespeak-ng.dylib` and `python3.11 -m resonance_lab.word_scores OUT`. The existing independent-alignment and generated high-band archives supply the frozen baselines.

[Capture audit](context-recordings-1/capture-summary.json) · [Relative pronunciation evidence](context-recordings-1/relative-pronunciation-audit.json) · [Scores](context-training-1/scores.json) · [Per-word counts](context-training-1/held-word-audit.json) · [Four local versions of the map and gate sentence](context-training-1/listen-new-17.wav)

## Can a separate listener repair generated words?

Whisper base.en listened to four frozen generated versions of each of the 20 sentences. Whole-sentence routing picked its lowest-error candidate. The local loop starts from the fixed phone-conditioned wideband model. It selects a word the router missed and at least one candidate got right, swaps a generated span into the same time slot with 6 ms internal fades, and listens again. It accepts a patch only when the router hears the intended word, has fewer total edits and flags no newly wrong reference position. It tries at most two positions per sentence. Target text and previously frozen timing are available. Recordings and the held-back recognizers are not used for decisions. Whisper small shares a model family with the router, while wav2vec2 provides a separate recognizer family.

| Method | Router edits / 230 | Held-back Whisper edits / 230 | Wav2vec2 edits / 230 | Held word substitutions/deletions out of 35, Whisper / wav2vec2 |
|---|---:|---:|---:|---:|
| Fixed phone-conditioned wideband | 106 | 82 | 154 | 30 / 35 |
| Route whole sentences | 71 | 84 | 160 | 26 / 33 |
| Repair individual words | 72 | 77 | 153 | 27 / 34 |

The router accepted 17 of 28 attempted splices. A PCM audit confirmed that no accepted splice changed samples outside its chosen word interval. Local repair still passed the join check on only three of 20 clips, equal to the fixed baseline. On aggregate, routing whole sentences selected outputs that the held-back recognizers scored worse even though its own score improved. Local repair yielded a modest improvement with the same baseline. The large router gain did not transfer. Across the four full-sentence candidates, the best per-case choice in hindsight would have made 63 Whisper small edits or 131 wav2vec2 edits. Each hindsight figure uses its own recognizer's labels and is a diagnostic of the candidate set. It does not represent operational accuracy.

Whole-sentence routing used 80 candidate judgments. Local repair reused those judgments and added 112 patch judgments. This comparison does not match the two inference budgets. It tests a fixed feedback rule on the current frozen renderers. It does not train a correction policy. The “map near the gate” example remained unchanged by local repair.

Run `python3.11 -m resonance_lab.phonetic_repair OUT`, followed by `python3.11 -m resonance_lab.word_scores OUT` and `python3.11 -m resonance_lab.repair_audit OUT`.

[Held-back results](phonetic-repair-1/scores.json) · [Patch choices](phonetic-repair-1/decisions.json) · [Independent repair audit](phonetic-repair-1/repair-audit.json)

## Prospective sentences from text and a learned clock

Sixteen new sentence texts were fixed before rendering and checked for exact overlap with the preceding 50-sentence evaluation. The set has 139 reference words, including 16 occurrences of the original withheld types and 16 occurrences from nine newly registered spellings excluded from both acoustic fits. The supplied pronunciations of the new spellings use the existing phone inventory. Native stock speech was generated in a separate reference stage. In the full-context speaker-conditioned renderer, the timed comparison receives only the reference word intervals and total length. The two text-driven arms instead learn those lengths from phone counts and speaker weights, with the duration model trained on the original 392 aligned clips and excluding the original withheld words. The phone-duration prior inside each predicted word span and the learned upper band are held fixed.

| Method | Whisper edits / 139 | Wav2vec2 edits / 139 | Original withheld errors / 16, Whisper / wav2vec2 | Newly registered errors / 16, Whisper / wav2vec2 |
|---|---:|---:|---:|---:|
| Reference-timed original phone model | 67 | 109 | 13 / 14 | 13 / 16 |
| Text-driven original phone model | 79 | 111 | 15 / 16 | 13 / 15 |
| Text-driven model trained on targeted contexts | 70 | 107 | 7 / 14 | 13 / 16 |
| Native reference | 2 | 10 | 1 / 0 | 0 / 2 |

Substitutions and deletions determine the two word-group columns. Median text-driven duration was 86.7% of the native reference. Supplying reference timing improves the original phone model modestly. The large errors even with those timings point to a broader production problem. The targeted training arm still helps with the original withheld words when the system supplies its own timings. There is no corresponding gain on the newly registered spellings. One text-driven WAV was replayed byte for byte from a directory containing only code inputs and numerical checkpoints. Reading reference audio and starting subprocesses were explicitly disabled during the replay.

To reproduce, freeze prompts with `python3.11 -m resonance_lab.prospective_plan PLAN freeze`, capture separate references with `python3.11 -m resonance_lab.prospective_plan PLAN references`, and fit the duration checkpoint with `python -m resonance_lab.phone_text CLOCK`. Render with `python -m resonance_lab.phone_text OUT --plan PLAN --clock CLOCK`; add `--timed` and a different output directory for the timed control. Run `python3.11 -m resonance_lab.prospective_scores SCORES --plan PLAN --clock CLOCK --free FREE --timed TIMED` for grading. Direct local synthesis accepts `--text`, a registered `--voice-id`, and `--clock`; use `--pronunciations` to supply new spellings in JSON.

[Prospective word scores](prospective-scores-1/scores.json) · [Word groups and timing](prospective-scores-1/word-groups.json) · [Four local versions of a fresh sentence](prospective-scores-1/listen-prospective-03.wav)

## Scaling connected-word examples without changing the renderer

The existing 6,000-sentence speech archive provided two nested additions to the original 392 clips. The small arm adds 439 segments from 45 sentences. The large arm adds 1,684 segments from 180 sentences. Both sample the same three stock voices. The larger arm contains the exact smaller sample. Source texts were restricted to the original accepted training vocabulary, and all exact evaluation prompts were excluded. No extra recording contains either an original withheld word or a newly registered spelling. The comparison uses the same training update budget, phone-duration prior, text clock, upper-band generator, initial seed and frozen normalization. The only retrained component is the low-band phone controller.

| Extra connected clips | Whisper edits / 139 | Wav2vec2 edits / 139 | Original withheld errors / 16, Whisper / wav2vec2 | Newly registered errors / 16, Whisper / wav2vec2 |
|---|---:|---:|---:|---:|
| None | 79 | 111 | 15 / 16 | 13 / 15 |
| 439 | 177 | 110 | 11 / 14 | 14 / 14 |
| 1,684 | 71 | 109 | 13 / 14 | 13 / 16 |

In the small arm Whisper inserted 102 words on a single sentence, which remains in the reported total. The larger arm reduced total edits in both recognizers compared with the original training set. In Whisper it improved from 28 to 19 edits on 52 words spoken by the three archive voices and moved from 51 to 52 on the other voices. Wav2vec2 also improved on the three archive voices while slightly regressing on the others. The effect on newly registered words was mixed. These results track more observations of already supported voices and words. The larger pool did not establish more portable phonetic composition. Training is single-seed and the two sample sizes share one nested draw.

Extract the nested corpus with `python3.11 -m resonance_lab.archive_word_segments ARCHIVE`. Run `python -m resonance_lab.archive_scale OUT --archive ARCHIVE --library /path/to/libespeak-ng.dylib`, `python3.11 -m resonance_lab.speech_feedback_scores OUT`, then `python3.11 -m resonance_lab.archive_scale_audit OUT --archive ARCHIVE`. The archived 6,000 teacher recordings remain local. The extraction uses the saved manifest and matches the eight-voice inventory's Ava, Nathan and Daniel IDs to their archive voice IDs.

[Scores](archive-scale-1/scores.json) · [Per-voice and vocabulary breakdown](archive-scale-1/scale-audit.json) · [Selection protocol](archive-word-segments-1/protocol.json) · [Four local versions of the pack and map sentence](archive-scale-1/listen-prospective-03.wav)

## First phoneme-specific auditory error map and correction trial

The compact auditory observer learned eight consonant labels from 254 isolated native word clips. Its features summarize relative spectral bands, their movement through time, gain, pitch and voicing in 12 frames. A separate correction model trained on 588 artificially corrupted gestures from aligned carrier recordings. It consumes an intended phoneme, the existing control state, and features obtained from the synthesized waveform. It proposes updates to the control trajectory and keeps them only when the observer raises its score for the intended phone. The acoustic map compares synthesized features with the central 80% range measured on training pronunciations. Spectral change offers a transient cue. This implementation has no explicit vocal-tract formant tracker, calibrated nasality estimate, or across-phone transition objective.

The pilot withheld eight word types and two voices from both model fits. Fifteen suitable test slices cover five of the eight consonants. Each starts from the synthesized trajectory of a different consonant. The intended phoneme ID is the only target instruction in the repair loop. Test recordings are used in offline preparation of the diagnostic and as separate native calibration. The target waveform and its controls never enter the repair algorithm. This design tests planted substitutions in isolated 180 ms slices. It does not test spontaneous pronunciation errors or complete words.

The compact observer got 6 of 20 independently held native slices correct. A frozen phonetic CTC model from Meta then graded the waveform outputs independently. Its eight-way score ranks acoustic posterior mass among the predefined consonants; the unrestricted score ranks the full inventory other than the CTC blank. Native calibration checks the same target classes on separately recorded slices. [Frozen CTC model and license](https://huggingface.co/facebook/wav2vec2-lv-60-espeak-cv-ft)

| Condition in the matched second run | Correct out of 15, eight-way | Correct out of 15, unrestricted |
|---|---:|---:|
| Planted wrong consonant | 2 | 1 |
| Fixed learned mean gesture for the target | 1 | 0 |
| Learned controller with waveform observations masked | 4 | 1 |
| Learned controller with waveform feedback and acceptance gate | 3 | 2 |
| Native calibration | 7 | 5 |

The first feedback run scored 4/15 on the restricted recognizer. In the matched second run it recovered two initial misses and lost one initial hit. The masked controller recovered three misses and lost one hit. Closing the loop reduced median deviation in the broad spectral groups from 0.150 to 0.092 training-range units while yielding no reliable phonetic advantage over the same controller with waveform features masked. The low native calibration also limits what the external judge can establish in this isolated format. The experiment records the missing capabilities directly and makes no claim of connected-speech pronunciation repair.

Use `python -m resonance_lab.phone_feedback OUT --library /path/to/libespeak-ng.dylib` and repeat with `--calibration-only` to export native evaluation clips. Use `python -m resonance_lab.phone_error_map OUT --library /path/to/libespeak-ng.dylib` to reproduce the maps. The independent scorer runs as `python -m resonance_lab.phone_feedback_score OUT` in an isolated Python 3.11 environment with PyTorch 2.6, Transformers 4.56.2, SciPy, and the pinned Meta checkpoint cached locally.

[First independent grades](phone-feedback-1/independent-phoneme-scores.json) · [Matched controller grades](phone-feedback-2/independent-phoneme-scores.json) · [Acoustic error map](phone-feedback-2/acoustic-error-map.json)

## Whole-word phoneme contrasts and embedded repairs

Seven minimal pairs were recorded in the same short carrier phrase across eight stock voices, yielding 112 native recordings. The frozen independent phonetic CTC model compares the total acoustic likelihood for both complete phrase transcriptions. Both alternatives allow the same two pronunciations of the unstressed prefix. It favored 109 of the 112 correct native phrases, and got both sides right in 53 of 56 pair-and-voice cells. This is a forced-choice acoustic test, not open transcription or a naturalness judgment.

The synthesis run generates each intended phrase and a deliberately substituted version at the same text-predicted timings. The controller can modify the changed phone in 48 cases, which are the cases whose intended replacement already belongs to its training phone inventory. It edits only the low-band controls in that estimated phone interval, leaving the existing upper-band controller and other control trajectories fixed. The feedback branch listens to a re-render of the local gesture, while the independent judge scores the resulting full phrase. Neither repair method receives the native waveform. Some alternative spellings have appeared in earlier donor training, so this contrast bank is not a new-vocabulary benchmark.

| Output on the same 48 repair cases | Intended alternative chosen | Median log-likelihood margin |
|---|---:|---:|
| Native phrase | 46/48 | 6.10 |
| Directly generated intended phrase | 43/48 | 4.29 |
| Generated with the alternate phone specified | 35/48 | 1.93 |
| State-only controller repair | 33/48 | 2.41 |
| Closed-loop repair | 31/48 | 1.94 |

Many planned substitutions failed to produce a recognizable alternate sound. The independent judge favored the alternate in 13 of 48 repair cases before correction. Closed-loop feedback recovered none of those 13 and made four of the previously correct cases newly wrong. The state-only controller recovered four and made six newly wrong. Restricting the comparison to pair-and-voice cells where both native pronunciations were identified preserves those findings. The controller trained on isolated sounds did not transfer to whole-word local repair. The native calibration shows the measurement can distinguish this set of contrasts when the cues are present.

Run `python3.11 -m resonance_lab.phone_contrast_plan PLAN freeze` and `python3.11 -m resonance_lab.phone_contrast_plan PLAN references` for calibration recordings. Run `python -m resonance_lab.phone_contrast PLAN OUT` with the previous text production and consonant feedback checkpoints available. Score with `python -m resonance_lab.phone_contrast_score PLAN OUT SCORES` and `python -m resonance_lab.phone_contrast_audit SCORES` in the pinned CTC environment described above.

[Contrast scores](phone-contrast-scores-1/scores.json) · [Paired repair audit](phone-contrast-scores-1/audit.json) · [Local map and mat example](phone-contrast-1/listen-map-mat.wav)

## Training the controller with neighboring sounds present

This trial trained a fresh observer and two controllers on synthesized word contexts derived from 240 aligned native donor phoneme segments. The corpus excludes all 14 contrast spellings, the original held-out words, and the two reserved controller voices. Each training perturbation changes one local gesture while leaving its neighbors intact. The observer sees the generated word acoustics around the phone interval. Both controllers share 480 correction examples, the same architecture and update budget, and the same three-step inference budget. The listening controller observes each waveform and gates proposed changes using its own expected-phone score. The state-only arm masks waveform features and takes each proposed step. The text, upper-band waveform controls, time slots and external grader match the preceding complete-phrase experiment.

| Method | Correct out of 48 | Recovered from 13 initially wrong | Newly wrong out of 35 initially correct |
|---|---:|---:|---:|
| Planted baseline | 35 | 0 | 0 |
| Previous isolated-gesture listening controller | 31 | 0 | 4 |
| Context-trained state-only controller | 30 | 2 | 7 |
| Context-trained listening controller | 33 | 1 | 3 |

Context-trained listening improved over the previous isolated feedback arm and preserved more correct cases than its matched state-only control. It failed to improve the planted baseline. Its own target score rose in 29 of 48 cases, while the held-back CTC margin rose in 16. The initial local score had Spearman correlation 0.56 with the independent whole-phrase margin. This confirms some diagnostic signal and exposes a gap between an observer's confidence and whether its chosen action helps the utterance. The same overall pattern holds when only native-calibrated pairs are counted. On the 12 cases in reserved controller voices, the planted output scored 9/12, while both repaired arms scored 8/12.

Run `python -m resonance_lab.contextual_phone_repair PLAN OUT --library /path/to/libespeak-ng.dylib`. Use `python -m resonance_lab.phone_contrast_score PLAN OUT SCORES --reuse PREVIOUS_SCORES --old-renders PREVIOUS_RENDERS` to reuse only path-matched immutable calibration and planted grades. Then run `python -m resonance_lab.phone_contrast_audit SCORES` and `python -m resonance_lab.contextual_phone_audit OUT SCORES` in the same independent verifier environment.

[Independent contrast scores](contextual-phone-scores-1/scores.json) · [Paired repairs](contextual-phone-scores-1/audit.json) · [Observer audit](contextual-phone-scores-1/observer-audit.json) · [Single recovered example in four local versions](contextual-phone-repair-1/listen-recovered-example.wav)

## Learning when to abstain from a proposed pronunciation repair

A disjoint set of 11 development word pairs across four voices yielded 76 repair proposals. The gate learned the expected signed change in correctness from generated audio before and after editing and the local observer trace. Positive labels are recoveries, negative labels are newly wrong words, and all other cases are neutral. The operating threshold was set from predictions made while withholding each development word pair. A simpler gate used only the increase in the local observer score. Neither gate used held-out labels, a recorded target or an external recognition call to choose edits. A separate grapheme CTC checkpoint, trained to recognize spelling, supplies an additional held-out acoustic forced-choice score.

| Policy | Changed proposals accepted on held set | Phonetic CTC correct / 48 | Grapheme CTC correct / 48 | Both correct / 48 |
|---|---:|---:|---:|---:|
| Keep planted output | 0 | 35 | 23 | 22 |
| Context listening, no extra gate | 29 | 33 | 26 | 23 |
| Learned abstention gate | 29 | 33 | 26 | 23 |
| Confidence-only gate | 24 | 35 | 25 | 24 |
| Native calibration | — | 46 | 43 | 43 |

The learned gate had five net recoveries on cross-fit development predictions but accepted every waveform-changing proposal on the held set. It reproduced the original contextual controller's decisions there. The confidence-only gate skipped five changes. It maintained phonetic correctness and increased grapheme correctness by two cases. Both judges agreed on one recovery from the planted output and disagreed on some other edits. The two judges were each substantially more successful on native audio than on the generated phrases. The current results do not establish robust pronunciation repair or a reliable learned abstention mechanism.

Run `python3.11 -m resonance_lab.repair_gate_plan DEV_PLAN --held HELD_PLAN`. Render it with `python -m resonance_lab.phone_contrast DEV_PLAN DEV_BASE --no-repair` and `python -m resonance_lab.contextual_phone_repair DEV_PLAN DEV_RENDER --render-from CONTEXT_CHECKPOINT --baseline DEV_BASE`. Grade these with the pinned phonetic CTC evaluator using `--synthetic-only`. Run `python -m resonance_lab.repair_gate DEV_RENDER DEV_SCORES HELD_RENDER GATE_OUT` and `python3.11 -m resonance_lab.repair_gate_audit GATE_OUT --frozen HELD_SCORES --native HELD_PLAN`.

[Gate protocol and development threshold](repair-gate-evaluation-1/protocol.json) · [Held-out verifier results](repair-gate-evaluation-1/held-scores.json) · [Verifier agreement](repair-gate-evaluation-1/judge-agreement.json)

## Stop closure and release versus energy-matched spread

A ridge fit estimated release position and four band amplitudes from 181 aligned stop segments in the carrier bank. None of the 14 contrast words or the original held-out words entered the fit. At synthesis, the model adds fresh band-filtered noise to the last word's selected phone interval. The timed arm concentrates energy near the learned release instant. The spread arm distributes the same energy across the interval, with the same seed and energy matched separately in each source band. The follow-up learns the pre-release amplitude from the native segments and attenuates the generated waveform over a short local closure, either alone or with the same timed release. It preserves the fixed synthesis timeline and does not replay any native waveform at inference.

| Intervention on 80 complete-phrase contrasts | Phonetic CTC, direct intended render | Grapheme CTC, direct intended render | Phonetic CTC, planted alternate | Grapheme CTC, planted alternate |
|---|---:|---:|---:|---:|
| Frozen waveform | 39 | 48 | 28 | 27 |
| Timed release | 39 | 49 | 28 | 30 |
| Energy-matched spread | 40 | 49 | 33 | 34 |
| Learned closure only | 40 | 52 | 27 | 31 |
| Learned closure with timed release | 37 | 52 | 28 | 31 |
| Native reference | 77 | 75 | 77 | 75 |

The energy-spread arm recovered two planted cases under both recognizers and lost none of the cases they both originally judged correct. The timed release recovered one such case and lost one. The closure-plus-release arm recovered two and lost one. Closure alone helped grapheme scoring on directly generated words while leaving phonetic scoring nearly unchanged. These are tests of an additive release and local attenuation on a frozen renderer, with approximate phone boundaries and fixed burst width. They do not establish that native stop releases are unnecessary. They show that concentrated bursts at the currently estimated timings do not outperform the energy control here. Per-band energy matching and PCM locality were verified before comparison.

Run `python -m resonance_lab.stop_release PLAN OUT --library /path/to/libespeak-ng.dylib` to produce all interventions. Use `--reuse-releases PREVIOUS_RENDER` to keep already generated, path-matched timed and spread audio. Grade with `python -m resonance_lab.phone_contrast_score PLAN OUT PHONETIC --match-arm planted-closure-release`, then `python3.11 -m resonance_lab.stop_release_audit PLAN OUT PHONETIC AUDIT` for the two-recognizer comparison.

[Two-recognizer results](stop-release-audit-2/scores.json) · [Per-case grades](stop-release-audit-2/grades.json) · [Local example with the baseline, timed burst, spread energy, closure and release, and native reference](stop-release-2/listen-map.mat.wav)

## Carrying phase and control state through word joins

The original renderer starts a new voiced phase integration at each word and reseeds each word's unvoiced source. This ablation holds the stored phone-control weights and same-length word schedules fixed. A new numerical clock integrates pitch in phrase time and samples the same phase at any overlapping word position. The next arm also reuses one seeded noise source over the phrase. The third replaces that source's regular frequency grid with jittered frequencies. The final arm additionally interpolates six low-band control frames around joins where both predicted endpoints are voiced. This applies to 24 of 210 joins in the reference-timed set and 20 of 123 joins in the free-timing set. The generated high-band residual is shared within each utterance. An exact PCM check matched each unmodified archived baseline before evaluating the changed renderer. The persistent phase clock and join smoothing are conventional code, while the acoustic controls still come from learned weights.

| Excitation and state | Reference-timed Whisper edits / 230 | Reference-timed wav2vec2 edits / 230 | Text-only Whisper edits / 139 | Text-only wav2vec2 edits / 139 |
|---|---:|---:|---:|---:|
| Original word resets | 82 | 154 | 79 | 111 |
| Carried voiced phase | 85 | 161 | 76 | 116 |
| Carried voiced phase and noise | 80 | 150 | 85 | 113 |
| Carried phase with jittered continuous noise | 96 | 156 | 152 | 116 |
| Jittered noise plus smoothed voiced joins | 88 | 157 | 79 | 114 |

Carrying phase and noise reduced both total edit counts under supplied word timing. The gain did not carry over to the prospective text-only set. All five variants passed the numerical join gate on the same total of three of 20 reference-timed utterances. The jittered continuous-noise arm generated 69 Whisper insertions on one prospective utterance, which remain in its aggregate. These data give no consistent gain from carrying oscillator state or this fixed local interpolation rule. They do not test a stateful planner learning coarticulation across words.

Run `python -m resonance_lab.continuous_excitation OUT --cohort matched` with `python3.11 -m resonance_lab.word_scores OUT`. Use `--cohort prospective` with `python3.11 -m resonance_lab.speech_feedback_scores OUT` and `python3.11 -m resonance_lab.continuous_excitation_audit OUT PLAN`. The commands consume the previously frozen phone and prospective recordings listed in their manifests.

[Reference-timed scores](continuous-matched-1/scores.json) · [Text-only results](continuous-free-1/scores.json) · [Word-group audit](continuous-free-1/excitation-audit.json) · [Local comparison of the same phrase](continuous-matched-1/listen-new-17.wav)

## Learning controls across word boundaries

Both join networks trained on 1,382 adjacent word boundaries from 180 connected utterances in the existing teacher archive. The held-out words and exact evaluation sentence texts were excluded from the training archive selection. Target acoustic windows come from the original connected waveforms, so they can span the end of one word and the start of the next. Both networks see the current predicted controls, its own phone, relative boundary position and word duration. The context arm also sees the opposing word's boundary phone and predicted endpoint controls. The local arm masks those same features. The two arms use the same architecture, recording examples, optimizer, seed and update budget. At synthesis, only low-band controls at the boundary may change, with a taper toward the word interior. The original excitation algorithm, word schedule and generated high-band residual are fixed.

| Boundary model | Reference-timed Whisper edits / 230 | Reference-timed wav2vec2 edits / 230 | Text-only Whisper edits / 139 | Text-only wav2vec2 edits / 139 | Passed join checks / 20 |
|---|---:|---:|---:|---:|---:|
| Frozen renderer | 82 | 154 | 79 | 111 | 3 |
| Local learned corrections | 191 | 152 | 187 | 113 | 3 |
| Corrections with neighboring context | 318 | 158 | 72 | 114 | 1 |

In the text-only set, Whisper improved on six of 16 sentences with the context arm, stayed tied on ten and worsened on none. Wav2vec2 worsened slightly overall. In the reference-timed set, the contextual arm triggered 104 and 126 extra insertions in two Whisper transcripts, accounting for nearly all of its large aggregate increase. The local arm triggered a similarly large insertion spike in one sentence on each set. These events remain in the raw edit totals. Measuring near the word joins, the median measured energy reset moved from 6.89 to 6.67 dB and the pitch reset moved from 3.16 to 3.12 semitones with context. Those small changes did not improve the combined join pass rate. The trained boundary residual does not yet generalize across timing conditions or recognizers.

Run `python3.11 -m resonance_lab.boundary_training_plan SELECTED_UTTERANCES TRAINING_PLAN` and `python -m resonance_lab.learned_joins WEIGHTS --training-timelines TRAINING_PLAN/training-timelines.json`. Render with `python -m resonance_lab.learned_joins OUT --weights WEIGHTS --cohort matched` or `--cohort prospective`. Use `word_scores` and `join_feature_audit` in Python 3.11 for the matched case. Use `speech_feedback_scores` and `continuous_excitation_audit` in Python 3.11 for the prospective case.

[Reference-timed scores](learned-join-matched-1/scores.json) · [Text-only scores](learned-join-free-1/scores.json) · [Join measurements](learned-join-matched-1/join-component-audit.json) · [Local listening comparison](learned-join-matched-1/listen-new-17.wav)

## Matched human and stock-voice training audio

The two low-band planners receive the same original 392 training clips and 215 added word segments from 72 matching transcripts. Each added pair has the same text position. The human side uses Linda Johnson's LJ Speech recordings and the synthetic side uses Ava. Both use the same rendering voice code. The source and narrator change together in this comparison. Held words and newly registered spellings were excluded from added transcripts. The synthesis planner, update count, seed, timing, high-band model, normalization and waveform renderer remain matched. [LJ Speech dataset and recording credits](https://keithito.com/LJ-Speech-Dataset/)

| Added training audio | Whisper edits / 139 prospective words | Wav2vec2 edits / 139 prospective words | Median acoustic distance to 30 LJ test words | Median acoustic distance to 28 *Lodore* test words |
|---|---:|---:|---:|---:|
| None | 79 | 111 | 7.42 dB | 7.29 dB |
| Stock voice | 84 | 111 | 7.14 dB | 7.17 dB |
| Human recordings | 73 | 116 | 6.28 dB | 6.93 dB |

The acoustic test compares time-normalized spectral shape after removing average level per frame. Its native clips are separate from the training set. The two evaluation sources have the same reader. The human-trained arm beat the stock-trained arm on 21 of 30 LJ Speech words and 18 of 28 *Lodore* words under that measure. These results show a movement toward the reference reader's spectra. They do not measure listener preference, general voice quality, or generalization to other human speakers. Whisper word errors fell with human supervision, while wav2vec2 errors rose. The prospective text-only comparison provides mixed evidence for pronunciation improvement.

Run `python3.11 -m resonance_lab.paired_human_data PAIRS` with the local LJ Speech subset. Then run `python -m resonance_lab.human_data_effect OUT --paired PAIRS --library /path/to/libespeak-ng.dylib` and `python3.11 -m resonance_lab.speech_feedback_scores OUT`. The shared upper-band model and clock are from the prior prospective experiment. A held human waveform is read only for acoustic scoring after synthesis.

[Paired training protocol](paired-human-data-1/protocol.json) · [Prospective recognizer scores](human-data-effect-1/scores.json) · [Native acoustic distance](human-data-effect-1/human-acoustic-scores.json) · [Local four-way listening comparison](human-data-effect-1/listen-prospective-03.wav)

## Learning and verifying an echo-question pitch cue

Two stock voices read 24 declarative sentences as statements and as echo questions. The 16 training texts and eight held-out texts are disjoint. The learned generator estimates a voice-conditioned pitch change over the last two words from paired measurements in voiced training frames. Two controls add a fixed four-semitone ramp or a one-parameter ramp calibrated on those same training recordings for each voice. At generation, the same words, word intervals and non-pitch control trajectories are used in all arms. The unconditioned pair replays identical PCM. No held reference audio is used during generation. An independent short-window pitch tracker measures movement from the penultimate word to the final voiced part of the last word.

| Question condition | Median extra ending rise | Median absolute error against native pair difference | Correct rise/fall direction / 16 |
|---|---:|---:|---:|
| Unconditioned | 0.00 semitones | 11.86 semitones | 0 |
| Fixed four-semitone ramp | 2.85 | 8.97 | 15 |
| Training-calibrated ramp | 7.66 | 4.42 | 15 |
| Learned two-word contour | 7.14 | 5.46 | 15 |
| Native reference | 11.86 | — | — |

The native question rose relative to the paired statement in 15 of 16 cases. The calibrated ramp matched the reference difference more closely than the learned two-word contour on 14 of 16 pairs. This is a result for pitch direction in echo questions with fixed timings and two known synthetic voices. It does not establish perceived naturalness, emphasis control, pause placement or timing adaptation.

On the same 124 words, Whisper and wav2vec2 counted 36 and 81 errors for the unmodified statement, 30 and 82 for the four-semitone rise, 37 and 73 for the calibrated ramp, and 40 and 81 for the learned contour. This does not identify a shared improvement in word recognition. The pitched variants use the original phone content, and both speech recognizers grade the resulting waveform.

Run `python3.11 -m resonance_lab.prosody_plan PLAN`, `python -m resonance_lab.prosody_model PLAN WEIGHTS`, and `python -m resonance_lab.prosody_model PLAN RENDER --weights WEIGHTS`. Run `python3.11 -m resonance_lab.prosody_audit PLAN RENDER AUDIT --word-score-out WORDS` and `python3.11 -m resonance_lab.speech_feedback_scores WORDS` for verification.

[Pitch and direction scores](prosody-audit-2/scores.json)

## Comma timing with held-out sentences

Two stock voices read 24 prompts with and without an internal comma. The fit used 16 distinct texts per voice and the evaluation used the other eight. The unmodified text renderer, a fixed 90 ms pause plus 15% lengthening, training-calibrated voice averages, and a ridge model conditioned on voice and clause type were compared. The controlled changes affect only the marked boundary and the word before it. The generated schedule comes from the learned word clock, and no reference waveform or reference interval enters synthesis.

| Arm | Aligned gap change error | Waveform quiet-gap change error | Error in log word-length ratio | Whisper errors / 176 | wav2vec2 errors / 176 |
|---|---:|---:|---:|---:|---:|
| Unmodified | 115.8 ms | 176.6 ms | 0.436 | 54 | 125 |
| Fixed | 90.0 ms | 89.8 ms | 0.296 | 48 | 114 |
| Calibrated per voice | 45.5 ms | 28.9 ms | 0.079 | 53 | 108 |
| Voice and clause type | 45.5 ms | 28.9 ms | 0.108 | 55 | 110 |
| Stock voice, no comma | — | — | — | 1 | 5 |
| Stock voice, with comma | — | — | — | 0 | 7 |

Timing errors are medians of absolute errors in the within-pair change. The native waveform had more quiet at the comma in all 16 pairs. Energy alignment retained an explicit gap increase in 10 pairs, since that aligner only retains qualifying quiet runs of at least 52 ms. The separate waveform audit measures contiguous quiet around the junction with an 8 ms RMS window at an RMS threshold of 0.004. The word-length result compares prescribed spans to aligned native spans. The calibrated voice averages performed as well as the context model on both gap measures and better on length. The recognizers chose different winners, and the native references remained much clearer.

Run `python3.11 -m resonance_lab.rhythm PLAN`, `python -m resonance_lab.rhythm PLAN --render RENDER`, and `python3.11 -m resonance_lab.speech_feedback_scores RENDER/recognition`.

[Timing scores](rhythm-render-1/scores.json)

## DSP verification with controlled distortions

Speech verification now has a separate acoustic audit. It uses standard STOI on time-synchronized modifications of the same reference signal. Two local probes measure relative 3.4–5.1 kHz energy and a peak in the multiband amplitude-envelope spectrum at the historical 42.1 ms recurrence period. The envelope probe uses five acoustic bands between 150 and 5,100 Hz, 4 ms power averages and a Welch spectrum up to a one-second window. Its reported score is the power near the target recurrence frequency relative to surrounding bins. The threshold tests are specific to this benchmark. [Taal et al., 2011](https://sps.ewi.tudelft.nl/pubs/Taal2011_1.pdf) · [Kates et al., 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10257526/)

Two thresholds were set using twelve unmodified stock readings. The other twelve stock readings and 24 deduplicated human recordings were held out. All perturbations preserved sample count. The strong bandwidth control kept 300–3,100 Hz. The flutter control applied sinusoidal amplitude modulation at 23.75 Hz and depth 0.45. Negative controls used the original waveform and a gain change with polarity inversion.

| Controlled distortion | Stock bandwidth flags / 12 | Human bandwidth flags / 24 | Stock flutter flags / 12 | Human flutter flags / 24 | Median STOI stock / human |
|---|---:|---:|---:|---:|---:|
| Clean | 4 | 0 | 1 | 0 | 1.000 / 1.000 |
| Gain and polarity | 4 | 0 | 1 | 0 | 1.000 / 1.000 |
| Narrow band | 12 | 24 | 1 | 0 | 0.876 / 0.879 |
| Flutter | 4 | 0 | 12 | 24 | 0.915 / 0.929 |
| Both | 12 | 24 | 12 | 24 | 0.820 / 0.815 |

The bandwidth threshold has a 4/12 clean false-alarm count in the stock test. The flutter probe detects strong whole-speech modulation at the selected frequency. In actual archived speech, it flagged four of twelve source-specific renders with the original oscillator grid and one of twelve after jitter. The excitation-only autocorrelation probe remains more direct when the renderer exposes its noise track. The human files come from the existing paired-data evaluation archive and primarily represent one reader.

For “We will stop near the map near the gate,” the jittered render measured −32.9 dB in the upper band. The generated upper-band extension reached −27.9 dB and the stock reference measured −28.7 dB. That matches the overall energy band while leaving room for the wrong sound to occupy that band. The earlier independent recognizer still misidentified “map.” The report omits STOI between separately synthesized utterances and clean speech because the underlying signals differ. STOI is an intelligibility estimate, and naturalness remains a listening outcome.

The next controlled consonant audit should score release and voicing events separately. Stop onset timing should be measured relative to the release and the start of periodic voicing on labeled word-initial stops. Word-final targets such as the consonants in “map” and “gate” need a separate check for released versus unreleased variants and for short-window spectral shape. Positive controls should flatten or shift a release at constant total energy, with legitimate unreleased stops retained as negative controls. Use the existing phonetic and orthographic recognizers as independent gates and preserve listener judgments when they disagree. [Lisker and Abramson, 1964](https://www.haskinslaboratories.org/vot) · [Stevens and Blumstein, 1978](https://pubmed.ncbi.nlm.nih.gov/512211/)

ViSQOL v3 is a candidate codec-quality comparison for aligned reference material. Its authors describe limitations when applying full-reference metrics to generative speech. No ViSQOL results are included here. The project is Apache-2.0 licensed. The implemented STOI dependency is the MIT-licensed `pystoi==0.4.1`, installed without copying implementation files into this repository. [ViSQOL v3 paper](https://arxiv.org/abs/2004.09584) · [ViSQOL license](https://github.com/google/visqol/blob/master/LICENSE) · [pystoi license](https://github.com/mpariente/pystoi/blob/master/LICENSE)

Run `python -m pip install pystoi==0.4.1` and `python -m resonance_lab.dsp_verifier OUT` from the project root with the preceding local archives. The new scores are diagnostic, and the experiment did not modify the renderer, the speech training reward, or pass thresholds.

[DSP summary](dsp-verification-2/scores.json) · [Case-level measurements](dsp-verification-2/measurements.json) · [Map and gate case](dsp-verification-2/map-gate.json)

## Short-time verification of stop-release interventions

An independent DSP probe scanned the scheduled target region, using four bands from 850 to 5,200 Hz. It measured the fraction of energy in the strongest six-millisecond window, the contrast with the preceding twelve milliseconds, and the four-band energy distribution at the peak. The probe sees the waveform and the search region. It gets the programmed burst center only for calculating placement error after detection. The short windows follow established phonetic work on stop consonants and retain the limitations of a program-defined search region. [Stevens and Blumstein, 1978](https://pubmed.ncbi.nlm.nih.gov/512211/) · [Haskins Laboratories on voice onset time](https://www.haskinslaboratories.org/vot)

The 80 held phrases each have intended and planted pronunciation variants. All 160 timed and spread intervention pairs match within 1 dB of total isolated edit energy after subtracting the frozen base waveform.

| Comparison | Cases where timed had greater peak concentration / 160 | Median increase in energy fraction | Median error in programmed peak position |
|---|---:|---:|---:|
| Isolated timed edit vs isolated spread edit | 160 | 0.439 | 0.78 ms |
| Full wave with timed edit vs full wave with spread edit | 124 | 0.055 | 1.69 ms |
| Full wave with timed edit vs no addition | 91 | 0.007 | 1.69 ms |

Greater local concentration can verify that an intended signal intervention occurred. It did not establish better pronunciation. On the 80 intended variants, the phonetic judge got 39 timed cases and 40 spread cases correct. The independent grapheme judge got 49 correct in each arm. Both target regions in the “map” and “gate” sentence have descriptive measurements. Their peak locations do not have manual release labels, and a final stop can be intelligible without an audible release. This test does not estimate voice onset time or validate a general release-presence threshold for native speech.

Run `python -m resonance_lab.release_verifier OUT` with the archived stop-release renders and recognizer grades. The publication also supplies a deterministic synthetic replay that verifies equal-energy burst concentration and checks a known time shift without a recording.

[Release scores](release-verifier-2/scores.json) · [Per-intervention measurements](release-verifier-2/measurements.json)

## Positive voice onset time on external speech

Voice onset time (VOT) measures the delay from a stop-consonant release to periodic voicing. This experiment uses the AutoVOT tutorial fixture at commit `7901092b870cde2d2e8a985deca9d01baffcecfc`. It contains 208 distinct WAV/TextGrid pairs from two speaker IDs. The verifier receives a target region from the fixture's word and phone tiers, independently of the supplied event timestamps. It evaluates candidates on a 1 ms grid using short-window energy in four frequency bands, local energy rise, periodicity and coarse timing. Its two event distributions are decoded jointly so voicing cannot precede release. A ridge scorer and a timing-only feature ablation provide matched controls. [AutoVOT repository and tutorial](https://github.com/mlml/autovot/tree/7901092b870cde2d2e8a985deca9d01baffcecfc) · [Sonderegger and Keshet, 2012](https://doi.org/10.1121/1.4763995)

The annotation audit changed the evaluation. The tutorial uses its `test` tier for decoding. All 116 endpoints in those files fall on a 10 ms grid to within 10 microseconds, while only 3 of 300 training endpoints do. The median voiced-stop interval is 90.0 ms in that tutorial tier and 10.0 ms in training. The evidence is consistent with the tutorial test bounds being search windows or using a different annotation convention. Their provenance as event labels remains unverified. All comparisons against those intervals remain in the output as diagnostics.

For the primary benchmark, each of the 150 source training examples is evaluated against a fit excluding both its speaker and its written target word. The source contains only initial /b/ and /p/ in controlled carriers.

| Scorer and input | Mean absolute VOT error | Median absolute VOT error | Within 10 ms / 150 |
|---|---:|---:|---:|
| Nominal word and phone boundaries | 78.1 ms | 79.7 ms | 2 |
| Event scoring, alignment features | 34.9 ms | 34.6 ms | 1 |
| Ridge, alignment and waveform | 10.1 ms | 2.9 ms | 130 |
| Event scoring, alignment and waveform | 6.5 ms | 2.9 ms | 133 |
| Same event scorer, filtered to 300–3,100 Hz at evaluation | 6.7 ms | 3.3 ms | 136 |

The scorer needs a supplied target region and covers positive VOT only. This offers evidence for acoustic timing on the two-speaker fixture. Reliability on generated speech, other consonants, prevoicing and unreleased stops still requires separate validation. The detector has no role in the synthesis reward. The code uses newly written NumPy/SciPy routines. AutoVOT code is LGPL-3.0 and the local external speech fixture is excluded from the publication packages. [Source license](https://github.com/mlml/autovot/blob/7901092b870cde2d2e8a985deca9d01baffcecfc/LICENSE)

Download the pinned tutorial files from the AutoVOT repository and extract only `experiments/data/tutorialExample` to `FIXTURES`. Run `python -m resonance_lab.vot_benchmark FIXTURES OUT` and `python -m resonance_lab.vot_benchmark FIXTURES RIDGE --scorer ridge`. All 208 WAVs were checked for unique hashes across the original split.

[Event scores and annotation audit](vot-benchmark-5/scores.json) · [Ridge comparison](vot-benchmark-ridge-5/scores.json) · [Case-level scoring](vot-benchmark-5/measurements.json)

## Closed-loop aspiration timing on controlled speech edits

The fitted event scorer controlled a single actuator that changes the positive VOT of word-initial /p/. Fifty-three recordings from the AutoVOT training partitions had enough aspiration to accept all four perturbations. The verifier was fit separately for each held speaker and written word. Each utterance received −30, −15, +15 and +30 ms edits, plus a clean control. The edit resamples only the central aspirated interval and retains the unedited release and vowel samples. The same coarse search clock is supplied across all variants, including the clock-only ablation. The scalar target was the annotated native VOT, and the renderer had the original speech waveform and known edit region. The controller saw the candidate waveform and target duration, so this isolates the timing feedback decision rather than testing unassisted synthesis or edit-region localization.

The acoustic verifier identified the direction of 198 of 212 planted shifts. Its mean absolute error for measured change from the clean recording was 4.25 ms. The duration controller used an 8 ms abstention threshold, and the iterative arm could select the original candidate or any of up to three proposed fixes.

| Controller | Mean absolute residual, perturbed | Within 10 ms / 212 | Perturbed cases made worse / 212 | Clean cases changed / 53 |
|---|---:|---:|---:|---:|
| Unrepaired | 22.5 ms | 0 | 0 | 0 |
| Clock only | 34.6 ms | 44 | 139 | 53 |
| One waveform-feedback proposal | 7.1 ms | 181 | 17 | 8 |
| Up to three waveform-feedback proposals | 6.0 ms | 180 | 6 | 5 |
| Oracle undo | 0.0 ms | 212 | 0 | 0 |

The iterative controller lowered mean error and reduced harmful corrections relative to one step, while one step placed one more case inside the 10 ms threshold. The 212 perturbed cases are four repeated interventions on 53 originals, with two speaker IDs.

An independent wav2vec2 phonetic model graded the shortened cases as a forced choice between the same pronunciation beginning with /p/ or /b/. The native audio favored /p/ in 53 of 53 cases. Shortened audio remained correct in 52 of 53. Both waveform-feedback variants returned to 53 of 53. The median /p/-over-/b/ log-likelihood margin moved from 4.98 after shortening back to 5.57 with iterative feedback, close to the native 5.57. The already high baseline leaves a one-case gain in categorical recognition and limits the claim to this perturbation, with no separate listener judgment.

Run `python -m resonance_lab.vot_repair FIXTURES OUT` and `python -m resonance_lab.vot_repair_score FIXTURES OUT SCORES` using the local phonetic CTC dependencies and pinned model from `phone_feedback_score.py`.

[Timing and clean-control results](vot-repair-2/scores.json) · [Independent phonetic scores](vot-repair-phonetic-1/scores.json)

## Positive VOT feedback on text-only synthesis

Twenty-four generated carrier sentences crossed six /p/–/b/ word contrasts with four voice labels. Five /p/ words were newly registered pronunciations and “pack” was already in the lexicon. The renderer reads text, the lexicon, model weights and seed. The observer learns from the positive-VOT AutoVOT training records with the evaluation words excluded. A population median for /p/ supplied the duration target, constrained by the generated word clock. No target recording or target-specific reference durations enter generation.

Four matched /p/ renders used the frozen base, a seeded burst alone, the burst with a fixed voicing command, or the same fixed release and up to three feedback adjustments of the local voicing control. The /b/ control changed the text and used the frozen renderer. The burst insertion and voicing envelope are explicit signal processing. Feedback chooses a numerical onset command using the generated waveform.

| Generated condition | Observer mean VOT target error | Phonetic CTC favored /p/ / 24 | Grapheme CTC favored /p/ / 24 |
|---|---:|---:|---:|
| Base /p/ | 33.9 ms | 24 | 14 |
| Burst only | 42.1 ms | 24 | 11 |
| Open-loop voicing | 38.9 ms | 23 | 12 |
| Waveform feedback | 18.3 ms | 23 | 12 |
| Base /b/ control | — | 23 | 5 |

Feedback moved the observer estimate closer to target on 17 of 24 pairs against open-loop voicing. That comparison produced no categorical phonetic rescue or regression. The phonetic judge strongly favored /p/ even on /b/ controls, limiting its ability to measure this contrast on synthesized speech. The more discriminating grapheme judge showed no aggregate gain from feedback, and the unmodified /p/ arm retained the best count. The VOT error here is agreement with the same observer used for selection. It is not a generated-speech annotation or evidence for improved intelligibility. This experiment leaves the production controls, observer domain transfer and independent intelligibility checks as distinct research questions.

Run `python -m resonance_lab.vot_text FIXTURES OUT`. Score phonetic CTC with `python -m resonance_lab.phone_contrast_score PRIOR_PLAN OUT PHONE --synthetic-only --match-arm feedback_vot`. Run `python3.11 -m resonance_lab.vot_text_audit OUT GRAPHEME --grade-grapheme`, then `python -m resonance_lab.vot_text_audit OUT GRAPHEME PAIRED` for the independent comparison.

[Generated observer scores](vot-text-1/scores.json) · [Phonetic scores](vot-text-phonetic-1/scores.json) · [Grapheme paired audit](vot-text-grapheme-paired-1/scores.json)

## Selecting generated stops using closure, release and aspiration

A multi-cue observer scores /p/ versus /b/ from measured voice onset time and relative band energy during closure, release and aspiration. It compares those energies with a later vowel window. The timing-only baseline fits the same logistic readout using VOT alone. The event detector uses the coarse word start and a neutral timing prior. It receives neither the intended phone class nor a phone-specific timing boundary.

On 132 eligible human recordings, the timing readout classified 122 correctly and the multi-cue readout classified 130 correctly. In this two-speaker benchmark the event detector held out the test speaker. The readout held out the test speaker and target spelling. The generated test spellings were excluded across the calibration. Both readouts were trained on features anchored by the training annotations and tested on features measured from acoustic event predictions.

The generated benchmark contains both members of six word pairs, four voices and five same-length candidates per target. Candidates include the unmodified model, a short and long voicing delay around a common burst, and the same short and long settings with closure attenuation and different burst gains. The short and long delays are source medians of about 10 and 75 ms. Both observers selected from the same frozen audio, with a separate phonetic CTC and grapheme CTC judging the actual requested word. No recognition score participated in selection. Explicit timing, closure and burst controls remain in the renderer. The learned components are the observation and contrast readout.

| Selection rule | Grapheme CTC correct / 48 | Phonetic CTC correct / 48 | Grapheme rescues | Grapheme regressions |
|---|---:|---:|---:|---:|
| Unmodified renderer | 33 | 25 | 0 | 0 |
| VOT-only selector | 29 | 24 | 2 | 6 |
| Multi-cue selector | 31 | 24 | 4 | 6 |
| Best candidate by the grapheme judge, in hindsight | 42 | 24 | 9 | 0 |
| Best candidate by the phonetic judge, in hindsight | 31 | 25 | 3 | 5 |

The multi-cue selector recovered two of the four cases lost relative to baseline by timing-only selection in aggregate. It still underperformed the unmodified renderer. The phonetic judge recognized only one of the 24 /b/ inputs even with hindsight selection, which makes its combined score unsuitable as evidence for a balanced distinction. The grapheme judge found nine baseline mistakes with an alternative available in the candidate bank. Its hindsight choices only bound this one judge; they do not provide independent evidence that those candidates are intelligible to a listener.

Run `python -m resonance_lab.stop_cue_selection FIXTURES RENDER`, `python -m resonance_lab.phone_contrast_score PRIOR_PLAN RENDER PHONE --synthetic-only --match-arm base`, `python3.11 -m resonance_lab.stop_cue_audit RENDER GRAPHEME --grade-grapheme`, then `python -m resonance_lab.stop_cue_audit RENDER PHONE GRAPHEME OUT`. An exploratory run conditioned the observer on phone identity and is excluded from these results. The reported observer uses a neutral timing prior and holds the evaluated speaker out of calibration fits.

[Calibration and candidate protocol](stop-cue-selection-2/protocol.json) · [Paired recognition results](stop-cue-audit-2/scores.json) · [Candidate-level recognition margins](stop-cue-audit-2/measurements.json)

## Calibrating candidate selection on generated speech

The same five-candidate bank was scored by a selector fit on generated examples. Each evaluation held out its entire minimal-pair family and renderer voice. This left 30 source cases and 120 nonbaseline candidate comparisons per fit. A ridge readout predicts the improvement in grapheme CTC log margin relative to the original render. Its inputs are differences in acoustic cues, the original cue vector, the target phone and the candidate-control indicators. Targets are clipped at ±3 and the original render has predicted gain zero. A conservative arm requires predicted gain above 0.25. A matched simple control chooses a fixed arm per phone using the same 30 cases. Human-calibrated VOT and multi-cue selectors are retained.

Candidate selections were frozen before independent Whisper small transcription. Whisper decoded all candidates without a prompt, and the audit reports target-word and full-sentence correctness. The grapheme outcomes are a held-out test of the training surrogate. The stock voices provide a separate positive control on identical sentences, with no effect on policy fitting or decisions.

| Selection rule | Held-out grapheme surrogate correct / 48 | Whisper open target correct / 48 |
|---|---:|---:|
| Unmodified renderer | 33 | 0 |
| Timing-only native selector | 29 | 0 |
| Multi-cue native selector | 31 | 0 |
| Fixed candidate per phone | 32 | 0 |
| Generated-domain ridge selector | 35 | 0 |
| Ridge selector with the 0.25 gain gate | 33 | 0 |

None of the 240 generated candidates decoded to the intended word, and none decoded to the paired competitor as its last token. Whisper often returned unrelated words or stopped after the carrier. The stock-voice control got 12 of 24 words right with the same carrier. Errors such as “We can save it” for “We can say pit” make open Whisper a low-sensitivity verifier for this specific challenge. Its zero-candidate upper bound still rules out treating the gain on the grapheme surrogate as a verified open transcribing improvement.

[Cross-judge open transcription](stop-cue-transfer-1/scores.json) · [Selection receipts](stop-cue-transfer-1/selections.json) · [Stock controls](stop-cue-transfer-anchors-1/scores.json)

Whisper reproduced the exact carrier prefix in 127 of 240 generated candidates. It stopped at the carrier in 22 and ended with “that” in 66. This provides a stronger failure description than the target-word count alone.

A follow-up forced contrast compared Whisper's likelihood for each minimal-pair sentence from the first differing token through end of text. It also reported a variant that subtracts the likelihood difference measured on silence. The same checkpoint favored the intended stock word on all 24 matched controls under both forced readouts. On the synthetic bank, the raw forced readout favored the intended word in 33 of 48 base renders and 32 after generated-domain ranking. With silence adjustment, the counts were 31 of 48 for the base and 25 for the ranker. The raw and adjusted readouts therefore both failed to confirm an improvement, even though the ranker raised grapheme-surrogate accuracy. Forced recognition tests whether the waveform favors one supplied alternative. It does not establish open transcription or listener intelligibility.

Run `python -m resonance_lab.stop_cue_transfer prepare BANK AUDIT OUT` to freeze selection. Run `python3.11 -m resonance_lab.stop_cue_transfer grade OUT` and `python3.11 -m resonance_lab.stop_cue_transfer summarize OUT AUDIT`. The same module provides `prepare-anchors BANK ANCHORS`, `grade ANCHORS` and `summarize-anchors ANCHORS`. Run `python3.11 -m resonance_lab.stop_cue_whisper_contrast BANK ANCHORS OUT CONTRAST` for the forced readout.

[Whisper forced contrast](stop-cue-transfer-contrast-1/scores.json) · [Forced-contrast candidate measurements](stop-cue-transfer-contrast-1/grades.json)

## Factorial carrier and target-word swaps

A waveform swap isolated the generated target word from its carrier on 24 matched “We can say WORD” prompts using two voices and six pairs of words. The generated boundaries reproduce the base waveforms byte for byte using the recorded model revision and seed. Stock boundaries come from forced alignment and energy snapping. All spliced arms use the same per-unit level matching, six-millisecond fades and either a zero or 50 ms inserted gap. Native and generated parts retain their original durations.

| Carrier → target | Open Whisper at 0 ms / 24 | Open Whisper at 50 ms / 24 | Forced grapheme at 0 ms / 24 | Forced grapheme at 50 ms / 24 |
|---|---:|---:|---:|---:|
| Generated → generated | 0 | 0 | 18 | 18 |
| Stock → generated | 0 | 0 | 22 | 20 |
| Generated → stock | 13 | 18 | 23 | 23 |
| Stock → stock | 14 | 17 | 24 | 24 |

The continuous originals yielded 0/24 generated target words and 12/24 stock words on open Whisper. In this controlled comparison, replacing the target recovered substantially more than replacing the carrier or adding a pause. The generated target also ran substantially shorter, with a median duration of 218 ms compared with 352 ms for the stock target. The swap leaves internal timing, articulation, and spectral differences bundled. It identifies the target region as the main source of the tested failure and does not explain which property of that region is causal. Spliced examples are diagnostic and use stock speech explicitly.

Run `python -m resonance_lab.word_boundary_swap freeze-clock BANK ANCHORS CLOCK`, then `python3.11 -m resonance_lab.word_boundary_swap swap BANK ANCHORS CLOCK OUT`. Run `python3.11 -m resonance_lab.stop_cue_transfer grade OUT`, `python3.11 -m resonance_lab.stop_cue_audit OUT GRAPHEME --grade-grapheme`, and `python3.11 -m resonance_lab.word_boundary_swap evaluate OUT BANK_WHISPER STOCK_WHISPER --contrast GRAPHEME/grades.json`.

[Factorial recognition scores](word-boundary-swap-1/scores.json) · [Stock and generated boundary receipts](word-boundary-swap-1/boundaries.json)
