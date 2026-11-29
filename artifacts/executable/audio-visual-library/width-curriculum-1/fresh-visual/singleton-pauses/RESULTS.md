# What failed on the four fresh variable-width codebooks?

The base compiled 3/4 programs. Fixed-width training seed 7101 compiled 1/4 and seed 7102 compiled 0/4. All three actors scored 0/4 on strict whole-task acceptance. On these four codebooks the decline in compilability hid inside an identical pass count.

All eight rejected compilations reported the same API violation: the linked pulse operation requires a positive signal duration and a positive following gap. Six rejected programs tried to emit a separate gap by passing a zero signal duration. Two supplied a normal signal with a zero following gap. The original system/user messages explicitly specified the positivity requirement. The counts reuse the four codebooks across actors.

We then executed each available program separately for A, B, C and D. The four compiled programs yielded sixteen singleton observations. Twelve had the expected segment count and alternating pulse/gap order. Nine of those twelve were words with a width other than four; seven placed the long gap exactly at the end and two had a different pattern. None of the nine matched a simple rule that always places a long gap after the fourth pulse. Four singletons had incompatible segment counts or order and were excluded from this placement check. The 32 singleton cases belonging to rejected compilations had no observable signal. These exclusions limit what the observed gap patterns establish.

[Base observations](base/results.json) · [First trained seed](fixed-7101/results.json) · [Second trained seed](fixed-7102/results.json) · [Decoder and classification](run.py)
