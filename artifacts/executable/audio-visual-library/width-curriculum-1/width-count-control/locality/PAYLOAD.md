# Which part of the signal survived a one-symbol change?

The whole-message decoder rejected every additional message from the fixed-width audio-trained checkpoints on the revised visual tasks. To identify the error, we compared the measured colors with the expected bit sequence, ignoring the pauses between pulses. We used the known test message and codebook to check each pause only after the color sequence matched exactly. This diagnostic cannot decode an unknown message by itself.

| Revised visual task, two additional messages each | Planned executions | Produced frames | Exact bit order | Whole message decoded |
|---|---:|---:|---:|---:|
| Reference | 8 | 8 | 8 | 8 |
| Frozen model | 8 | 6 | 4 | 0 |
| Fixed-width audio training, seed 7101 | 8 | 6 | 6 | 0 |
| Fixed-width audio training, seed 7102 | 8 | 6 | 6 | 0 |

Both trained checkpoints produced the correct colors, in order, with the correct pulse durations on every executable case. Each message on protocol 222001 contained eight incorrect pauses, each on 222007 contained two, and each on 222012 contained eight. The fourth revised protocol yielded no executable for either checkpoint. Repeated observations across training seeds concern the same three protocols and six messages.

The exact-bit check was added after inspecting the failing verdicts and one generated program. This result identifies a specific failure mode on this cohort. The primary whole-program scores are unchanged.

[Diagnostic code](payload.py) · [Seed 7101 measurements](fixed-7101/payload.json) · [Seed 7102 measurements](fixed-7102/payload.json) · [Frozen measurements](base/payload.json) · [Reference measurements](reference/payload.json)
