# Single-symbol errors and one-attempt repair

Every controller from the previous prospective cohort was executed on all four individual symbols and sixteen ordered pairs. Observations come from rendered frame colors and timestamps. The trace decoder inverted the differential encoding across the entire observed message and checked pulse lengths, gap classes, continuity, and word boundaries. Programs stayed frozen.

| Original condition | Codebook seed | Requested → emitted singleton words that differed | Pairs consistent with singletons |
|---|---:|---|---:|
| direct | 92002 | C: 000 → 0000, D: 011 → 0110 | 16/16 |
| note | 92002 | C: 000 → 0000, D: 011 → 0110 | 16/16 |
| note | 92009 | A: 00010 → 0001 | 16/16 |

| Repair condition | First-attempt verified programs | Additional message checks on accepted programs |
|---|---:|---:|
| control | 0/3 | 0/0 |
| feedback | 1/3 | 5/5 |

Both repair arms saw the prior request, the prior answer, a development failure notification and the same request to check symbol encoding. The feedback arm additionally saw four observed singleton outputs. The model received no pair results, corrected code or sealed results. Selection was retrospective. The three failed programs span only two codebooks, and the follow-up reused the old acceptance suite. The extra checks evaluate new messages drawn only for accepted repairs. This comparison can locate a failure and test corrective prompting, but does not establish weight-level learning or general repair ability.

[All 240 trace records](../symbol-traces-1/audit.json) · [Repair protocol](PROTOCOL.md) · [Compiled-program verdicts](results.json)
