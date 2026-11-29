# Training on continuous DECtalk sentences

The 250-word checkpoint supplied the acoustic weights. A new context layer used the preceding and following word, sentence position and punctuation. Training aligned isolated-word spectral templates to continuous recordings to estimate word boundaries. At inference the model predicted each word’s duration and spectrum from text and synthesized the sentence in one pass through the waveform renderer.

DECtalk read 96 training sentences and 16 reserved sentences. All words were in the original vocabulary. The sentences use a small set of phrase templates. The longer items combine clauses from within their split, so the eight longer test items share wording with the eight shorter test items. The measurements describe recombinations of familiar words and phrases.

| Test set | Speech source | Word edits / reference words | Word error rate | Mean absolute duration error |
|---|---|---:|---:|---:|
| All 16 | teacher | 36/361 | 10.0% | — |
| All 16 | word-baseline | 48/361 | 13.3% | 4.85 s |
| All 16 | sentence-trained | 60/361 | 16.6% | 0.10 s |
| Eight long sentences | teacher | 24/240 | 10.0% | — |
| Eight long sentences | word-baseline | 29/240 | 12.1% | 6.44 s |
| Eight long sentences | sentence-trained | 39/240 | 16.2% | 0.12 s |

Word error rate uses unprompted Whisper base.en and counts insertions, deletions and substitutions. Duration is compared with the trimmed teacher recording. The sentence-trained and baseline results differ in acoustic training, duration prediction and waveform assembly, so changes cannot be attributed to any one of these.

[Sentence-trained example](sentence-trained/104.wav) · [Word-model baseline](word-baseline/104.wav) · [DECtalk reference](teacher/104.wav) · [Transcripts](recognition.json) · [Texts and splits](manifest.json)
