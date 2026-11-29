# What accounts for the search-guidance gain?

Status: all nine actors are complete and independently replay-audited. The earlier [frozen-prior result](GUIDED_SEARCH_RESULTS.md) remains unchanged; these controls narrow its interpretation.

The [registered follow-up](../artifacts/phase2/guided_search/attribution-1/plan.json) adds nine actors: three coordinate seeds for a training-only frequency prior, and the same three seeds for random recurrent and random state-only networks. Each actor evaluates the unchanged 214 tasks at nested 64/256 native-call budgets, with the same three-operation grammar, 16 support coordinates, 512 query coordinates, first-support-match stopping and single query evaluation. All original trained/native results are reused, not resampled.

The fixed prior counts each append instruction in all 110 canonical training programs, conditioned only on the number of available registers. It adds one pseudocount per legal canonical operation/register assignment, then normalizes. No numerical input, desired output, target program, held-out label, residual or prior execution result influences those probabilities. This captures a simple preference for common training instructions without a neural model. Counts are registered and hashed before evaluation. It omits the original stochastic corrupted-state curriculum and is one fixed baseline, not an optimized grammar learner.

The random controls have the same 67,687-parameter recurrent/state-only architectures as H1. Initialization uses the original seed IDs in the current MLX runtime. The new initial weights are saved and hashed before evaluating any task; no optimizer runs. Historical initial weights were not saved, so seed matching does not prove byte-identical initialization across runtime versions. In particular, these are architectural/random-guidance controls, not claims to reconstruct every original training event.

This is a post-hoc attribution study prompted by observed results. No new task families, threshold selection, output-budget tuning or trained checkpoint selection occurs. Operation counts match; neural inference and elapsed time do not. Both budgets share a prefix, and seeds share target structures. The balanced-family shortcut strata are retained. Success still depends on supplied native operations, search and stopping; it does not imply learned termination or repair.

Ten native/protocol tests passed before registration. They include fixed-prior normalization and smoothing, an object that raises on every task-field access except register count, unchanged native-cost accounting, and the original search/query tests. The implementation is original project code; no external source was incorporated. Random models run sequentially within a 512 MiB MLX allocation limit, after both previous study processes exited.

## Completed comparison

All 1,926 new cases are complete, with 416,399 candidate computations independently replayed. Initial random-checkpoint hashes still match the receipts written before evaluation. The [complete results](../artifacts/phase2/guided_search/attribution-1/comparison.json), [paired descriptive analysis](../artifacts/phase2/guided_search/attribution-1/descriptive-analysis.json) and [replay audit](../artifacts/phase2/guided_search/attribution-1/full-replay-audit.json) are retained.

The table sums the three seeds. Native and trained rows are reused original observations. Target structures recur across seeds, so denominators are case counts rather than independent program discoveries.

| Prior/order | Familiar / 330, 256 calls | Held combinations / 174, 64 calls | Held combinations / 174, 256 calls | Balanced / 42, 256 calls | Balanced without known shortcut / 27, 256 calls |
|---|---:|---:|---:|---:|---:|
| Breadth-first, reused | 84 | 3 | 18 | 6 | 0 |
| Residual, reused | 129 | 14 | 17 | 3 | 1 |
| Fixed training frequency | 129 | 9 | **69** | 9 | 3 |
| Random recurrent | 100 | 8 | 22 | 9 | 3 |
| Trained recurrent, reused | **290** | 14 | 49 | 12 | 0 |
| Random state-only | 92 | 10 | 31 | 8 | 2 |
| Trained state-only, reused | 281 | 12 | 45 | 12 | 0 |

The frequency prior solves 23/58 held combinations in every coordinate seed, versus 14/58, 16/58 and 19/58 for trained recurrence. Its search preferences are identical across tasks of the same register count; coordinate replication does not make these three independent learned priors. Neither new control solves any long target. Search remains bounded to three operations.

At 256 calls, recurrence has 31 held-combination cases that its random control misses and misses four that the random control solves. Against frequency ordering, recurrence wins 31 cases and loses 51; their 18 common successes are not double-counted as novel discoveries. State-only training wins 29 and loses 15 against random initialization, but wins 27 and loses 51 against frequency ordering. No significance or general population claim follows from these related cases.

**Finding:** training improves this model's guidance over its random architectural control, particularly on familiar tasks. It does not establish a superior held-combination search prior: the simple fixed training-statistics baseline performs better at 256 calls. At 64 calls, residual ordering matches recurrent guidance and exceeds frequency ordering. Budget therefore matters. The trained model's failure on the no-shortcut balanced family also survives these controls, while non-neural/random orderings occasionally find solutions there.

These findings are consistent with a useful but restrictive training-distribution bias. They do not identify the full causal mechanism: random controls also inspect support values, and the frequency prior is only one grammar heuristic. The subsequent [completed goal-conditioning intervention](GOAL_CONDITIONING_RESULTS.md) keeps native residual/stopping values correct while scrambling only the prior's desired-output observation. Trained held-combination counts fall from 49 to 30 recurrent and 45 to 27 state-only, while random totals remain 22 and 31. This supports sensitivity to requested behavior under the stated distribution-shift caveat; it does not overturn the frequency prior's higher score. A later mixture of fixed and learned priors would need its own registered training-only selection rule; do not choose it retrospectively on these holdouts. No such mixture is claimed implemented here.

All candidate traces, selected programs, query results, random initial weights, source hashes and failures are preserved under [attribution-1](../artifacts/phase2/guided_search/attribution-1). No weights were trained, no prior checkpoint was selected or discarded, and no original result was replaced.
