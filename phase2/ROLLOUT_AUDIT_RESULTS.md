# Reconstructing the adaptive controller's failures

The [read-only audit](../artifacts/phase2/rollout_state_audit/primary-1/summary.json) reconstructs all 2,064 primary learned-STOP rollouts and 24,054 pre-action states from the completed H1 study. It uses the original task enumeration, the recorded random-seed formula and independent query coordinates. The historical environment/task source hashes must match before replay. Every final register bank, output selection, operation/UNDO count, query success and maximum query error agrees with the saved record. No model was loaded, sampled or trained.

At each visited state, the original training supervisor supplies a retrospective label: stop if a support register already matches, otherwise continue the canonical target prefix or undo a divergent append. These labels are audit-only; labels for held-out programs must never enter training or inference feedback. A disagreement does not prove a wrong algorithm, because other expressions or repair paths can be valid. Successful alternatives remain successes under the independent query metric.

## First disagreement on held-out combinations

The [complete aggregate](../artifacts/phase2/rollout_state_audit/primary-1/held-combination-summary.json) sums the original three seeds within each condition. Counts are descriptive over shared task catalogs; they do not estimate independent population rates.

| Topology | Policy | Query successes | First disagreement at step 0 | First action was STOP | First disagreement was free-operand selection |
|---|---|---:|---:|---:|---:|
| Supplied chain operands | Recurrent | 0/96 | 67/96 | 0/96 | Not applicable |
| Supplied chain operands | State-only | 1/96 | 66/96 | 1/96 | Not applicable |
| Learned free operands | Recurrent | 0/174 | 121/174 | 0/174 | 11/174 |
| Learned free operands | State-only | 0/174 | 139/174 | 0/174 | 12/174 |

Every held-combination rollout disagrees with the canonical supervisor somewhere, including the one successful alternative. Most first disagreements happen before any program operation. For the recurrent free controller, 156 first disagreements propose a primitive and 18 propose UNDO; none proposes STOP. Of the 156 primitive proposals, 11 share the supervisor's operation but differ in operands. The other first disagreements concern the action choice. This supports investigating operation planning and subgoals alongside operand and termination heads.

None of these first-disagreement states violates the existing training register-bank filters: depth at most 3, permitted producer/consumer edges, no independent branch join, and no excluded semantic fingerprint. That does **not** mean the model observations are in distribution: the desired support values for held-out compositions differ and enter the observation. Divergent self-generated register contents cannot explain the step-zero supervisor disagreements. This does not establish that those first actions were semantically wrong or rule out state-distribution effects later. On-policy collection might still help recovery, but this audit does not show that it fixes the initial planning problem.

The case JSONL preserves each state-level label, structural exclusion reasons and recorded action. Exclusion reasons can overlap. Later trajectory states often differ from the training curriculum; their counts remain in the full summary rather than being hidden by the first-step analysis.

## Validation and limits

[Two focused audit tests](../artifacts/phase2/rollout_state_audit/validation-1/tests.log) reject inconsistent terminal records and query errors and check false learned stopping. The full empirical audit itself checks all recorded primary cases. It does not reconstruct model hidden states, reproduce neural logits, prove expression equivalence, or modify original rewards. Python/NumPy provenance and exact input-file hashes are retained beside the output.

This is additional evidence from the same H1 run, not a new training seed or replication. The separate executable-system word-length study remains an independently registered experiment with different models and representations.
