# Does repairing the zero duration recover the controller?

We examined all eight programs rejected by the compiler for zero durations on the fresh variable-width visual tasks. Diagnostic copies received two different edits. First we changed every zero pulse or gap duration to 1 ms. Second we removed standalone zero-length pulses and gave each emitted bit the specified short pause, except for the final emitted bit of each symbol which received the specified long pause. The latter rule used the symbol branches and the two requested durations. It retained the generated data bits and state assignments.

| Origin of rejected source | Programs | Compiled after either edit | Passed all eight messages after 1 ms edit | Passed all eight after boundary edit |
|---|---:|---:|---:|---:|
| Frozen model | 1 | 1 | 0 | 0 |
| Fixed-width audio seed 7101 | 3 | 3 | 0 | 3 |
| Fixed-width audio seed 7102 | 4 | 4 | 0 | 4 |

Each program received the six original messages and two additional messages. Each extra message exercises every symbol from both incoming states. With the 1 ms repair, two trained copies passed one original message apiece; all failed both additional messages. The boundary repair passed every message for each of the seven trained copies. Those seven proposals cover four distinct tasks. The frozen program failed every message under both edits.

The audio-trained generator could produce enough of the requested computation for an externally supplied boundary rule to recover the rest in this selected cohort. The model received no credit for either edit. This diagnostic measures externally corrected behavior and does not establish that a model can discover the repair itself.

[Six original messages per diagnostic](results.json) · [Two full-state probes](stress.json) · [Source edits](run.py)
