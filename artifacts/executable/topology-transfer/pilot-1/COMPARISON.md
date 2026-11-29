# Complete word-length comparison

Complete registered cohort, descriptive post-hoc cost/failure/source audit. No new inference, compilation, execution, scoring, selection or publication. Four task configurations, not160 independent algorithms. Modeled intervention pairs share training data/base model. No p-values or population-rate claim.

## Visual

| Policy | Explicit three | Neutral three | Neutral four | Neutral variable |
|---|---:|---:|---:|---:|
| base | 0/4 | 0/4 | 1/4 | 0/4 |
| single-7101 | 0/4 | 0/4 | 0/4 | 3/4 |
| single-7102 | 1/4 | 1/4 | 1/4 | 4/4 |
| aligned-7101 | 4/4 | 4/4 | 3/4 | 4/4 |
| aligned-7102 | 4/4 | 4/4 | 3/4 | 4/4 |

## Audio

| Policy | Explicit three | Neutral three | Neutral four | Neutral variable |
|---|---:|---:|---:|---:|
| base | 0/4 | 0/4 | 1/4 | 0/4 |
| single-7101 | 1/4 | 0/4 | 1/4 | 1/4 |
| single-7102 | 0/4 | 0/4 | 2/4 | 4/4 |
| aligned-7101 | 4/4 | 4/4 | 3/4 | 4/4 |
| aligned-7102 | 4/4 | 3/4 | 3/4 | 4/4 |

## Proposal and compilation costs

| Policy | Accepted /32 | Capped /32 | Compiled /32 | Generated tokens |
|---|---:|---:|---:|---:|
| base | 2 | 3 | 17 | 28694 |
| single-7101 | 6 | 19 | 12 | 74342 |
| single-7102 | 13 | 16 | 14 | 64898 |
| aligned-7101 | 30 | 0 | 32 | 9304 |
| aligned-7102 | 29 | 0 | 32 | 9365 |

Costs include emitted source versus provided backend separately. Raw/core module sizes are representations, not skill counts. Fuel covers actually executed cases; sealed cases exist only after development success, so totals have selection-dependent denominators. Generation timing is not matched and MLX peak memory is allocator telemetry, not total machine RAM. Identical controller source supports finite portability; different source does not prove different algorithms.

The historical raw initialization/profile labels are interpreted using provenance-notes.json. No old metadata was rewritten. These results do not establish autonomous vocabulary acquisition, general algorithm learning, stable retention or standalone rendering.
