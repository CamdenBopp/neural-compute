# Can six audio programs teach the model to write another?

The frozen base, each final audio adapter and the source-assisted acquisition condition share four validation tasks and their original codebooks. Only acquisition displayed the example program. The six gradient-training codebooks and source hashes are disjoint from all four validation codebooks and targets. The validation examples were available for monitoring loss; the protocol fixed the final checkpoint in advance.

| Audio codebook | Base, no example | Base, example shown | Seed 7101, no example | Seed 7102, no example |
|---|---:|---:|---:|---:|
| 102010 | Fail | Pass | Pass | Pass |
| 102011 | Fail | Pass | Pass | Pass |
| 102012 | Fail | Pass | Fail | Fail |
| 102013 | Fail | Pass | Pass | Pass |

The base passed 0/4 without an example. With the example removed, the two adapters passed 3/4 and 3/4. Each accepted program passed thirteen decoded audio messages, including two messages exercising every symbol with both incoming states. No accepted source exactly matched any of the six training programs.

The requests use the same four-bit encoding rule, source interface, renderer and prompt style as training. This is evidence that changing the weights enabled reuse within that setting. The visual comparison on eight other codebooks showed no aggregate gain. The matched fresh audio and visual study holds the computational requirements and prompt wording constant apart from the renderer sentence.

[Seed 7101 verified outputs](audio-7101/audit.json) · [Seed 7102 verified outputs](audio-7102/audit.json) · [Visual comparison](../weight-transfer/RESULTS.md) · [Fresh paired protocol](../../width-curriculum-1/paired-audio/PROTOCOL.md)
