# Matched audio and visual controller generation

The only prompt difference was the device description. All eight tasks used the same codebooks, timings and input messages in the two media. Each program was generated without a source example or a repair.

| Model | Audio | Visual | Both | Audio only | Visual only | Additional audio checks on accepted programs |
|---|---:|---:|---:|---:|---:|---:|
| base | 1/8 | 0/8 | 0 | 1 | 0 | 6/6 |
| fixed-7101 | 5/8 | 1/8 | 1 | 4 | 0 | 30/30 |
| fixed-7102 | 5/8 | 1/8 | 1 | 4 | 0 | 30/30 |
| mixed-7101 | 5/8 | 1/8 | 1 | 4 | 0 | 30/30 |
| mixed-7102 | 5/8 | 3/8 | 2 | 3 | 1 | 30/30 |

Each extra set included two messages that individually cover all symbols from both incoming states and four repeated-symbol messages at the registered length bound. Compiled failures were also probed and retained. Training seeds share the same eight task specifications.

[Per-task comparison and gain differences](comparison.json) · [Protocol](PROTOCOL.md) · [Direct relink experiment](FIRST_PAIR.md)
