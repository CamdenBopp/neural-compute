# Why both trained models failed the fourth audio task

Both controllers encoded the four requested bit strings correctly. They gave each symbol's final bit the same short pause as its interior bits, then appended an extra signal pulse after the entire message. The independent decoder saw adjacent symbols merge. For example, the first symbol A in the development message ABDB ended with 23 ms of silence; the specification required 109 ms there.

Each row below was compiled and run for each checkpoint on the same thirteen nonempty messages. The unchanged diagnostic builds reproduced both failures.

| Changes to a copy of the generated program | Seed 7101 | Seed 7102 |
|---|---:|---:|
| None | 0/13 | 0/13 |
| Remove the extra trailing pulse | 0/13 | 0/13 |
| Give each symbol its specified final pause | 0/13 | 0/13 |
| Change both | 13/13 | 13/13 |

The joint correction isolated two interacting mistakes. Neither individual correction earned a single passing message, even though each removed a real defect. A binary decoder reward would give both intermediate repairs the same score as the original on these tests. Local timing feedback can distinguish them. Whether the model itself can use that feedback is a separate experiment. Both models keep their original score of 3/4 audio tasks.

[All eight builds and per-message outcomes](results.json) · [Paired feedback study](../../paired-repair/PROTOCOL.md)

A post-hoc score counted insertions, deletions and substitutions needed to turn the emitted carrier/silence segments into the expected sequence, checking both identity and duration. For each seed, the total over thirteen messages fell from 166 edits to 153 after removing the extra pulse alone, to 26 after fixing the gaps alone, and to zero after both. This measurement distinguishes intermediate progress directly from the waveform. It has only been validated on these controlled errors. [Per-message distances](partial-credit.json)
