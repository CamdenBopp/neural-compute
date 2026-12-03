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

[Original matched comparison](matched-word-1/scores.json) · [Trajectory comparison](trajectory-1/scores.json) · Recorded words followed by the generated version (local recording)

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

[Free synthesis scores](free-speech-1/scores.json) · [Free synthesis protocol](free-speech-1/protocol.json) · Listen to a fully generated familiar-word sentence (local recording)

## Acoustic boundary refinement

A one-pass monotonic alignment estimated phone durations from the word recordings, then trained a within-word planner to use those boundaries. The estimated duration prior is learned only from the training word types. This follow-up did not repair the withheld-word problem. The alignment variant made 332 Whisper word edits, including 222 insertions, and 167 wav2vec2 edits out of 230 reference words. The equal-time within-word model made 103 and 173 edits. The large Whisper insertion count and the small wav2vec2 improvement make this a failed refinement for intelligibility. [Refinement results](phoneme-alignment-1/scores.json)

## Independently timed phone supervision

The previous alignment refinement derived its boundaries from the same controller it was trying to improve. This follow-up uses eSpeak’s phoneme events and constrained spectral DTW to transfer boundaries onto 392 connected-word training clips. All 49 donor pronunciations matched the existing phone sequences after normalization. The eight withheld words received no donor audio or pronunciation timings. At inference, the phone timing prior learned on training recordings and the existing oscillator and resonance weights generate the waveform without eSpeak or waveform-unit retrieval.

On the same 20 sentences and 230 words, this version made 101 Whisper edits and 172 wav2vec2 edits. The equal-time within-word baseline made 103 and 173. The earlier self-alignment version made 332 and 167. On the 35 occurrences of withheld words, Whisper substitutions and deletions fell from 33 to 28. This small targeted gain did not materially change the sentence-wide counts. The independent teacher also avoided the Whisper insertion spike. The recorded comparator scored 33 and 91. This leaves pronunciation and waveform detail as unresolved even with a stronger alignment teacher.

[Donor audit](teacher-boundaries-1/donor-audit.json) · [Independent alignment results](teacher-boundaries-1/scores.json) · [Training and inference protocol](teacher-boundaries-1/protocol.json)
