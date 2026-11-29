# Which part of the audio program did the model repair?

The original audio controller for task 102012 used short pauses at symbol boundaries and emitted an extra final pulse. The ordinary verifier reported an unrecognized codeword in the development input ABDB. The second prompt added the first differing segment: the pause after A's fourth bit measured 23 ms and should have been 109 ms. Both repairs came from the same checkpoint and its own failed source.

| Program | Messages passing | Segment edits across 13 messages |
|---|---:|---:|
| Original | 0/13 | 166 |
| Model repair using ordinary error | 0/13 | 153 |
| Model repair with the additional measured segment | 13/13 | 0 |

We compared each repair's WAV, float PCM and completion marker byte for byte with the four archived factorial corrections. On every input the ordinary repair exactly matched removal of the extra final pulse alone. The repair that received the segment measurement exactly matched both removal of the extra pulse and correct end pauses. In its generated C, the model applied the pause correction to all four symbol branches even though the feedback identified just one occurrence in A. The ordinary repair therefore made a measurable one-edit-per-message improvement despite failing all whole-message checks.

This is one case where the additional measurement changed the effect of feedback. Across seven first-seed failures, both arms repaired two tasks, one in common. [All byte comparisons and error counts](audio-7101/results.json) · [Original ABDB audio](../../audio-recall/audio-7101/valid/102012/attempt-0/development-0/audio.wav) · [Ordinary repair](audio-7101/generic/0/audio.wav) · [Repair with measured segment](audio-7101/trace/0/audio.wav)

The second training seed replicated both waveform matches across all 13 messages, including the 153 remaining edits after ordinary feedback and zero after measured feedback. The replay reused the same codebook and messages. [Second-seed replay](audio-7102/results.json)
