# Does matching codeword lengths improve visual program generation?

Each revised visual protocol adds one zero bit to one symbol. The resulting pattern of lengths matches mixed-width audio training. The other three symbols and their timings are unchanged. Each program had one greedy attempt and needed to pass all six original messages.

| Checkpoint | Original protocols passed | Revised protocols passed |
|---|---:|---:|
| Frozen base | 0/4 | 0/4 |
| Fixed-width audio, seed 7101 | 0/4 | 0/4 |
| Fixed-width audio, seed 7102 | 0/4 | 0/4 |
| Mixed-width audio, seed 7101 | 0/4 | 1/4 |
| Mixed-width audio, seed 7102 | 2/4 | 1/4 |

Matching the training lengths gave one gain and one loss across the two mixed-width seeds. Each passed a different revised protocol. The four protocol pairs are shared across checkpoints. The zero suffix changes both the prompt and the required output.

On protocol 222012, seed 7101's successful revised controller also corrected the final pauses on two unchanged symbols, A and B, from 29 to 83 ms. In a retrospective software experiment we kept the generated D branch appropriate to each specification and swapped the code preceding it. The two pauses are the only differences in that preceding code. With those pauses corrected, the original program passed eight of eight messages. With its old pauses restored, the revised program passed two of eight. These two hybrid programs are software interventions and contribute no model passes.

[Protocol](PROTOCOL.md) · [All paired scores](comparison.json) · [Branch-swap executions](branch-swap/results.json) · [Independent color and timing checks](locality/PAYLOAD.md)

Both accepted revised programs matched the reference PNG bytes, timestamps and completion text on the six primary messages and two extra probes. Seed 7101 matched 750 frames using 221,646 Wasm fuel units versus 231,590 for the reference. Seed 7102 matched 672 frames using 212,337 versus 221,258. Both generated binaries were larger than their table-driven references. Fuel measures execution inside the runtime. It excludes model inference, compilation and host rendering. [Per-message measurements](frame-cost.json)

Relinking the two accepted visual controllers to the supplied audio backend preserved their C source byte for byte. For all 16 program/message pairs, the independent audio decoder recovered the intended message. All 607,360 generated PCM samples and all 16 WAV files matched the separately compiled table-driven reference exactly. The experimenter selected the audio backend. This tests reuse of the generated program across devices after selection. [Audio measurements](audio-relink/results.json) · [Example signal](audio-relink/mixed-7101/model/0/audio.wav)
