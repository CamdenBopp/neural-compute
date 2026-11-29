# Continuing sentence training on 1,000 new recordings

The previous 96-sentence checkpoint was fine-tuned on 1,000 additional distinct DECtalk recordings. One speaker, one speaking rate, two complete passes through the aligned word instances. Half the new texts have two semicolon-separated parts. The previous evaluation sentences and their semicolon-separated parts were excluded from the added text. Familiar words, phrases and sentence templates recur across splits.

| Evaluation | Reference words | Prior word errors | New word errors | Prior WER | New WER | Prior mean duration error | New mean duration error |
|---|---:|---:|---:|---:|---:|---:|---:|
| All 16 | 361 | 60 | 47 | 16.6% | 13.0% | 0.095 s | 0.053 s |
| Eight long sentences | 240 | 39 | 33 | 16.2% | 13.8% | 0.119 s | 0.055 s |

Whisper base.en evaluated intelligibility on CPU without a text prompt. This comparison combines more data and more optimizer updates at one seed. The 16 sentences are an existing benchmark, and the eight longer texts reuse held-out clauses.

[Expanded model example](generated/104.wav) · [Previous checkpoint example](../dectalk-sentences-1/sentence-trained/104.wav) · [DECtalk reference](../dectalk-sentences-1/teacher/104.wav) · [Per-sentence transcripts](scores.json)
