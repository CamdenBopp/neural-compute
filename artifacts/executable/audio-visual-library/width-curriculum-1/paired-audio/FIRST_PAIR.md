# The same codebook presented as sound or light

| First-attempt model | Audio tasks | Visual tasks | Audio programs passing after direct visual relink |
|---|---:|---:|---:|
| Frozen base | 1/8 | 0/8 | 1/1 |
| Fixed-width audio adapter, seed 7101 | 5/8 | 1/8 | 5/5 |

The frozen model passed audio task 222012 alone. Training added audio tasks 221000, 221001, 221002 and 222001. Its visual generation passed 221002. Audio and visual prompts differ in the renderer sentence; codebook, system prompt, messages and timings agree. The trained-minus-base gain is four audio tasks and one visual task on the same eight specifications.

For every accepted audio program, we retained the generated C exactly and selected the visual device at link time. The resulting output matched every reference PNG, timestamp and completion marker across 30/30 trained-program messages and 6/6 base-program messages. Thus four trained audio controllers did compute the visual answer under direct reuse, even though asking the same model for a visual implementation yielded a failed proposal on each. This software intervention leaves the original visual scores intact.

A separate decoder operating on exported 16-bit WAV files used millisecond activity blocks and positive zero crossings to identify carriers. It recovered every reference message (48/48). Its message-match result agreed with the official strict verifier on all 16 WAV files emitted by the frozen model and all 32 emitted by the trained one. Missing/uncompiled programs supplied no WAV.

[Audio-to-display relinks](relink-visual/fixed-7101/results.json) · [Independent integer-WAV checks](fixed-7101-wav-check.json) · [Matched prompt protocol](PROTOCOL.md)

## Second fixed-width training seed

The second fixed-width adapter solved the same five audio tasks and the same one visual task. Seven of the eight audio source files were byte-identical across seeds. The eighth, a rejected program for task 222007, differed by one space before a comment. Thus the second run reproduced the first run's behavior on these tasks. The two runs produced the same five distinct successful audio solutions. Directly relinking the second seed's five audio controllers to the visual device also matched 30/30 reference outputs. Independent WAV decoding agreed with every available verdict (32/32). [Source comparison](fixed-source-agreement.json) · [Second-seed relink](relink-visual/fixed-7102/results.json)

Both trained runs' five accepted audio controllers also passed all thirty extra messages per run. Each task received two sequences exercising every symbol from both incoming states plus four maximum-length repetitions. The one accepted frozen controller passed six of six. These are repeat executions of five shared trained solutions. [Seed 7101 stress checks](extra-messages/fixed-7101/results.json) · [Seed 7102 stress checks](extra-messages/fixed-7102/results.json)
