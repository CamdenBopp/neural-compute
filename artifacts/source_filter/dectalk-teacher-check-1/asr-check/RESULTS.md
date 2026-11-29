# Independent transcription of the synthesized words

Whisper base.en transcribed twelve intended words per row (three four-word sequences). Lower edit counts are better; insertions can push the count above twelve. The order-10 and order-18 stop experiments share the same teacher audio. For whole-donor controls, the intended sequence is the desired composite, and the own-word sequence is the sequence of donors actually synthesized.

| Word set | Input | Target word edits / 12 | Own-word edits / 12 | Exact target sequences / 3 |
|---|---|---:|---:|---:|
| fricatives | teacher | 8 | 8 | 0 |
| fricatives | mix | 13 | 13 | 0 |
| fricatives | src | 336 | 334 | 0 |
| fricatives | end | 18 | 18 | 0 |
| stops10 | teacher | 7 | 7 | 0 |
| stops10 | mix | 253 | 253 | 0 |
| stops10 | src | 336 | 333 | 0 |
| stops10 | end | 15 | 15 | 0 |
| stops18 | teacher | 7 | 7 | 0 |
| stops18 | mix | 39 | 39 | 0 |
| stops18 | src | 336 | 335 | 0 |
| stops18 | end | 15 | 15 | 0 |

The recognizer received joined audio with silence between words, without target text or candidate labels. The numbers depend on this recognizer and the prespecified spelling equivalences. Several inputs elicited repeated words or letters. Acoustic template matches should therefore be reported separately from open-vocabulary transcription and human listening.

[Frozen scoring rules](PROTOCOL.md) · [All transcripts and expected words](results.json) · [Example synthesized sequence](fricatives/1/mix/input.wav) · [Matching DECtalk sequence](fricatives/1/teacher/input.wav)
