# Standalone pronunciation repair

The standalone sentence voice recovered words from controlled, audible substitutions and a small subset of spontaneous generation errors. The trial pairs a phonetic error localizer with generated speech donors and scores the edited words with two independent open recognizers.

## Results

| Test | Cases | Independently verified outcome |
|---|---:|---|
| Connected stock alternate, localization | 48 | Correct phone position on 19; exact replacement on 13 |
| Generated audible substitution, same-context donor | 85 | 68 intended words recovered |
| Generated audible substitution, different-sentence donor | 85 | 59 intended words recovered |
| Spontaneous familiar-word error, ranked whole-word donor | 24 | 5 recovered |
| Spontaneous familiar-word error, accept only after rescoring the edit | 24 | 1 recovered |
| Spontaneous sparse-word error | 24 | 0 recovered |
| Correct control, ranked whole-word donor | 24 | 4 regressions |
| Correct control, accept only after rescoring the edit | 24 | 0 regressions |

In the controlled generated trial, the initial checkpoint uses familiar words and three familiar voices. Both recognizers had to decode the intended word in the clean clip and the alternate in the planted clip at the known target position. Neither qualified pair achieved jointly exact complete sentences. In the spontaneous trial, the benchmark supplies the suspected word position. The local phone-only route recovered zero spontaneous errors. These results measure individual words in selected contexts.

The older phone renderer produced zero repairs accepted by both open recognizers. Its paired phonetic score nevertheless favored the intended word in 56 of 112 gated repairs, up from 52 on the planted input. This gap motivates tracking the open recognition results and phonetic proxy separately.

## Verify the results

The bundle contains experiment source, aggregate metrics, deterministic replay receipts, and case-level joint recognition decisions. No additional packages are needed for the numeric audit.

```sh
python3 audit_repair_scores.py
shasum -a 256 -c SHA256SUMS
```

## Rerun the audio experiments

Audio reruns require the original local standalone checkpoint and collected voice and evaluation archives. The distributable bundle contains source and evidence only. Set up Python 3.11 with NumPy, SciPy, PyTorch, TorchAudio, Whisper and the eSpeak command for planning and standalone rendering. For phonetic scoring use the pinned wav2vec2 checkpoint identified in the source and a compatible Transformers environment. The legacy generated phone test uses MLX. Place this source alongside the local archives so the modules resolve the paths listed in their constants.

On the project workspace, the relevant commands were:

```sh
localization=artifacts/resonance/phone-localization-1
for stage in capture words; do python3.11 -m resonance_lab.phone_localization "$stage" "$localization"; done
.venv-phoneme-clean/bin/python -m resonance_lab.phone_localization prepare "$localization"
python3.11 -m resonance_lab.phone_localization connected "$localization"
for stage in grade grade-connected; do .venv-phoneme-clean/bin/python -m resonance_lab.phone_localization "$stage" "$localization"; done
for stage in open-grade summarize; do python3.11 -m resonance_lab.phone_localization "$stage" "$localization"; done

medial=artifacts/resonance/standalone-medial-repair-1
for stage in plan render; do python3.11 -m resonance_lab.standalone_medial_repair "$stage" "$medial"; done
.venv-phoneme-clean/bin/python -m resonance_lab.standalone_medial_repair locate "$medial"
for stage in repair cross whisper grapheme whisper-repair grapheme-repair whisper-cross grapheme-cross summarize; do
  python3.11 -m resonance_lab.standalone_medial_repair "$stage" "$medial"
done

spontaneous=artifacts/resonance/spontaneous-word-repair-1
for stage in plan prepare; do python3.11 -m resonance_lab.spontaneous_word_repair "$stage" "$spontaneous"; done
.venv-phoneme-clean/bin/python -m resonance_lab.spontaneous_word_repair screen "$spontaneous"
python3.11 -m resonance_lab.spontaneous_word_repair render "$spontaneous"
.venv-phoneme-clean/bin/python -m resonance_lab.spontaneous_word_repair verify-edits "$spontaneous"
for stage in whisper grapheme summarize; do python3.11 -m resonance_lab.spontaneous_word_repair "$stage" "$spontaneous"; done
```

The phonetic gate sees the requested text and generated waveform. For spontaneous repairs it ranks three generated donors, then can recheck the edited waveform before accepting. Independent transcripts select and score the evaluation cohort offline. Audio outside each selected patch is sample-identical. All waveform entries in the recorded regeneration checks reproduced byte for byte.
