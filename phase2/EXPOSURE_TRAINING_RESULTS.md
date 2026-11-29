# Training on actual controller states

All 18 training runs finished. Independent replay passed for 576,000 training episodes and 19,260 evaluation rollouts. The registered comparison found no successful execution on held-out operation combinations in any condition.

The frozen-prior diagnostics found task-sensitive guidance but no advantage over a fixed training-frequency prior on held-out compositions, and no trained solutions on balanced graphs without known shortcuts. This [registered training study](../artifacts/phase2/exposure_training/controlled-1/plan.json) tests exposure to actual policy errors before changing the architecture or operation vocabulary.

There are 18 conditions: clean teacher contexts, original legal random-corruption contexts, and a 50/50 expert/current-greedy-policy behavior mixture; recurrent and matched-capacity state-only architectures; seeds 101, 202 and 303. Each condition starts from the same seed for its architecture, receives 2,000 Adam updates with batch size 16 and the original loss, and uses the same training-target and coordinate draws. Final checkpoints alone are evaluated. All 214 original free-register tasks and five original evaluation modes are retained, with learned stopping identified separately from supplied-length and oracle stopping.

The on-policy behavior can choose premature STOP, wrong operands or UNDO. Its actual visited state receives a canonical expert label. Strictly prohibited proposals are recorded and replaced by expert behavior before commitment. No forbidden producer/consumer edge, independent computed-branch join or held-out semantic fingerprint can enter a committed training context. The policy's recurrent state follows every actual observation, including expert-chosen transitions. There is a 12-action collection cap; truncated traces remain recorded rather than discarded.

The clean and random collectors reproduce the original observations and labels in tested cases; the random packed batches match the old training implementation for all three tested seeds. Five tests pass, including six one-update gradient checks across all curriculum/architecture pairs. These establish software operation, not successful generalization.

Updates, task episodes, input coordinates, padded tensor shapes, model size and loss are matched. Active label counts, trajectory lengths, mistake opportunities and collection compute differ and are reported. This is not an equal-information or equal-total-FLOP comparison. Improved scores alone would not isolate exposure distribution from extra active labels or collection work. Canonical recovery may undo a different valid partial plan; the expert is supplied software, not a learned planning capability.

Every target draw, collection seed, expert label, model proposal, committed action, rejected proposal, termination and semantic-filter cache count is retained in compressed JSONL training histories. Initial and final checkpoints, loss curves and complete evaluation actions remain separate artifacts. A partial condition stops for inspection without silent retraining. Historical experiments and negative results stay intact. No external implementation was incorporated.

## Audit history

The first two completed conditions, clean recurrent seed 101 and random-corruption recurrent seed 101, pass complete training and evaluation replay. The audits reconstruct 64,000 episodes, 266,367 labeled states and 296,694 committed actions, plus 2,140 evaluation rollouts. The three seed-101 recurrent initial checkpoint hashes are identical across curricula, as intended. These are integrity checks; final curriculum comparisons await all seeds and architectures.

The independent audit uses its own NumPy arithmetic, canonical expert-rule reconstruction, forbidden-edge/branch checks and semantic fingerprints. Its structural/semantic rule matches the original filter across all 5,231 canonical prefixes through three operations, including the empty program. An initial audit-only empty-program fingerprint rule and raw-versus-canonical operand handling were corrected before the remaining actors are audited; earlier audit sources and the first receipt are retained. The registered collector, training source and scientific outcomes were not changed. A reversed-operand fixture confirms that raw model proposals remain preserved while committed nodes follow executor canonicalization.

A separate observer waits for the recorded training driver to exit with a complete state, then audits every remaining condition and constructs the full aggregate. It never loads a model, repeats training or repairs a scientific result. Training completion and audit/report completion have separate status records. [Training status](../artifacts/phase2/exposure_training/controlled-1/status.json) · [Audit status](../artifacts/phase2/exposure_training/controlled-1/postprocess-status.json).

The first on-policy actor, recurrent seed 101, also passes full replay: 32,000 episodes, 195,554 labeled/committed states and all 380 rejected policy choices, followed by 1,070 evaluation rollouts. This validates the actual mixed-policy collection path and strict boundary, without selecting or changing the experiment based on that actor's scores. Final curriculum conclusions still await the full cohort.

## Final curriculum comparison

Each row covers seeds 101, 202 and 303. Familiar-task entries give successes out of 110 per seed. Other columns describe the same 58 held-out combinations tested at each seed with learned stopping. False stops and action-budget exhaustions account for all 174 failures per row.

| Training contexts | Controller | Familiar successes by seed | Unseen combinations solved | False stops | Budget exhausted | Active training labels |
|---|---|---|---:|---:|---:|---:|
| Clean | Recurrent | 40, 36, 42 | 0 | 174 | 0 | 354,232 |
| Random corruption | Recurrent | 42, 39, 34 | 0 | 56 | 118 | 444,880 |
| Own proposals mixed with expert | Recurrent | 35, 55, 46 | 0 | 42 | 132 | 580,635 |
| Clean | State only | 29, 34, 35 | 0 | 174 | 0 | 354,232 |
| Random corruption | State only | 32, 36, 37 | 0 | 90 | 84 | 444,880 |
| Own proposals mixed with expert | State only | 23, 19, 25 | 0 | 26 | 148 | 619,802 |

The same zero on held-out combinations persists with revision disabled, recurrent state reset, oracle stopping and supplied length. Familiar-task effects depend on seed and architecture. All six conditions also score zero with learned stopping on longer programs and on the nine balanced targets per seed without known training-grammar equivalents. The two isolated balanced successes across the cohort both have known equivalents. Extra exposure changed how rollouts failed. It supplied no evidence of reusable composition under this training objective. The repeated tasks across seeds and curricula are paired observations. [Complete metrics including native-operation costs](../artifacts/phase2/exposure_training/controlled-1/comparison.json) · [Audit receipt](../artifacts/phase2/exposure_training/controlled-1/postprocess-status.json).

## Can the teacher discard a useful partial solution?

A retrospective diagnostic inspected every UNDO label. It enumerated legal append-only continuations through three instructions, checked each intermediate prefix against the original training restrictions, matched the final register to a training goal on 1,024 separate numerical probes, and reserved one remaining action for STOP. A second count requires the final answer to depend syntactically on the most recently computed register. This includes copying an input, so even this count can overstate useful novel computation. Probe agreement is numerical evidence within the sampled domain.

Across the six mixed-policy runs, 36,140 of 252,450 UNDO labels (14.3%) admit a continuation that reaches the goal without undoing. Only 50 (0.020%) admit one that uses the latest register. The random-corruption counts are 31,294 of 181,296 (17.3%) and 3,482 (1.92%). Random histories repeat across architectures within each seed. Clean runs have zero UNDO labels. These are frequencies of observed decisions, including repeat visits. They do not estimate a causal effect on test accuracy. Longer plans or paths involving subsequent undo fall outside the diagnostic.

This weakens the hypothesis that the teacher *frequently destroys useful work produced by the current policy*. The policy seldom proposes a latest register that contributes to an alternative solution within this grammar. A higher-priority test now is whether providing a useful intermediate numerical goal lets the same controller choose the operation and its operands. Use a shuffled-subgoal control and disclose that oracle selection supplies privileged decomposition information. [Diagnostic code](../artifacts/phase2/teacher_diagnosis/observed-1/diagnose.py) · [Actor counts and reproducible witness](../artifacts/phase2/teacher_diagnosis/observed-1/metrics.json).
