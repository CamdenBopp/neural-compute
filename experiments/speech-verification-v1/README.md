# Speech verification and repair

This release documents speech rendering experiments in Neural Compute. Its main result is a distinction between making a sentence faster, getting its words right, and making it sound continuous to a listener. Those objectives did not move together.

| Evaluation | Result |
|---|---|
| Rendering speed | On fresh clips, 12 Griffin–Lim passes took a median 16.2 ms versus 65.7 ms for 49 passes from the same acoustic predictions. Whisper errors were 118 versus 116 out of 336 words. |
| Word-level correction | Fixed spectral word anchors lowered Whisper errors from 118 to 43 out of 336. Joining the recorded words directly lowered errors to 23 and stretched the average clip from 2.34 seconds for the teacher to 4.02 seconds. |
| Continuity verifier | It rejected the isolated-word version flagged by a listener, despite little extra silence near the joins. Three of sixteen mildly filtered held-out reference clips were also rejected. |
| Fresh-sentence benchmark | The previous renderer, fixed mild settings, and automatic selector passed both tests on 1, 5 and 8 of 50 clips. The selector fell back on 14 clips. Only 1 of 25 long sentences passed with automatic selection. |
| Blind listening | Both versions of one sentence passed the objective checks but a listener heard prominent artifacts and could not follow the words. Another line was understood but sounded question-like despite being a statement. |
| Three-turn repair | A local model proposed three rounds of parameter edits. Neither line satisfied the joint gate in any round. Hand-selected phrase joins improved the scores. Later one-word edits corrected the intended “reed” pronunciation and reinforced the final /p/ in “map.” |

[Methodology, rewards, and failure analysis](METHODS.md) · [Detailed results and transcripts](evidence/word-clarity-1/fresh-50/results.json) · [Review the word-join measurements](evidence/word-clarity-1/seam-verifier.json)

## Reproduce the public results

Run from this release directory with Python 3.11. The verifier smoke test uses generated oscillators. The benchmark replay uses recorded score tables and recomputes all 50 route choices and results.

```sh
python3.11 -m venv .venv-replay
.venv-replay/bin/python -m pip install -r requirements-replay.txt
.venv-replay/bin/python public_replay.py
```

Add `--wav-dir ./procedural-fixtures` to write the generated reference, gain and channel controls, injected gaps, and restarts as WAV files. To exercise real training code on two synthetic reward groups, install `requirements-asr.txt` and add `--train-fixture`. Neither replay needs speech recordings, Apple tools or model downloads. Replaying stored scores does not regenerate speech or run the archived transcriptions.

## Rerun the benchmark with audio you can use

The package includes prompts, split assignments, carrier sentences, the vocabulary, exact thresholds, verifier source, renderer source, routing code and recorded transcripts. The full 50-sentence comparison uses the recorded-unit renderer and frozen routing rules. Its waveform path does not require the earlier MLX speech checkpoint.

Prepare 50 complete sentence recordings and 456 carrier recordings using [the prompt assignments](evidence/word-clarity-1/fresh-50/prompts.json) and [the carrier manifest](evidence/word-clarity-1/connected-word-bank/manifest.json). The audio directory should contain `references/new-01.wav` through `references/new-50.wav` and `carriers/NNN-word.wav`, with the voice IDs in the manifests. Use mono 11,025 Hz signed 16-bit PCM. Newly recorded sources give a replication on different audio rather than byte-for-byte recovery of the historical recordings. When their terms permit the planned use, macOS users can generate the inputs locally with `--capture-say` in place of `--audio-dir`.

```sh
release_dir="$(pwd)"
python3.11 -m venv .venv-asr
"$release_dir/.venv-asr/bin/python" -m pip install -r requirements-asr.txt
"$release_dir/.venv-asr/bin/python" -c 'import whisper; whisper.load_model("base.en", device="cpu"); whisper.load_model("small", device="cpu")'
"$release_dir/.venv-asr/bin/python" local_setup.py ./local-speech-run --audio-dir /path/to/authorized-audio
cd local-speech-run
export PYTHONPATH="$release_dir"
py="$release_dir/.venv-asr/bin/python"
"$py" -m media_library.unified_speech_connected_words artifacts/unified-model/word-clarity-1 extract
for stage in render guard-wav2vec2 guard-whisper route heldback summarize; do
  "$py" -m media_library.unified_speech_fresh_benchmark "$stage" --device cpu
done
```

The first TorchAudio run can fetch the wav2vec2 Base 960h checkpoint. The archived transcription experiments ran in float32 on Apple Silicon and used MPS when available. CPU transcription may differ on ambiguous utterances. The numerical and learned-mode stages, checkpoint identities and dependency versions are described in [METHODS.md](METHODS.md) and [environment.json](environment.json).

The public package contains original source, text and aggregate or per-utterance measurements. Apple system-voice recordings, audio transplants, reversible representations of those recordings, and checkpoints derived from those sessions remain local. The license supplied on the tested system restricts public sharing of system voices. [Apple’s published macOS software license, section 2F](https://www.apple.com/legal/sla/docs/macOSTahoe.pdf#page=3)

The GitHub and Hugging Face versions use the tag `speech-verification-v1`. [GitHub release](https://github.com/CamdenBopp/neural-compute/releases/tag/speech-verification-v1) · [Hugging Face package](https://huggingface.co/cebopp1/neural-compute/tree/speech-verification-v1/experiments/speech-verification-v1)
