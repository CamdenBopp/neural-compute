# Does guidance use the requested numerical behavior?

Status: all twelve actors complete and independently replay-audited. No new training.

The [attribution comparison](PRIOR_ATTRIBUTION_RESULTS.md) found trained guidance better than random guidance, but worse than fixed training-frequency ordering on the held-combination family at 256 calls. This motivates separating sensitivity to the task specification from general instruction preferences.

The [registered intervention](../artifacts/phase2/guided_search/conditioning-1/plan.json) keeps all native search values correct. Only the neural prior's view of the 16 desired support outputs is permuted. A seeded random cycle moves every index and preserves the marginal distribution. Coordinates, computed registers, instructions, action choices and public budgets stay unchanged. Derived goal/residual observation features change consistently. The same permutation is used for trained/random and recurrent/state-only counterparts, and remains fixed through every state of that task's search.

Native residual ordering, first-support-match acceptance, stopping and independent query evaluation always use the real desired outputs. A prior never receives a query output. The search remains limited to three operations and 64/256 native calls. Correct-goal outcomes are reused from the original frozen and random-control studies. The twelve actors evaluate all 214 original tasks each, with no retries, permutation selection or checkpoint selection.

Thirteen protocol tests passed before registration. A spy verifies that coordinates, registers, history, metadata and summary are unchanged, and that only the desired field and its derived observation features differ in the prior view. Native stopping still recognizes the true target. A fixed frequency prior is invariant to the intervention in the software check, as expected from its register-count-only interface. Those tests are infrastructure evidence, not neural task results.

The intervention creates out-of-distribution relationships between coordinates and requested outputs, although it preserves each task's output marginal. A decrease establishes sensitivity to that relationship under this intervention, not general planning. No decrease would not prove every possible goal feature irrelevant. Random models provide a sensitivity control; they do not eliminate every distribution-shift explanation. Persistent neural state follows the prior's counterfactual observations. The separate actual computation and verifier remain inspectable software.

Source archives, all initial/frozen checkpoint hashes, candidate histories, exact task permutations and query outcomes are retained under [conditioning-1](../artifacts/phase2/guided_search/conditioning-1). The architecture and all earlier outcomes are preserved. No external implementation or media generator was incorporated.

## Completed findings

All 2,568 new task cases are complete. The [independent replay](../artifacts/phase2/guided_search/conditioning-1/full-replay-audit.json) recomputes all 535,700 native candidate outputs, budget snapshots, first-match decisions and selected query metrics. It also reconstructs the registered permutations and checks each recorded goal difference. All cases have a nonzero scrambled-versus-correct goal difference. Registered sources and checkpoint hashes remain unchanged.

At 256 native calls, seed-summed results are:

| Frozen prior | Familiar correct / scrambled, out of 330 | Held combinations correct / scrambled, out of 174 | Balanced correct / scrambled, out of 42 |
|---|---:|---:|---:|
| Trained recurrent | 290 / 208 | **49 / 30** | 12 / 12 |
| Trained state-only | 281 / 203 | **45 / 27** | 12 / 13 |
| Random recurrent | 100 / 99 | 22 / 22 | 9 / 9 |
| Random state-only | 92 / 92 | 31 / 31 | 8 / 7 |

The correct-goal columns reuse earlier outcomes; they are not new physical trials. At 64 calls, trained held-combination totals fall from 14 to 10 recurrent and 12 to 9 state-only. Random totals are 8 to 8 and 10 to 9. No model solves a long target in either condition. Both trained architectures still solve zero of the 27 balanced cases without known training-grammar shortcuts, including under scrambling.

The paired held-combination cases at 256 calls matter: recurrence has 23 common successes, 26 correct-goal-only successes and seven scrambled-only successes. State-only has 25 common successes, 20 correct-only and two scrambled-only. Both random architectures retain the exact same successful held-combination cases, not just the same total. Thus goal scrambling is not uniformly harmful on every case, but the trained priors exhibit a larger net change than the random controls. The [descriptive analysis](../artifacts/phase2/guided_search/conditioning-1/descriptive-analysis.json) and [complete seed results](../artifacts/phase2/guided_search/conditioning-1/comparison.json) retain all pairs.

**Interpretation:** training makes guidance meaningfully sensitive to the alignment between requested outputs and coordinates under this intervention. This is stronger evidence of task conditioning than an improvement over breadth-first search alone. The distribution-shift caveat still applies, and the fixed training-frequency prior's 69/174 held-combination score remains higher than the trained priors with correct goals. Learned conditioning is useful within this controller, without yet being the best available search policy or resolving independent-branch planning. These related seeds and cases do not establish a broad population effect.

This diagnostic is complete. It motivates controlled training/planning interventions rather than another sequence of prompt changes: preserve the native/frequency controls, measure familiar and no-shortcut families together, and select any combined prior or intermediate-subgoal scheme using training-only data. No such redesign or improvement is claimed by this study.
