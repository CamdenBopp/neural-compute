# Computational vocabulary and interface study

This phase tests program composition while leaving the pretrained weights and media reward decoders unchanged. All routines execute as native WebAssembly instructions. Devices still only copy numerical buffers; no pretrained media generator is present.

## Clock and argument names

A [registered 2×2 study](../artifacts/executable/api-factorial/plan.json) used a fresh mixed-parity protocol, seed 617, generation seed 2701 and three candidates per condition. Every condition linked the same verified palette-frame helper.

| Offered interface | Full encoder success |
| --- | ---: |
| Numeric palette arguments | 0/1 |
| Numeric arguments plus existing clock documentation | 0/1 |
| Named palette constants | 0/1 |
| Named constants plus clock documentation | 0/1 |

[Complete comparison](../artifacts/executable/api-factorial/20261124T162229136394Z/summary.json)

Availability is not adoption. The [adoption audit](../artifacts/executable/api-factorial/20261124T162229136394Z/adoption.json) distinguishes compiled imports, code identifiers and observed simulated time. Clock-only compiled candidates imported `advance_time` and advanced it, but did not import `clock_ms`; they did not implement the intended clock-read-based timestamp strategy. Named constants appeared in candidate code, while timing and compilation failures persisted. Static references alone do not prove dynamic call counts. This is one task seed, not a general test of working-memory architectures.

## Learning smaller source routines

The next [registered acquisition task](../artifacts/executable/segment-acquisition/plan.json) asked the model to write two functions: emit one signal or gap at a supplied start time, and return start plus duration. Only a signature, behavioral contract and the already-verified renderer were supplied. A trusted driver passed arguments and serialized the returned integer as one exactly binary-scaled float; the driver is not a model-generated acquisition.

All three generation seeds passed on their first candidate and produced identical C. The primary source passed 24 fresh parameter probes and a five-call interleaving test. These are finite function checks, not whole-encoder successes or weight updates.

[Acquisition evidence](../artifacts/executable/segment-acquisition/20261124T163742205503Z/summary.json) · [Stress evidence](../artifacts/executable/segment-acquisition/stress-20261124T164037413063Z/summary.json)

Both subsequent full-encoder conditions failed within three candidates: merely offering these segment functions, and restricting output to them. Generated code still omitted between-bit gaps or failed to carry time correctly. The [follow-up](../artifacts/executable/segment-acquisition/follow-up-20261124T164214418837Z/summary.json) preserves those failures.

A further [registered task](../artifacts/executable/pulse-acquisition/plan.json) asked the model to compose those routines into a pulse (signal then gap) and a finish-marker routine. Again all three seeds passed at candidate one and emitted identical C. The primary source passed 24 new parameter probes. No implementation or manual correction was supplied. The actual pulse source calls the model-authored signal routine and passes its returned timestamp to the model-authored gap routine; finish calls the gap routine with zero duration.

[Pulse acquisition](../artifacts/executable/pulse-acquisition/20261124T165302345247Z/summary.json) · [Pulse parameter probes](../artifacts/executable/pulse-acquisition/stress-20261124T165456126680Z/summary.json)

The constrained full-encoder pulse follow-up also failed within three candidates. In particular, generated controllers called pulses with zero signal/gap durations and computed offsets that discarded time spent in gaps. The pulse functions were correct on their tested valid domain; that alone did not establish correct caller composition.

[Failed pulse-controller trial](../artifacts/executable/runs/20261124T165514360273Z/617-invented-visual/metrics.json)

## Contract completeness and early feedback

The pulse acquisition prompt specified positive signal and gap durations, but the exported caller description omitted that precondition. This is an interface defect, so those outcomes must not be interpreted solely as failures of the neural model. Original prompts, source and scores remain unchanged.

The [next controlled study](../artifacts/executable/pulse-contract/plan.json) gives both arms the same complete caller-domain documentation. One arm also uses Clang `diagnose_if` declarations for statically evaluable violations. This feature emits compile-time diagnostics and does not add runtime checks; expressions the compiler cannot evaluate are not validated by it. See the [official Clang documentation](https://clang.llvm.org/docs/AttributeReference.html#diagnose-if). Local compiler tests confirm valid calls compile and a constant zero gap is rejected. The declarations add no rendering implementation and do not modify acquired function bodies.

A separately [registered 7B code-model control](../artifacts/executable/pulse-contract/coder-control-plan.json) retains the task and checked vocabulary but changes the pretrained model. It cannot isolate parameter count or architectural quality because training histories differ. Its purpose is to test a practical alternative within the existing local cache and hardware budget. Complete model runs appear in the [journal](RESULTS.md).

All subsequent neural controller conditions failed on seed 617. Each normal condition had a three-candidate budget: documented positive-domain contracts, the same documentation plus constant-argument checks, the 7B coder with those checks, the 7B coder with structured frame traces, and the 7B coder with supplied pulse subgoals. The fixed-failure program-versus-literal-edit comparison allowed two candidates per arm; both failed. Literal edits included nonexistent searches and no-ops, which were rejected atomically. These are selected-case counts, not independent replications.

[Domain-contract comparison](../artifacts/executable/pulse-contract/20261124T170407554636Z/summary.json) · [7B checked trial](../artifacts/executable/runs/20261124T171007437570Z/617-invented-visual/metrics.json) · [7B trace trial](../artifacts/executable/runs/20261124T171249159501Z/617-invented-visual/metrics.json) · [Program/edit comparison](../artifacts/executable/runs/20261124T171929544861Z/) · [Supplied-subgoal trial](../artifacts/executable/runs/20261124T172457043006Z/617-invented-visual/metrics.json)

The supplied-subgoal condition explicitly gave three public-specification parameter rows and the finish-marker requirement. It therefore supplied execution topology rather than discovering it. The failed controller still used the short between-bit gap after the third bit. Other controllers used the long gap everywhere, emitted an extra pulse, or supplied invalid zero durations. Larger pretrained weights and more explicit interface information did not solve this selected case within these budgets. This does not rule out those techniques with other training or tasks.

## Bounded native repair baseline

A [registered local mutation grammar](../artifacts/executable/native-repair/plan.json) started from the final failed 7B trace candidate. It varied the first pulse site's gap argument over the two public constants and conditionals on bit-loop positions, and independently kept or deleted the two pulse call sites. The 18 distinct candidates were fixed before scoring. No generated function body, device, task rule or numerical decoder was changed. The grammar and failure selection were designed by the researcher; this is a local feasibility baseline, not a general synthesis success rate.

The first development success occurred at candidate 18. That program also passed all four sealed messages, then **24/24 fresh in-domain messages**, including all single symbols, all 16 symbol pairs and random longer messages through the 43-symbol default resource limit. The 44-symbol case is retained as an over-budget diagnostic and excluded from that accuracy. These are finite checks on one specification, not generalization across protocols.

[Search and all failed candidates](../artifacts/executable/native-repair/20261124T174223153636Z/summary.json) · [Fresh-message stress evidence](../artifacts/executable/native-repair/20261124T174223153636Z/fresh-message-stress/summary.json) · [Verified program provenance](../artifacts/executable/library/cffd90a30fd899e538d2a1316d9ef8b61d309d9b09c7523035ed170945b4094f/provenance.json)

The corrected program chooses the long gap only after the third bit and removes the extra pulse. Its unchanged differential state and codebook logic came from the failed neural candidate; its final routing/timing repair came from native enumeration. The component bodies remain the previously model-authored palette, segment and pulse functions. This establishes working repair-assisted visual generation, **not neural-only visual acquisition, weight learning or cross-modal transfer**. No model weights were updated.

Library listings and exported histories explicitly label `source_origin: native-search`. Rewards preserve the actual verified outcome, while `on_policy_rl_eligible: false` and exclusion from default SFT prevent treating these native mutations as neural-policy samples. A separately registered off-policy distillation experiment could use such programs as teachers; no such training result is claimed here. The [export](../artifacts/executable/native-repair/20261124T174223153636Z/off-policy-export/manifest.json) contains 18 trajectories and zero supervised rows.

## Reuse and data integrity

Components now form a source-preserving dependency graph: palette renderer → signal/gap segments → pulse/finish. Every node retains its source hash, probe evidence and dependencies. Loading checks hashes, rejects cycles or contradictory interface observations, and links dependencies once in order. Selection and contracts are explicit experiment infrastructure; this is not autonomous abstraction discovery or learned retrieval.

Candidate source and composed compilation source are distinct artifacts. Default SFT export excludes composites and literal-edit actions rather than mislabeling them as one model-emitted C program. Raw actions, rewards and dependency identities remain available. Exported corpora now have content hashes. Training rechecks current known stress failures, validates those hashes, and trains from a frozen copy of the actual corpus. Existing datasets and checkpoints remain unchanged; legacy manifests without export hashes are marked explicitly.

The [literature review](../docs/LITERATURE.md) motivates the hypotheses about hierarchical vocabularies, intermediate subgoals, register selection and repair. These experiments are selected-case engineering studies, not reproductions of the reviewed architectures. They establish reliable short subroutine synthesis and persistent difficulties in full caller composition; they do not yet establish weight-level internalization, systematic extrapolation or cross-modal transfer.

The next controlled hypothesis is whether execution-verified, explicitly off-policy repair examples improve neural caller composition on untouched specifications. Compare a frozen base model, a matched-budget unrelated-program training control, and repair-trained weights with identical component access, messages and candidate budgets. Register task seeds and length/range splits before training; keep seed 617 as an engineering/reproduction case. Measure acquisition, reuse and no-library internalization separately. A teacher-assisted gain would establish adaptation to the chosen vocabulary, not autonomous discovery of that vocabulary.

The first explicitly off-policy [repair-teacher distillation pilot](DISTILLATION_RESULTS.md) is now registered and running. It keeps the frozen-model control, disjoint codebooks and held-out timing values; unrelated-program training and multiple adaptation seeds remain future controls.

The subsequent template diagnostic now scores 8/8 for the corrected-template adapter against 0/8 for the identical-prefix frozen base and 0/8 for the original-template adapter. This is narrow caller adaptation with an explicit linked vocabulary on an inspected cohort. The [distillation report](DISTILLATION_RESULTS.md) documents the training-format confound and separately registered fresh confirmation; it does not establish no-library internalization or cross-modal transfer.

The prospective fresh confirmation also scores 8/8 for the corrected adapter against 0/8 for the frozen base, followed by 192/192 in-domain stress checks. This supports fixed-vocabulary caller adaptation across new specifications. Retention of earlier tasks, additional training seeds, no-library consolidation and cross-modal transfer remain unproven; the [next controlled experiments](DISTILLATION_RESULTS.md#next-controlled-experiments) prioritize those checks.
