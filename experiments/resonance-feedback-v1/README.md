# Learned resonance and auditory feedback

This research snapshot extends the shared learned oscillator with a learned resonance curve. It compares learned and conventional feedback controllers, tests a learned inverse on purely periodic sound, and measures what is lost when we replace recorded-word playback with generated audio.

| Experiment | Result |
|---|---|
| Control with measured harmonics | The learned inverse recovered all 192 simulated cases in the pitch and bandwidth extrapolation condition. The conventional sparse fit did likewise. A direct learned observer was much weaker. |
| Known-word speech | From recorded words, Whisper and wav2vec2 counted 33 and 77 errors on 216 reference words. The learned trajectory renderer with its own timing counted 39 and 122. |
| Teacher choice | The same compact neural decoder trained on connected words scored 81 and 154 errors, compared with 102 and 183 from isolated words. |
| New word types | The phoneme controllers remain substantially behind the recorded-word ceiling. Negative results and the matched controls are retained. |
| Human speech | Six clips test analysis and resynthesis of measured controls from human speech. This does not show text-only synthesis or new-speaker generalization. |

[Full methods, results and limitations](artifacts/resonance/RESULTS.md) · [Synthetic correction audio](artifacts/resonance/resonance-before-after.wav) · [Cross-domain synthetic audio](artifacts/resonance/musical-resonator.wav)

## Controlled speech follow-up

On the same 216 reference words, playing individual recordings yielded 23 held-back Whisper edits and failed all 24 join checks. Automatically repaired carrier recordings cleared seven joins with 33 Whisper edits. The split-excitation learned renderer made 56 Whisper edits. Source-specific compression improved it to 51 with a comparable storage budget. A matched new-word training run favored carrier recordings over isolated recordings with both recognizers. These comparisons retain earlier failures and all per-utterance grades.

[Recording comparison](artifacts/resonance/recording-comparison-1/scores.json) · [Capacity ablation](artifacts/resonance/control-capacity-1/scores.json) · [Isolated phoneme training](artifacts/resonance/teacher-isolated-1/scores.json)

## Speech artifacts and feedback follow-up

The evenly spaced generated noise source produced a repeat every 42 ms. Jitter removed the recurrence in 12 frozen-phase trials. A generated upper band improved the learned renderer from 46 to 40 Whisper edits and from 118 to 109 wav2vec2 edits on the same 216 test words. The native low-pass reference remained far clearer. On human-conditioned speech, learned and conventional feedback both corrected planted equalization errors, and the comparison did not establish pronunciation repair.

[Bandwidth comparison](artifacts/resonance/highband-release-1/scores.json) · [Stationary noise example](artifacts/resonance/noise-recurrence-2/stationary-example.wav) · [Human speech feedback](artifacts/resonance/speech-feedback-2/results.json)

## Withheld pronunciation follow-up

Adding a phone-conditioned upper band improved aggregate recognition while leaving the withheld words unresolved. The targeted donor experiment then added 104 recordings per arm using the same voices, carrier and phone counts. Targeted narrowband training made 26 of 35 withheld-word substitutions and deletions on Whisper, versus 29 for the matched control, and 32 versus 34 on wav2vec2. Most of the gain concentrated in one word. Results include a per-word audit and the limits of the pronunciation check.

[High-band outcomes](artifacts/resonance/phoneme-highband-1/scores.json) · [Matched context results](artifacts/resonance/context-training-1/scores.json) · [Held-out word audit](artifacts/resonance/context-training-1/held-word-audit.json)

## Listening repair, unassisted timing and training scale

A listening verifier chose changes to individual generated words. Held-back Whisper improved from 82 to 77 edits and wav2vec2 from 154 to 153 on the original evaluation. The released prospective results also compare text-driven timing against supplied word timings. One local text-only replay reproduced the waveform byte for byte using numerical checkpoints with no recording access.

A new nested sample of connected speech tests training scale. Adding 1,684 word segments reduced prospective text-driven edits from 79 to 71 in Whisper and 111 to 109 in wav2vec2. The improvement concentrated in voices represented in the additional archive examples. Newly registered words remained difficult.

[Listening repair](artifacts/resonance/phonetic-repair-1/repair-audit.json) · [Prospective scores](artifacts/resonance/prospective-scores-1/scores.json) · [Training scale audit](artifacts/resonance/archive-scale-1/scale-audit.json)

## Phoneme verification and correction

An isolated consonant feedback loop did not reliably outperform a controller with waveform feedback masked. An independent whole-phrase forced-choice judge identified 109 of 112 native pronunciations. In generated phrases, the controller trained on isolated sounds failed to restore any of the 13 independently detectable planted substitutions and made four previously correct choices worse.

[Consonant correction experiment](artifacts/resonance/phone-feedback-2/independent-phoneme-scores.json) · [Whole-word contrast scores](artifacts/resonance/phone-contrast-scores-1/scores.json) · [Paired repair audit](artifacts/resonance/phone-contrast-scores-1/audit.json)

## Contextual repair, abstention, and stop cues

A contextual feedback controller recovered one of 13 independently detected substitutions and created three new errors. An abstention model trained on separate word pairs did not improve the held-out decisions. Its confidence-only baseline retained phonetic accuracy and slightly improved the separate grapheme judgment.

The stop-release comparison uses energy-matched generated noise. On 80 planted contrasts, concentrated bursts scored 28 and 30 correct with the phonetic and grapheme recognizers. The energy-spread controls scored 33 and 34. Adding a learned closure to the timed burst scored 28 and 31. The matched native references scored 77 and 75.

[Contextual repair](artifacts/resonance/contextual-phone-scores-1/audit.json) · [Repair gate](artifacts/resonance/repair-gate-evaluation-1/held-scores.json) · [Stop-release comparison](artifacts/resonance/stop-release-audit-2/scores.json)

## Continuous excitation, word joins and human supervision

Carrying oscillator state through words gave no consistent gain across the reference-timed and text-only tests. A learned context-aware boundary model also produced mixed outcomes, including repetition failures retained in the raw grades.

A paired data experiment compared human and stock speech with matching transcripts and word positions. Human supervision moved generated spectra closer to a held human reader in two books, while recognition results disagreed. The experiment includes protocols, raw transcripts, acoustic distance measurements and a zero-TTS synthetic replay.

[Phase and noise comparison](artifacts/resonance/continuous-matched-1/scores.json) · [Learned join controls](artifacts/resonance/learned-join-matched-1/join-component-audit.json) · [Matched human supervision](artifacts/resonance/human-data-effect-1/human-acoustic-scores.json)

## Acoustic verification and punctuation

The acoustic audit adds STOI on synchronized controls and separate bandwidth, flutter and stop-release probes. The 42 ms probe detected all 36 planted flutter cases, with one flag among 36 clean controls. On 160 archived render pairs, short-window concentration distinguished a timed burst from an energy-matched spread in 124 cases. The phoneme and grapheme judges showed no intelligibility gain from the timed bursts. Echo-question and comma tests retain the simpler calibration controls, which matched or beat the more complex learned variants on the respective acoustic targets.

[DSP scores](artifacts/resonance/dsp-verification-2/scores.json) · [Stop-release verification](artifacts/resonance/release-verifier-2/scores.json) · [Pitch audit](artifacts/resonance/prosody-audit-2/scores.json) · [Comma audit](artifacts/resonance/rhythm-render-1/scores.json)

The recording-free release verifier replay is available with `python -m resonance_lab.release_verifier_replay`. Speech data and fitted speech weights are required to rerun the corpus experiments locally.

## Voice onset timing and feedback

A timing observer trained on external acoustic annotations reached a 6.5 ms mean error for the interval from release to voicing on 150 cross-validated /b/ and /p/ clips, with speaker and written word held out. The fixture's separate tutorial decoding tier has a different timestamp distribution and remains diagnostic. On edited human speech, a bounded waveform-feedback controller reduced average planted timing error from 22.5 to 6.0 ms.

On generated /p/ phrases, the same idea improved agreement with the selecting observer. The more discriminating independent recognizer favored /p/ in 12 of 24 cases with or without feedback, versus 14 of 24 for the unmodified renderer. A phonetic judge favored /p/ even on most /b/ controls. These results separate control of an acoustic measure from reliable pronunciation correction.

[Annotation audit and timing benchmark](artifacts/resonance/vot-benchmark-5/scores.json) · [Edited human speech repair](artifacts/resonance/vot-repair-2/scores.json) · [Text-only feedback scores](artifacts/resonance/vot-text-1/scores.json) · [Independent contrast audit](artifacts/resonance/vot-text-grapheme-paired-1/scores.json)

## Candidate selection and the target-word failure

The multi-cue observer differentiated 130 of 132 held human recordings but selected 31 of 48 generated contrasts correctly under the grapheme judge. The original renderer scored 33. A later selector trained on generated candidates improved its held-out training surrogate to 35 of 48 but regressed under independent Whisper forced choice.

The carrier/target swap localized the open transcription failure. At a 50 ms boundary gap, generated carriers with stock targets scored 18 of 24, and stock carriers with generated targets scored zero. The stock/stock spliced control got 17. The generated targets were substantially shorter, so the experiment does not isolate target duration from internal articulation.

[Multi-cue contrast](artifacts/resonance/stop-cue-audit-2/scores.json) · [Independent forced choice](artifacts/resonance/stop-cue-transfer-contrast-1/scores.json) · [Factorial swaps](artifacts/resonance/word-boundary-swap-1/scores.json)

## Gemma audio input for Qwen3

Span-aligned continuous inputs followed by targeted LoRA tuning reduced held-out human-speech word errors from 56 to 33 on 132 LJ Speech words and from 166 to 128 on 406 external words. The external target noun was recognized in 32 of 58 cases with intact audio and in none after another clip was substituted. The experiment retained CTC and text-copy controls. It did not recover any of the 24 held stock-voice target words.

[Architecture, reproducibility and limitations](docs/GEMMA_QWEN_AUDIO.md) · [Aggregate recognition results](artifacts/gemma-qwen-audio/subword-grounded-1/scores.json) · [Matched versus swapped audio](artifacts/gemma-qwen-audio/subword-grounding-probe-1/audio-probe.json)

## Replay and rerun

Run from this package directory on Apple Silicon. The verified environment used Python 3.15.2 with MLX 0.32.4. The synthetic replay uses the included learned oscillator, resonance weights and sparse observer. No speech recordings or TTS service are needed.

```sh
python3.15 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python replay.py
```

The same learned kernel generates the signal and serves as a differentiable inverse model. Its optimizer estimates controls from measured harmonic amplitudes. These feedback decisions use a fixed proportional controller. Independent analytic fits and open-loop controls are in the evidence.

To rebuild the synthetic trials, use a **separate copy** of the package directory and remove or relocate the existing `artifacts/resonance/feedback-seed-*` result directories from that copy before rerunning. Preserve `artifacts/compute.safetensors`.

```sh
for seed in 40101 40117 40129; do
  .venv/bin/python -m resonance_lab.experiment "artifacts/resonance/feedback-seed-$seed" --seed "$seed"
done
for study in stress harmonic_feedback learned_inverse transfer_waveforms; do
  .venv/bin/python -m "resonance_lab.$study" artifacts/resonance
done
```

The archive includes the research code and recorded scores for the later speech branches. Their historical reruns require the original locally collected word banks and voice checkpoint, which are not distributed. The previous release documents word banks, frozen verifier timings and setup with user-supplied authorized audio. This snapshot uses its bundled reader and scorer source. Train and render with the MLX environment and score with the Python 3.11 TorchAudio / Whisper environment used there. Exact input names, held-out words and training assumptions are in the protocols. [Previous verification release](https://github.com/CamdenBopp/neural-compute/tree/speech-verification-v1/experiments/speech-verification-v1)

Public audio and weights in this snapshot are generated from non-speech numerical teachers. The macOS stock-voice recordings and trained speech weights stay local because the system voice license restricts public sharing. Human recording credits and the limits of the controlled resynthesis test are in the report. [Apple software license, section 2F](https://www.apple.com/legal/sla/docs/macOSTahoe.pdf#page=3)
