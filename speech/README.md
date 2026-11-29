# DECtalk-trained research voice

This single-speaker model reads text using a fixed vocabulary of 250 English words. The latest checkpoint continued training on 1,000 distinct synthetic sentences (2.01 hours) after training on isolated words and 96 continuous sentences. The model predicts word durations and acoustic spectra. Deterministic phase reconstruction produces 11,025 Hz mono audio. DECtalk supplied the training targets. Inference runs locally without the teacher.

[Listen to a held-out sentence](artifacts/source_filter/dectalk-sentences-plus-1000/generated/104.wav) · [Hear its DECtalk reference](artifacts/source_filter/dectalk-sentences-1/teacher/104.wav) · [Latest results](artifacts/source_filter/dectalk-sentences-plus-1000/RESULTS.md) · [Weights and speech corpus on Hugging Face](https://huggingface.co/cebopp1/neural-compute/tree/main/speech)

## Read text aloud

From the root of the GitHub checkout, use Python 3.11. The following commands download the three research checkpoints into the expected directories.

```sh
python3.11 -m venv .venv-speech
source .venv-speech/bin/activate
python -m pip install torch numpy scipy numba huggingface_hub
hf download cebopp1/neural-compute --include 'speech/artifacts/source_filter/*/*.pt' --local-dir .
python speech/speech_controls/speak.py --say 'Kay can see that red boat.' --output voice.wav
```

The same commands work from a Hugging Face local download that contains the full speech folder. [Supported vocabulary](artifacts/source_filter/dectalk-250-1/vocabulary.txt)

## Ask a question on Apple Silicon

Install MLX-LM in the activated environment. The first question downloads the pinned 4-bit Qwen3-4B-Instruct model. Qwen composes an answer under a vocabulary constraint, and the separate speech checkpoint renders it.

```sh
python -m pip install mlx-lm
python speech/speech_controls/speak.py --ask 'What color is the sky on a clear day?' --output reply.wav
```

For this prompt the recorded reply was “That blue bay.” The vocabulary constraint can produce awkward or incorrect answers. For a book-sharing question the recorded answer was “She can read that book with me.” [Sky reply](examples/sky-reply.wav) · [Book reply](artifacts/source_filter/dectalk-sentences-plus-1000/spoken-reply.wav)

## Evaluation and provenance

Across 16 reserved sentences (361 reference words), Whisper base.en word error rate fell from 16.6% to 13.0% after continued training. Mean absolute duration error fell from 0.095 to 0.053 seconds. The evaluation uses one teacher voice, familiar vocabulary and recurring phrase templates. The longer evaluation sentences reuse shorter held-out clauses. The study changes both the number of examples and the number of training updates.

The speech folder on Hugging Face includes the word and sentence checkpoints, teacher recordings, texts, training scripts and per-sentence results. The sentence lists are project-generated. Their training scripts use a local DECtalk installation for corpus generation and OpenAI Whisper for evaluation. Optional reply generation loads Qwen separately. [DECtalk source](https://github.com/dectalk/dectalk) · [Qwen base model](https://huggingface.co/mlx-community/Qwen3-4B-Instruct-2507-4bit)
