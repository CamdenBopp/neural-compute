# Does predicting an instruction’s effect help find a program?

At 256 native operations per task, adding a learned estimate of each candidate instruction’s numerical effect to the imitation ranking raised whole-program success from 23 to 31 of 174 held-out presentations. All three seeds improved. At 64 operations the same intervention reduced successes from 12 to 10. The existing fixed frequency prior remains substantially stronger on this split.

| Search order | 64 calls | 256 calls | 256-call successes by seed |
|---|---:|---:|---|
| Imitation | 12 | 23 | 7, 8, 8 |
| Imitation plus predicted effects | 10 | 31 | 9, 12, 10 |
| Direct residual ordering of executed states | 14 | 17 | 5, 5, 7 |

Each comparison uses the same 58 task templates for each of three seeds. The two learned arms solved 20 presentations in common at 256 calls. The mixture gained 11 and lost three. These are paired descriptive results over repeated templates. Historical frequency guidance solved 69/174 and the historical recurrent prior solved 49/174 on the same benchmark. [Frequency baseline](PRIOR_ATTRIBUTION_RESULTS.md) · [Recurrent baseline](GUIDED_SEARCH_RESULTS.md)

The same fitted network serves both learned conditions. One readout scores imitation of the demonstrated instruction. The other predicts the output of that instruction from its operation and input values at each coordinate, trained only on demonstrated executions. The mixture favors candidates whose predicted values are close to the requested final values. Search executes candidates using exact native arithmetic and stops on the first support match. Each candidate program that passed was checked on 512 independent query points. The audit reproduced the archived residual baseline at both budgets and independently replayed every returned program. [Protocol](../artifacts/phase2/effect_guidance/pilot-1/PROTOCOL.md) · [Audit and seed results](../artifacts/phase2/effect_guidance/pilot-1/audit.json)

The mixture used 43,282 additional candidate-effect predictions across the 174 searches. Native calls were capped equally; total computation differed. The residual arm ranks previously executed states, while the mixture can score candidates before spending native calls. The fixed temperatures and mixture weight were unoptimized. A mixture can also change exploration simply by flattening or reordering scores. An entropy-matched randomized ranking control and comparison against frequency guidance with identical lookahead would help isolate what the effect predictions contribute. These findings cover three-instruction numerical search with software stopping. Cross-modal transfer and weight-level acquisition of reusable routines remain open.

## Does the score belong to the right instruction?

We froze the three fitted networks and independently permuted the candidate-effect probabilities at each program prefix. Every permutation retains the distribution of these probabilities at a common state. The base prior stayed attached to its original actions. Search can then visit different states, and the entropy of the combined scores can change. The aligned imitation arm exactly reproduced all archived pilot budget snapshots. An independent arithmetic audit checked every returned program across 1,740 searches. [Protocol](../artifacts/phase2/effect_guidance/permutations-1/PROTOCOL.md) · [Replay totals and paired wins/losses](../artifacts/phase2/effect_guidance/permutations-1/audit.json)

| Base prior and budget | Correct assignment, out of 174 | Four shuffled assignments | Difference from shuffle mean |
|---|---:|---|---:|
| Imitation, 64 calls | 10 | 8, 10, 8, 10 | +1 |
| Imitation, 256 calls | 31 | 24, 29, 23, 24 | +6 |
| Frequency, 64 calls | 10 | 9, 10, 8, 11 | +0.5 |
| Frequency, 256 calls | 53 | 37, 40, 37, 40 | +14.5 |

At the larger budget, correctly assigning predicted effects beat every shuffled replicate for both priors. Adding the aligned effects to frequency guidance nevertheless reduced its standalone score from 69 to 53. This comparison identifies information in the assignment and a cost to this fixed mixture. Four shuffle keys are sensitivity checks on a repeated task set. They do not supply four new test sets or a population-level significance result.

We also inspected the distance heuristic directly. On each correct prefix we executed every candidate operation exactly and measured its mean squared distance from the final goal over the support points. The reference first step tied for closest or ranked first on only 31/174 presentations. It was farther from the goal than **both** original inputs on 47/174. Interior steps ranked first or tied on 39/156, and final steps on all 174/174. This retrospective diagnostic uses privileged reference programs. Other valid decompositions may exist. The pattern explains why final-output distance can guide a finishing step while penalizing earlier reference steps, even with perfect arithmetic. It motivates comparing a learned estimate of whether the goal is reachable in the remaining steps with the same fixed frequency baseline. [Distance diagnostic and counts](../artifacts/phase2/effect_guidance/permutations-1/exact-distance.json)
