# Gemma audio input for our Qwen3 checkpoint

The audio front end uses the frozen 304.8M-parameter Gemma 4 encoder extracted by rnagabh. Its 1,536-dimensional projected frame sequence becomes a trainable continuous input sequence for our local 4-bit Qwen3-4B-Instruct-2507. The bridge maps it to Qwen's 2,560-dimensional embedding space and matches the scale of ordinary token embeddings. A second stage trains rank-8 adapters on Q and V in the last four attention layers alongside the bridge. The original Gemma and quantized Qwen weights are loaded separately and preserved. This is audio input and text output. [Encoder card](https://huggingface.co/rnagabh/gemma4-audio-encoder) · [Qwen upstream model](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507)

The extracted encoder is pinned at `e3fb768d7c9e7aff20429cafa5739f58d29d985f`. The local Qwen manifest pins its 4-bit revision and upstream tokenizer-template overlay. Encoder extraction requires the checkpoint to load with zero missing, unexpected, or mismatched tensors. Features are cached locally so the Torch encoder and MLX decoder can run sequentially. The explicit extraction and training paths are `media_library/gemma_qwen_features.py` and `media_library/gemma_qwen_train.py`.

The pilot uses the existing local LJ Speech recordings and transcript manifests. The split follows the source training/test assignment, with a seeded split of the training examples into training and validation. The stock-voice test is separate. The training task is verbatim transcription. Only reference answer tokens contribute to the training loss. Greedy evaluation includes intact audio, zeroed audio, and audio shuffled between held-out prompts. The transcript is never passed during generation.

Run with the pre-existing MLX environment and a separate Torch environment for Gemma. The pilot uses Transformers 5.5.0, Torch 2.10.0 and SciPy 1.16.3 in the Torch environment, and MLX-LM 0.32.2 in the MLX environment.

```sh
.venv-gemma-audio/bin/python -m media_library.gemma_qwen_features \
  artifacts/source_filter/corpus-scale-1 artifacts/gemma-qwen-audio/features-1 \
  --stock artifacts/resonance/stop-cue-transfer-anchors-1
.venv-executable/bin/python -m media_library.gemma_qwen_train \
  artifacts/gemma-qwen-audio/features-1 artifacts/gemma-qwen-audio/pilot-2
.venv-executable/bin/python -m media_library.gemma_qwen_train \
  artifacts/gemma-qwen-audio/features-1 artifacts/gemma-qwen-audio/pilot-2 --evaluate
```

To transcribe a mono 16-bit PCM WAV, first extract its frame sequence with `--single`, then invoke the Qwen adapter with `--predict`.

```sh
.venv-gemma-audio/bin/python -m media_library.gemma_qwen_features \
  input.wav /tmp/input-gemma-sequence.npy --single
.venv-executable/bin/python -m media_library.gemma_qwen_train \
  /tmp/input-gemma-sequence.npy artifacts/gemma-qwen-audio/pilot-2 --predict
```

## Pilot results

The pilot trained 192 bridge updates and 144 joint bridge and LoRA updates on 192 source clips. The final local adapter has 4,265,472 trainable parameters and eight learned attention adapters. Validation cross-entropy fell from 6.39 to 4.03, but this primarily reflects better continuation with the correct transcript tokens supplied. Greedy held-out transcription made 249 edits on 132 words of LJ Speech and 142 edits on 48 words of stock speech. Both sets had zero exact transcripts. The untrained and shuffled controls were also poor, and the blank-audio condition returned responses that normalized to no transcript words.

A length-matched probe held the expected transcript fixed and varied only the audio sequence. The joint adapter preferred matching audio to wrong audio in 4 of 12 LJ Speech clips and 12 of 24 stock clips. It preferred the original to the reversed embedding sequence on 12 of 12 LJ Speech clips, but temporal sensitivity did not establish lexical alignment. The direct WAV-to-adapter replay completed and also produced an unrelated answer. These results establish the adapter and execution path, with intelligible speech recognition still unresolved.

[Training trace](../artifacts/gemma-qwen-audio/pilot-2/loss.json) · [Greedy evaluation](../artifacts/gemma-qwen-audio/pilot-2/scores.json) · [Matched and swapped audio probe](../artifacts/gemma-qwen-audio/pilot-2/audio-probe.json)

## Frame alignment follow-up

A small character CTC readout tested whether the encoder already preserves ordered words. Both input variants use the same 192 training clips, the same 24 validation clips, and the same temporal readout architecture. The only difference is whether the readout sees the 1,536 projected features or the 1,024 hidden features before Gemma's final audio projection. Checkpoint selection uses validation character error. Greedy evaluation reports correct audio, wrong same-cohort audio adjusted to the same number of frames, a reversed frame sequence, and zero audio.

| Held-out group | Projected word errors | Hidden word errors | Hidden wrong-audio errors |
|---|---:|---:|---:|
| LJ Speech (132 words) | 62 | 60 | 141 |
| Stock voices (96 words) | 72 | 61 | 51 |

The frozen encoder contains much more usable phonetic information than the original autoregressive Qwen attachment extracted. The different voice source remains difficult. In that set, the hidden readout got fewer word edits with mismatched audio of a similar length, likely because the common carrier phrase dominates the word-error count. Same-reader performance with swapped and reversed audio gives the cleaner evidence for lexical and timing alignment.

The character lattice expands each CTC utterance into up to ten acoustic alternatives, with no reference text used to form the candidates. Exact CTC prefix mass was checked against exhaustive paths on a small example. Acoustic-only hidden-feature beams made 59 word errors on LJ Speech and 61 on the stock controls. The best hypothetical selection from those banks could reach 51 and 44 respectively, which gives some room for rescoring.

```sh
.venv-gemma-audio/bin/python -m media_library.gemma_qwen_features \
  artifacts/source_filter/corpus-scale-1 artifacts/gemma-qwen-audio/features-hidden-1 \
  --stock artifacts/resonance/stop-cue-transfer-anchors-1 --tap hidden
.venv-gemma-audio/bin/python -m media_library.gemma_audio_ctc \
  artifacts/gemma-qwen-audio/features-hidden-1 artifacts/gemma-qwen-audio/ctc-hidden-1
.venv-gemma-audio/bin/python -m media_library.gemma_audio_beam \
  artifacts/gemma-qwen-audio/features-hidden-1 artifacts/gemma-qwen-audio/ctc-hidden-1 \
  artifacts/gemma-qwen-audio/lattice-hidden-1
```

[Projected-feature probe](../artifacts/gemma-qwen-audio/ctc-projected-1/scores.json) · [Hidden-feature probe](../artifacts/gemma-qwen-audio/ctc-hidden-1/scores.json)

## Qwen rescoring of the frozen acoustic bank

We scored the hidden-feature acoustic candidates using our unadapted Qwen as a text prior, the trained joint attachment with matching projected audio frames, the attachment with zero audio frames, and the difference of its two scores. The interpolation coefficient with the CTC score was selected only on the validation recordings.

| Selection score | Weight selected on validation | LJ Speech errors / 132 | Stock errors / 96 |
|---|---:|---:|---:|
| Hidden CTC beam alone | 0 | 59 | 61 |
| Frozen Qwen text prior | 0 | 59 | 61 |
| Joint attachment with audio | 0.125 | 59 | 61 |
| Joint attachment with zero audio | 0.25 | 57 | 61 |
| Joint real-audio score minus its zero-audio score | 0.125 | 62 | 61 |

Qwen's strongest scored selection in this run used blank audio. The real-audio-conditioned attachment had no held-out gain. None of the stock recordings had the correct final word in the hidden or projected candidate banks, even as a lower-ranked candidate. The common carrier therefore explains part of the stock word-error improvement and provides evidence to improve acoustic coverage before relying on a better selector.

For the ranking comparison, run `python -m media_library.gemma_qwen_rescore PROJECTED_FEATURES HIDDEN_LATTICE ADAPTER OUT --cached` in the MLX environment. The cached path shares the immutable audio prefix between alternatives. Its scores were cross-checked against independent full-sequence forwards to within 0.7 summed log-score on both example modes; small low-precision attention differences can affect near-ties. Use `python -m media_library.gemma_audio_ctc FEATURES.npy CTC_CHECKPOINT --predict` in the Torch environment for the standalone aligned readout.

[Qwen rescoring outcome](../artifacts/gemma-qwen-audio/rescore-hidden-1/scores.json) · [Ranked acoustic candidates](../artifacts/gemma-qwen-audio/lattice-hidden-1/lattice.json)

## Matched voice-diversity trial

Both expanded arms start with the original 192 training utterances and receive the same 192 additional transcripts. In one arm, the new recordings come from the same LJ Speech reader. In the other, five stock voices read those exact transcripts. The evaluation keeps the original held LJ Speech files and the Ava/Samantha stock probes and adds 58 human recordings from two external AutoVOT speakers. The external transcript comes from the fixture's word tier. The original test carrier phrases and stock evaluation voices are excluded from training. Validation uses the same held LJ Speech set in both arms.

| Training arm | Clips | Training audio seconds | LJ Speech word errors / 132 | Stock errors / 96 | External human errors / 406 |
|---|---:|---:|---:|---:|---:|
| Prior readout | 192 | 1,049 | 60 | 61 | 197 |
| More human speech, seed 821 | 384 | 2,171 | 60 | 63 | 176 |
| Mixed voice, seed 821 | 384 | 1,977 | 58 | 77 | 208 |
| More human speech, seed 1407 | 384 | 2,171 | 85 | 77 | 271 |
| Mixed voice, seed 1407 | 384 | 1,977 | 58 | 62 | 229 |

Fresh training is sensitive to the seed. The relative effect reversed in the external human set, from 32 more errors with mixed voices to 42 fewer. The mixed arm reduced exposure to audio seconds by about 9% relative to the all-human arm, despite matching transcripts and clip counts. Every readout missed all 24 stock target words. That outcome includes failures at the last word even when portions of the carrier are intelligible.

[Fresh matched comparison, seed 821](../artifacts/gemma-qwen-audio/diversity-results-1/scores.json) · [Fresh matched comparison, seed 1407](../artifacts/gemma-qwen-audio/diversity-results-2/scores.json)

### Matched continuation from the trained readout

The continuation control starts both data arms from the same prior readout and uses the same 12-epoch ceiling, 0.00035 learning rate, and validation rule. The starting checkpoint is eligible at epoch zero. This changes the optimization setup and anchors the comparison to a model that already reads the source features.

| Continued training | LJ Speech errors / 132 | Stock errors / 96 | External human errors / 406 |
|---|---:|---:|---:|
| More human speech, seed 821 | 51 | 62 | 169 |
| Mixed voice, seed 821 | 63 | 60 | 195 |
| More human speech, seed 1407 | 56 | 52 | 165 |
| Mixed voice, seed 1407 | 58 | 64 | 190 |

Adding human speech reduced word errors on the two external human speakers in both warm-start seeds, from 197 to 169 and 165. The mixed arm also improved slightly relative to the starting checkpoint on that cohort, with 195 and 190 errors. Stock-carrier recognition varied across seeds, and all arms still missed the 24 stock target words. The result concerns the frame-aligned readout. The Qwen decoder did not train during this comparison.

To reproduce the matched extensions, run `python3.11 -m media_library.gemma_audio_diversity prepare BASE LJ VOT CAPTURE` and `python -m media_library.gemma_audio_diversity extract BASE CAPTURE DATASETS` in the Gemma environment. Use `python -m media_library.gemma_audio_ctc DATASETS/human HUMAN --epochs 12 --seed 821 --learning-rate .00035 --initialize PRIOR` and the same command with `DATASETS/mixed MIXED`. The fixed prior can be scored with `python -m media_library.gemma_audio_ctc DATASETS/base CONTROL --evaluate-only PRIOR`. Summarize with `python -m media_library.gemma_audio_diversity compare CONTROL HUMAN MIXED DATASETS RESULTS`. The same workflow used seed 1407 independently. Fresh fits use 24 epochs with the default learning rate and omit `--initialize`.

[Continuation comparison, seed 821](../artifacts/gemma-qwen-audio/diversity-warm-results-821/scores.json) · [Continuation comparison, seed 1407](../artifacts/gemma-qwen-audio/diversity-warm-results-1407/scores.json)

## Span-aligned input to Qwen

A new attachment learns a direct map from pooled Gemma hidden frames to the frozen Qwen token embedding space. An acoustic CTC path aligns the training character sequences. Qwen's tokenizer offsets then identify which aligned frames to pool for each training subword. The bridge uses mean and center frames and is supervised by retrieval among the training token embeddings. It trains on 6,071 subwords from 384 human utterances. Top-one token retrieval reaches 90.4% on validation reference-aligned tokens that are in the training vocabulary. The training vocabulary covers 70.9% of all validation token occurrences. These numbers measure alignment-conditioned retrieval and exclude unknown token occurrences from the top-one denominator.

During evaluation, the CTC readout supplies greedy character counts and temporal segmentation. Qwen's continuous-audio arm receives projected acoustic vectors, with no discrete candidate tokens in that arm. A separate copy control explicitly gives Qwen the recognized CTC text. The swapped-audio control supplies an unrelated same-domain recording with the same number of input slots. Test reference text enters only metric computation or an explicitly labeled teacher-forced probe.

Run `python -m media_library.gemma_audio_spans FEATURES CTC SPANS` in the Torch environment. Run `python -m media_library.gemma_qwen_aligned SPANS BRIDGE` in the MLX environment, then `python -m media_library.gemma_qwen_aligned SPANS FULL --from-training BRIDGE --full` for a full held-out comparison. The contrast-supervised continuation is `python -m media_library.gemma_qwen_grounded SPANS BRIDGE GROUNDED`.

[Token-alignment training](../artifacts/gemma-qwen-audio/subword-aligned-1/training.json) · [Full evaluation before LoRA continuation](../artifacts/gemma-qwen-audio/subword-evaluation-full-1/scores.json)

### Contrast-supervised Qwen continuation and raw-WAV replay

The frozen span bridge feeds continuous embeddings to Qwen. Rank-eight Q and V LoRAs in its last four attention layers were then trained for 96 updates. Alternate updates also penalized failure to prefer the correct audio over a length-matched wrong recording paired with the same expected text. The best validation matched-audio loss came at step 72. This compares the frozen decoder with continued training that includes ordinary transcript supervision and contrastive loss. It does not isolate the standalone effect of the contrast term.

| Held-out transcription | LJ Speech errors / 132 | External human errors / 406 | Stock errors / 96 |
|---|---:|---:|---:|
| Acoustic head alone | 56 | 166 | 52 |
| Untuned Qwen with aligned continuous audio | 86 | 167 | 25 |
| Tuned Qwen with aligned continuous audio | 33 | 128 | 25 |
| Tuned Qwen with another recording | 135 | 133 | 24 |
| Tuned Qwen explicitly given the acoustic head's text | 33 | 125 | 52 |

For the external human phrase templates, a more specific measure checks the noun immediately before “above.” Tuned Qwen recovered the intended noun in 32 of 58 with the correct recording and zero with swapped audio. Matching audio also scored better than swapped audio under teacher forcing in 12 of 12 LJ Speech and 54 of 58 external human clips. Every generated transcript still missed the last word on all 24 stock-voice probes, including the apparently better carrier-level word-error score. The model's useful gains are narrow, and the sample covers only a few voices.

Use these local commands for a WAV-to-Qwen replay. The intermediate JSON contains CTC segmentation, not an expected transcript. Its decoded characters determine subword grouping, and only the projected acoustic vectors enter the continuous-input Qwen path.

```sh
r=artifacts/gemma-qwen-audio
.venv-gemma-audio/bin/python -m media_library.gemma_qwen_features input.wav /tmp/qwen-audio.npy --tap hidden --single
.venv-gemma-audio/bin/python -m media_library.gemma_audio_spans /tmp/qwen-audio.npy "$r/diversity-warm-human-1407" /tmp/qwen-audio-spans.json --single
.venv-executable/bin/python -m media_library.gemma_qwen_grounded /tmp/qwen-audio-spans.json "$r/subword-aligned-1" "$r/subword-grounded-1" --predict
```

[Grounded transcript scores](../artifacts/gemma-qwen-audio/subword-grounded-1/scores.json) · [Specific word outcomes](../artifacts/gemma-qwen-audio/subword-grounded-1/focus-scores.json) · [Held swapped-audio probe](../artifacts/gemma-qwen-audio/subword-grounding-probe-1/audio-probe.json)

This archive includes source and aggregate scores. Base weights are obtained from their pinned upstream repositories. Derived adapters, shared caches, individual speech and raw transcripts are kept in the local workspace.
