# Did variable-width audio practice transfer to visual programs?

Each adapter trained on six audio controller targets. The comparison redistributed the same sixteen data bits across four symbols while matching training tokens, model, updates, training seed and source exposure. Training used controller code and textual audio requests. At visual test time the unaided model generated its own controller for a new codebook and an externally provided renderer.

| Visual tasks with no example | Frozen | Fixed-width 7101 | Mixed-width 7101 | Fixed-width 7102 | Mixed-width 7102 |
|---|---:|---:|---:|---:|---:|
| Fresh fixed-width (4) | 0 | 1 | 1 | 1 | 1 |
| Fresh variable-width (4) | 0 | 0 | 0 | 0 | 2 |
| Earlier fixed-width (4) | 2 | 2 | 1 | 2 | 1 |
| Earlier variable-width (4) | 0 | 0 | 0 | 0 | 1 |

Seed 7102 solved two fresh variable-width tasks after mixed-width training. Neither the base nor either fixed-width adapter solved either task. Seed 7101 showed no corresponding gain. The two fresh gains were 222000 and 222001. Both rendered all six registered messages with exactly the expected pixels, frame timestamps and completion text. On the earlier visual cohort, both mixed-width seeds lost one fixed-width task. With an audio source example visible, both mixed-width and both fixed-width adapters solved the same five earlier tasks. Thus the fresh gain supports transfer from practice writing audio controllers to visual controllers in one training run. Its reproducibility across training seeds remains limited.

The four fresh variable-width codebooks each contain fifteen total bits. All modified training codebooks contain sixteen. A diagnostic adds a trailing zero to one short word per test codebook to match the training shape while preserving incoming state for subsequent symbols. Independent reference runs passed all 24 messages. In each pair, the added pulse and gap accounted exactly for the extra frames and elapsed time. The neural comparison is queued separately. The audio counterparts of the original eight fresh visual tasks use the same codebooks and messages; their results are still pending.

[Full paired scores and token costs](comparison.json) · [Exact frame comparisons](fresh-visual/mixed-7102-reference-frames.json) · [Sixteen-bit control calibration](width-count-control/calibration.json)

Both newly accepted variable-width executables passed all 35 additional messages apiece. The probes used every ordered symbol pair from both possible starting states and four repeated-symbol tests at the registered length bound, excluding one overlap per task with the original test. [All additional decoder verdicts](fresh-visual/variable-gains-7102/results.json)
