# Timing feedback can help or harm a repair

We compared all six model-written corrections with the three original programs on the same messages. Two parents share one codebook. Lower edit counts mean fewer changes to signal identity, segment duration or sequence length are needed to recover the requested signal. The two development messages and six fresh messages differ in length, so compare within each column.

| Parent request | Candidate | Development edits | Fresh edits | Fresh messages passing |
|---|---|---:|---:|---:|
| direct 92002 | parent | 40 | 58 | 0/6 |
| direct 92002 | control | 40 | 58 | 0/6 |
| direct 92002 | feedback | 107 | 142 | 0/6 |
| note 92002 | parent | 40 | 58 | 0/6 |
| note 92002 | control | 40 | 58 | 0/6 |
| note 92002 | feedback | 40 | 58 | 0/6 |
| note 92009 | parent | 20 | 52 | 0/6 |
| note 92009 | control | 20 | 52 | 0/6 |
| note 92009 | feedback | 0 | 0 | 6/6 |

All three generic repair prompts left the measured error counts unchanged. With feedback showing the four emitted singleton words, one repair removed all errors, one left the counts unchanged, and one made errors worse. The direction on the development messages agreed with the fresh messages in all six comparisons. Whole-message accuracy hid the regression from 58 to 142 segment edits: both programs passed zero fresh messages. No failed repair reduced errors in this cohort. These examples support tracking partial progress and regressions; they do not show that optimizing segment distance produces better repairs.

A separate implementation check reproduced 104 prior audio edit counts and obtained identical distances for 114 paired PCM/framebuffer executions, including four pairs with errors. Strict verification also checks execution and the completion marker. [All outcomes](results.json) · [Metric audit](metric-audit.json) · [Prospective replay protocol](PROTOCOL.md)

## Distance alone misses incomplete programs

We separately changed one verified audio controller in three ways. The unmodified controller passed all eleven messages. Selecting the same carrier for every bit caused 290 edits across 1,128 expected segments; using only short gaps caused 141 edits. Both programs failed all eleven messages. Omitting the completion call produced zero segment edits yet also failed all eleven. Its WAV files and float PCM matched the original byte for byte. This demonstrates why a distance-based training signal and the strict execution/output contract must be tracked separately. [All controlled outcomes](degenerate-controls/results.json)

## What actually differs in the visual output?

We decoded the saved development frames of 32 unaided visual proposals from the renderer-description comparison (eight tasks × two training seeds × two training descriptions). Five proposals produced no development verification file. Among the remaining proposals, 36 message executions failed strict verification. These executions reuse eleven distinct task/message pairs, so the counts describe the failure modes in this cohort.

| Observable difference on a failed message | Executions |
|---|---:|
| Correct pulse identities and count, wrong timing | 24 |
| Different segment count | 10 |
| Final frame failed the black-frame requirement | 2 |

In all 24 timing-only failures, every pulse had the requested duration within the existing 2.1 ms tolerance. Sixteen missed only pauses between symbols, two missed only pauses within a symbol, and six missed both. We did not positionally align traces with different segment counts. Additional identity errors may coexist in those ten executions.

As a control, the same classifier correctly identified carrier-only and pause-only changes on all eleven audio inputs for each mutation. Omitting the completion call still left a matching physical signal on all eleven, demonstrating why the strict execution verdict is scored separately. [Per-message diagnostic](error-classes.json) · [Reproduce from saved outputs](classify_errors.py)

Across those 24 timing-only failures, 205 of 207 wrongly timed pauses matched the other duration allowed by the specification. In other words, nearly every incorrect pause used the requested short duration in a long position, or vice versa. The repeated messages and seeds also repeat individual gap errors, so 207 is an event count, not a sample of independent programs.
