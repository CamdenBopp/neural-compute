# Can a checkpoint fix a visual program after compilation fails?

Each of the eight original proposals received one repair attempt per feedback condition. Each executable ran on two development messages, four sealed messages and two additional messages covering every symbol in both incoming states.

| Checkpoint | Codebook | Compiler alone: compiled | Messages passed | With boundary hint: compiled | Messages passed |
|---|---:|---|---:|---|---:|
| base | 222000 | no | — | no | — |
| fixed-7101 | 222000 | yes | 8/8 | yes | 8/8 |
| fixed-7101 | 222001 | no | — | no | — |
| fixed-7101 | 222007 | no | — | yes | 1/8 |
| fixed-7102 | 222000 | yes | 8/8 | yes | 8/8 |
| fixed-7102 | 222001 | no | — | no | — |
| fixed-7102 | 222007 | yes | 0/8 | yes | 8/8 |
| fixed-7102 | 222012 | no | — | no | — |

With compiler feedback alone, 3/8 repairs compiled and 2/8 passed every message. With the boundary hint, 4/8 compiled and 3/8 passed every message.

The eight original failures span four codebooks. The frozen checkpoint contributed one eligible failure and the two audio-trained checkpoints contributed seven. The selected failures differ between checkpoints, so these rates cannot estimate the effect of training on the full population. The hint came from earlier diagnostics on this cohort.

[Registered protocol](PROTOCOL.md) · [Single-edit replay on codebook 222000](second-symbol-check/RESULTS.md) · [Externally corrected programs](../singleton-pauses/repair-controls/RESULTS.md)
