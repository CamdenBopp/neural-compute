# Frozen controller guidance versus native search

Status: all twelve actors complete and independently replay-audited. No new training or checkpoint selection.

The [registered protocol](../artifacts/phase2/guided_search/frozen-1/plan.json) tests whether the original H1 controller's operation and register probabilities help bounded program search. This separates useful learned guidance from the earlier failure of greedy closed-loop execution. The models, four native operations, free-register task families, and coordinate seed rule are unchanged from H1. Three recurrent and three matched-capacity state-only checkpoints remain frozen.

Each coordinate seed has uniform breadth-first and support-residual search controls. Neural search uses cumulative conditional append probabilities, with both operand orders merged for commutative operations. All methods have the complete three-operation free-register grammar and nested budgets of 64 and 256 new native primitive evaluations. Every generated child is charged, including candidates never selected for expansion. Reused ancestor values are cached equally. The neural serial-versus-batched probability check must pass before neural evaluation begins.

Software stops at the first program matching all 16 support examples within maximum absolute error 1e-7. It then evaluates that program once on 512 independent query coordinates at tolerance 1e-5; query failure cannot trigger more search. Exhaustion produces no accepted program. The search never receives target instructions or query outputs. Both original input registers are available at zero primitive cost. No beam pruning is used.

This is explicitly a supplied search and stopping algorithm. STOP and UNDO probability mass is discarded when conditioning on append operations. Successful search would not establish learned stopping, repair, autonomous planning, or acquisition of new primitives. Operation budgets match; neural encodes, ordering work and elapsed time do not. The four- and six-operation targets can exceed the three-operation grammar. The original balanced-task semantic-shortcut strata remain present and will be reported separately.

## Native controls

All six native actor/coordinate-seed combinations completed, totaling 1,284 task cases and two nested budget observations per case. The [validation receipt](../artifacts/phase2/guided_search/frozen-1/native-validation.json) preserves each actor's counts. At 256 native calls, uniform search solves 18/174 held-out combination cases and 6/42 balanced cases across coordinate seeds; residual ordering solves 17/174 and 3/42. These finite-budget controls show that residual ordering is not uniformly better. Neither solves the long targets at these budgets. These are baseline results, not evidence that the frozen neural prior improves search.

Seven native and protocol tests passed before registration: complete grammar enumeration, strict primitive-call accounting, independent query use, first-match stopping, commutative probability merging, historical coordinates, completed-actor reuse and preservation of partial failures. All 703 archived baseline files and the completed literature review hash were verified after native evaluation. No external implementation was incorporated.

A separate [read-only replay audit](../artifacts/phase2/guided_search/frozen-1/native-replay-audit.json) subsequently recomputed all 286,627 native candidate results using independently written NumPy arithmetic. Candidate histories, legal register references, unique programs, both budget snapshots, first-match stopping and every selected query metric agree. This checks the saved observations; it does not expand the grammar or provide the controller with target programs.

## Completed frozen-prior comparison

All 2,568 task cases are complete. The neural serial-versus-batched probability check passed for both architectures, with maximum differences below 6.4e-8. The actual Morse driver exited before any neural checkpoint was loaded. No new weights, task families or thresholds were introduced.

Counts below sum the three coordinate/training seeds. The same target structures recur across seeds, so these are case counts, not independent algorithm discoveries. The two budgets share search prefixes.

| Search order | Familiar / 330, 64 calls | Familiar / 330, 256 calls | Held combinations / 174, 64 calls | Held combinations / 174, 256 calls | Balanced / 42, 256 calls |
|---|---:|---:|---:|---:|---:|
| Breadth-first | 33 | 84 | 3 | 18 | 6 |
| Support residual | 65 | 129 | 14 | 17 | 3 |
| Frozen recurrent prior | 161 | 290 | 14 | 49 | 12 |
| Frozen state-only prior | 138 | 281 | 12 | 45 | 12 |

The recurrent held-combination counts at 256 calls are 14, 16 and 19 out of 58; state-only counts are 14, 16 and 15. Both exceed their coordinate-matched native controls in all three seeds at that budget. At 64 calls this advantage is absent or inconsistent relative to residual ordering. None of the four search policies solves any four- or six-operation target at either budget; many exceed the supplied grammar.

**The balanced-graph limit is substantive:** both neural priors solve 0/27 cases without a known bounded training-grammar shortcut. Their 12/42 overall balanced successes all lie in the other 15 cases. Breadth-first also solves 0/27; residual search solves 1/27. The neural result does not establish new independent-branch planning.

This is a positive result for using frozen controller probabilities to order supplied search on some held-out operation combinations. The original greedy H1 failures remain unchanged. It does not establish autonomous reasoning, learned repair, useful recurrence over the state-only model, or better wall-time efficiency. Search-only elapsed totals across all 642 cases per method are about 2.0 s breadth-first, 1.9 s residual, 16.9 s recurrent and 17.1 s state-only on this run. Those descriptive timings exclude model loading and independent query evaluation; neural evaluation occurred after the language-model run, whereas native controls ran during it. This is not a matched-throughput benchmark. Primitive-call budgets alone omit neural inference cost.

The [full replay audit](../artifacts/phase2/guided_search/frozen-1/full-replay-audit.json) independently recomputes every candidate's numerical output, budget snapshots, stopping decision and selected query metrics for all twelve actors. The [descriptive analysis](../artifacts/phase2/guided_search/frozen-1/descriptive-analysis.json) preserves shortcut strata, native-call and encode counts. The [complete comparison](../artifacts/phase2/guided_search/frozen-1/comparison.json) records every seed and family.

The subsequent [completed attribution controls](PRIOR_ATTRIBUTION_RESULTS.md) narrow this positive result: trained recurrence exceeds random recurrence (49 versus 22 held-combination successes at 256 calls), but a fixed training-only instruction-frequency prior solves 69/174 without observing task values. Thus the improvement over breadth-first search does not establish a learned prior superior to simple training statistics. No original scores are changed. Direct task-conditioning controls remain open, and a separate planning/subgoal intervention is still needed for the no-shortcut balanced family.

The source archive, frozen checkpoint checksums, per-candidate traces, per-task outputs and original historical sources are retained under [frozen-1](../artifacts/phase2/guided_search/frozen-1). Partial actor directories stop for inspection instead of being silently rerun. The first queue launcher failed at import because resolving the virtual-environment Python symlink bypassed its packages; its receipt/log are preserved. The corrected launcher used the virtual-environment path and did not resample any study case.
