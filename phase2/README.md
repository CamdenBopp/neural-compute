# Phase two: a reusable computational core

This phase follows the architectural research brief: shared computation,
structured numerical layers, adaptive controllers, rigorous generalization,
compiler representations, source-filter speech, cross-modal transfer, and an
explicit learned-versus-external inventory.

The complete brief is tracked in [protocol.json](protocol.json). No area is
treated as complete merely because another experiment produced a positive
result. Existing phase-one source and artifacts are preserved in
baseline_archives/20261124T104540711816Z.tar.gz with a per-file hash manifest.
New runs check all 703 archived baseline files before and after execution.

## First study: shared weights and architectural priors

~~~sh
cd ~/neural-compute
.venv/bin/python -m phase2.core_experiment
~~~

Each invocation creates a new directory under artifacts/phase2/shared_core/.
Checkpoints, configuration, individual model results and the final report are
kept there; an old run is never overwritten.

The operations are mean addition (a+b)/2, multiplication a*b, sine sin(pi*a),
and decay exp(-3*(a+1)). All preserve [-1,1] for inputs in [-1,1]. Mean addition
is deliberately normalized for this study; it is not the unnormalized addition
interface from phase one.

| Core | Parameters | What is learned/provided |
| --- | --- | --- |
| Independent MLPs | 4,740 | Four separate approximators; supplied operation code selects one |
| Shared MLP | 4,673 | One network sees coordinates and one-hot operation conditioning |
| Soft mixture of experts | 4,888 | Four interchangeable experts and a learned gate, optimized jointly |
| Native functions with learned gate | 20 | Exact mathematical candidates supplied; only routing is learned |
| Parameterized mathematical families | 28 | Linear/product/periodic/decay parameters plus routing; families supplied |
| Native oracle | 0 | Exact native operations and explicit supplied-code routing |

The first three parameter counts differ by less than 5%. Trained variants
receive the same balanced minibatch schedule: 64 examples per operation per
update, 6,000 updates and seeds 101, 202 and 303. Evaluation RNG is independent.
All use the same mean squared error objective and learning-rate schedule.
Architectures differ in computational cost; this is not a matched-FLOP claim.
Structured controls intentionally have much smaller parameter counts and
stronger prior knowledge.

The parameterized periodic and exponential layers initialize near the target
family's scale. They do not demonstrate discovery of sine or exponentiation.
The native oracle is allowed to win: fitting an approximation is not an
advantage if the known mathematical operation is already available accurately.

### What is measured

- Independent interpolation grid and random inputs in [-1,1] squared.
- Numerical extrapolation with both coordinates in [-2,-1] or [1,2].
- Every ordered two-operation combination, longer chains through length 32,
  balanced trees and shared-dependency graphs. No expression examples appear in
  the single-operation training distribution.
- Per-operation precision, model size, training cost, inference latency and peak
  memory.
- Final-checkpoint per-operation gradient alignment as a local diagnostic.
- A target-only update probe measuring retention of the other operations.
- Checkpoint reload agreement and native-reference sanity.

There is no clipping or phase wrapping in these evaluations. Interpolation,
numerical range extrapolation and new expression structures are reported
separately. Supplied graph execution tests reusable computation, not autonomous
composition. All operation IDs, dependencies and graph lengths are still
provided by software in this first study.

Gradient alignment alone is not evidence of catastrophic interference. The
target-only update probe measures an actual change in other-operation error,
and an independent held-out-operation adaptation study is still required to
establish transfer.

### Memory and provenance

The active MLX allocation target is below 2 GiB, leaving room on the 16 GB Mac.
CPU peak RSS and MLX peak bytes are reported separately. The training loops
evaluate lazy state at every update; evaluation is batched. There are no cloud
jobs or large model downloads.

The configuration records the seed, label budget, ranges, source hashes and
baseline verification. Individual model results survive if a later model or
sanity check fails. Operational completion is distinct from a positive
architectural result.

## Remaining controlled studies

1. **Operation transfer:** pretrain on three operations, adapt to the fourth,
   compare with fresh initialization and a total-budget target-only control.
2. **Adaptive controller:** permit proposals, execution feedback, revision and
   stopping. Separate supplied-length controls from learned termination and
   supplied topology from learned dependency selection.
3. **Compiler representations:** compare raw bytes, decoded operand tokens,
   normalized semantics, LLVM IR, data-flow graphs and numeric demonstrations.
   Keep source-function identities grouped across optimization levels so
   equivalent builds do not leak across train/test identities. Compiler options
   and representation assumptions will be tied to the
   [Clang command guide](https://clang.llvm.org/docs/CommandGuide/clang.html) and
   [LLVM language reference](https://llvm.org/docs/LangRef.html).
4. **Source-filter speech:** separate excitation pitch from resonance, then
   investigate learned tract parameters, unvoiced excitation and transitions.
   The stock voice remains teacher software only.
5. **Cross-modal transfer:** measure whether one modality helps another under
   matched target-example and total-budget controls, rather than treating
   shared coordinate reuse as evidence of transfer.
6. **Inventory:** extend [audit.json](audit.json) with each new component,
   including software transformations, provided functional families, learned
   weights and routing, and supplied input/output representations.

General computation, reliable autonomous composition, connected speech and
unrestricted multimodal understanding remain research objectives. This phase
does not redefine them as passing a bounded numerical benchmark.

## Initial measured architectural results

The first complete shared-core run is
[20261124T105207672886Z](../artifacts/phase2/shared_core/20261124T105207672886Z/metrics.json).
The table reports mean operation RMSE across three seeds on independent
in-range random inputs, with average wall-clock latency for 8,192 mixed queries.

| Core | Mean addition | Multiplication | Sine | Decay | Latency |
| --- | --- | --- | --- | --- | --- |
| Independent MLPs | 0.000796 | 0.001794 | 0.002025 | 0.000729 | 0.428 ms |
| Shared MLP | 0.003152 | 0.003105 | 0.003245 | 0.001974 | 0.306 ms |
| Soft MoE | 0.000986 | 0.002041 | 0.001070 | 0.001471 | 0.504 ms |
| Native bank, learned soft routing | 0.008613 | 0.009226 | 0.012032 | 0.010531 | 0.270 ms |
| Parameterized bank, soft routing | 0.007917 | 0.008557 | 0.011259 | 0.009341 | 0.352 ms |
| Native oracle | 1.11e-8 | 8.37e-9 | 5.24e-8 | 1.16e-8 | 0.196 ms |

Sharing reduced latency here but worsened precision. The MoE improved sine
relative to independent networks, while other operations did not consistently
benefit. Exact native math was both faster and substantially more precise for
these already known functions. The peak active MLX allocation in this study was
under 17 MiB, well below the 2 GiB allocation target.

### Soft mixing is not interchangeable with discrete selection

~~~sh
.venv/bin/python -m phase2.routing_modes --core-run artifacts/phase2/shared_core/20261124T105207672886Z
~~~

This is a post-hoc analysis of the same checkpoints, without retraining.
Choosing the highest-probability expert in the fixed native bank recovered
native precision in all seeds: the learned gate selected the correct native
function for each supplied code. Its 20 parameters learned a code-to-function
mapping; they did not discover arithmetic.

Hardening the learned MoE worsened mean operation errors to roughly
0.012–0.133, and hardening the parameterized bank also worsened results. The
experts had learned compensating soft mixtures. An expert's largest routing
weight therefore does not imply that the expert independently implements the
corresponding operation. Both soft and hard results are retained.

The first routing-mode run overlapped a transfer-training process, so its
latencies should not be used for cross-study speed claims. An isolated repeat
is retained separately; the shared-core latency table above was measured before
those concurrent jobs.

### Cross-operation transfer has a narrower benefit

~~~sh
.venv/bin/python -m phase2.transfer_experiment
~~~

This study pretrains on three operations and adapts to held-out mean addition or
sine. It compares:

- Other-operation pretraining, then target adaptation.
- Fresh initialization with the same target adaptation data and updates.
- A total-budget control spending the entire pretraining budget on target labels.

At 256 target adaptation updates (16,384 target examples), mean RMSE across
three seeds was:

| Held-out operation | Model | Other-operation pretraining | Fresh | Total-budget target-only |
| --- | --- | --- | --- | --- |
| Mean addition | Independent | 0.017312 | 0.017312 | 0.007848 |
| Mean addition | Shared | 0.011042 | 0.009866 | 0.006750 |
| Mean addition | MoE | 0.005597 | 0.012628 | 0.004138 |
| Sine | Independent | 0.151950 | 0.151950 | 0.006593 |
| Sine | Shared | 0.062376 | 0.145715 | 0.011475 |
| Sine | MoE | 0.038204 | 0.110183 | 0.004626 |

The shared model and MoE showed a target-sample efficiency benefit for sine.
Sharing did not consistently help addition, and none beat the target-only
total-budget control at this endpoint. This does not establish a total-compute
advantage or cross-modal transfer.

All six independent-expert negative controls had exactly identical warm/fresh
target curves, as expected when other experts share no target weights. Full
curves at 0, 1, 4, 16, 64 and 256 adaptation updates are retained, including
transient degradation after resetting Adam moments. The reset is applied to
all protocols and is explicitly part of this adaptation rule; the curves are
not monotonic.

The transfer study kept active MLX allocation below 19 MiB. All 703 phase-one
baseline files were verified unchanged after these runs.

## Controller benchmark audit (H0)

The literature review in [docs/LITERATURE.md](../docs/LITERATURE.md) motivates
controlled stopping, operand selection and repair tests before adopting a new
architecture. The native benchmark audit is retained at
[20261124T115321359925Z](../artifacts/phase2/controller_benchmark_audit/20261124T115321359925Z/metrics.json).
It enumerates all 5,232 canonical straight-line schedules through three
operations, including both zero-operation input outputs. An additional
85-candidate chain catalog matches the restricted controller's operand rules.
The original draft splits are saved verbatim; no task was removed.

Independent random and grid probes found that five of fourteen balanced-graph
targets have an equivalent expression satisfying the training grammar's
syntactic restrictions, and two have a shorter expression. There are also
three such alternative expressions among 58 free-topology combination tasks
(two among 32 chain-target combination tasks). This does not show actual
training leakage: training targets and committed states exclude held-out
semantic fingerprints. It does mean those tasks cannot by themselves prove
that the intended held-out structure was necessary. Report all tasks and these
strata separately, rather than silently filtering a benchmark after results.
Finite numerical probes remain an empirical check, not a symbolic proof.

Native support-only exhaustive selection solves all tested targets through
three operations in the free grammar across three independent support/query
seeds. Its chain-restricted counterpart solves all short chain targets but none
of these fourteen balanced targets. Neither catalog solves the sampled
four/six-step targets at the declared strict tolerance; the catalog is bounded
to three steps, so this is an expressivity limit rather than a search-policy
result. The free oracle must not be presented as an equal-grammar baseline for
the restricted chain controller.

The execution diagnostic reuses frozen MLP checkpoints and a structured
profile without clipping or phase wrapping. Across these tasks, native float32
mean RMSE is roughly 1e-8 to 3e-8, the existing structured profile roughly
2e-8 to 1.2e-7, and frozen independent MLPs roughly .001-.002. These are
execution-floor diagnostics, not matched-training comparisons. All 486
fully corrupted training-trajectory audits terminated with consistent STOP
labels and native environment execution. The original draft failed MLX module
initialization because a layer named keys conflicted with the module mapping
interface; the failure and source are retained in controller_preflight before
renaming it register_keys.

## First adaptive-controller protocol (H1)

The next fixed-budget study uses two 67,687-parameter policies: a GRU controller
and a state-only MLP with the same parameter count. Each sees register contents,
support targets/residuals, register-origin metadata and action history. The
operation bank, append/pop memory, valid-action masks and native arithmetic are
provided. The learned components select operations, operand pointers, UNDO and
STOP/output pointers. This tests control over explicit math, not learned
arithmetic or vocabulary discovery.

Both policies receive the same per-episode RNG streams, short canonical
teacher traces and legal random corruptions. They are not trained on-policy.
Train each for 2,000 updates, batch 16, seeds 101/202/303, separately with chain
operands supplied and free register operands learned. Use all existing draft
task families and independent support/query coordinates. The fixed primary
success tolerance is maximum absolute query error <= 1e-5, chosen above the
measured native execution floor. Save teacher-forced diagnostic accuracy and
training loss curves; neither substitutes for rollout success.

At inference the primary policy chooses STOP itself, with a maximum of 24
actions and eight computed registers. A budget exhaustion does not emit an
oracle-correct answer. Separately report no-UNDO and reset-memory ablations,
an explicitly oracle-stopped rollout, and a supplied-length/no-UNDO control.
Those are evaluation ablations of the same checkpoint, not retrained models.
Do not interpret a short chain controller's failure on non-chain-expressible
tasks as pure generalization failure.

The 20-update smoke test checks initialization, optimizer execution,
serialization and action-level reload agreement. It is not evidence about
architectural generalization. A full fixed-budget run is invoked with:

~~~sh
.venv/bin/python -m phase2.control_experiment --steps 2000 --seeds 101 202 303 --maximum-tasks 0
~~~

All task-level actions, final programs, stopping errors, executed operations and
undos are retained. Data-generation fingerprint probes are external semantic
filters; they are not observations supplied to the policy. Their wall time is
included but their primitive-call counts are not yet instrumented, so this
first study cannot support an exact total-candidate-compute training claim.
Range extrapolation, on-policy retraining, learned subgoals and arbitrary code
repair remain separate subsequent studies. The semantic-shortcut audit strata
must accompany conclusions from this pilot.

### H1 fixed-budget results

All twelve runs completed in
[20261124T115617491791Z](../artifacts/phase2/adaptive_controller/20261124T115617491791Z/metrics.json).
Each model received 32,000 task episodes. Pairwise training label statistics
match for all six recurrent/state-only pairs, and reloaded checkpoints produce
identical action trajectories in the reload check. The full run verified
unchanged runtime source and all 703 legacy baseline files. Peak active MLX
allocation was 81,238,168 bytes (about 77.5 MiB).

Primary learned-STOP query successes, shown separately for seeds 101/202/303:

| Topology | Policy | Familiar tasks | Held-out combinations | Balanced targets | Length 4 | Length 6 |
| --- | --- | --- | --- | --- | --- | --- |
| Supplied chain operands | Recurrent | 31,31,26 / 52 each | 0,0,0 / 32 | 0,0,0 / 14 | 1,0,0 / 16 | 0,0,0 / 16 |
| Supplied chain operands | State-only | 28,30,24 / 52 each | 0,1,0 / 32 | 0,0,0 / 14 | 1,2,0 / 16 | 0,0,0 / 16 |
| Learned free operands | Recurrent | 42,39,34 / 110 each | 0,0,0 / 58 | 0,0,0 / 14 | 0,0,0 / 16 | 0,0,0 / 16 |
| Learned free operands | State-only | 32,36,37 / 110 each | 0,0,0 / 58 | 0,0,1 / 14 | 0,0,0 / 16 | 0,0,0 / 16 |

The one free-policy balanced success belongs to the five targets with a known
training-grammar shortcut. Neither policy solved any of the nine targets
without that bounded shortcut. Native exhaustive search solved every balanced
target in the free grammar. Its chain-restricted counterpart could not express
these balanced targets within three steps, so chain failures on that family
are not evidence about generalization alone.

Recurrence modestly helped familiar-task rollouts at this budget; it did not
produce compositional generalization. Oracle stopping increased familiar
successes only from 88 to 92 out of 156 for the recurrent chain policy, and
from 115 to 121 out of 330 for the recurrent free policy. Neither recurrent
policy solved a held-out combination even with oracle stopping. The principal
observed failure therefore cannot be explained solely by the stopping head.
Turning off UNDO did not consistently hurt: recurrent familiar successes were
88 versus 88 for chain and 115 versus 116 for free. This is not evidence of a
reliably useful repair mechanism yet.

On independent-coordinate teacher-forced traces, the free recurrent policies
selected actions at about 75.5-79.5%, left operands at about 91.9-95.8% given
the correct action, and right operands at 100% given the correct action and
left operand. Those conditional figures are much easier than closed-loop
execution, and training operands are highly structured. They do not establish
general operand reasoning. The initial report encodes zero for the chain
operand metrics because their masks have no applicable labels; interpret those
as not measured. Subsequent reporting uses null for that case. The original
run metrics and archived runtime source are preserved.

The two topologies have different training catalogs (52 versus 110 tasks), so
cross-topology score differences do not isolate the effect of free operand
selection. The valid capacity/data comparison is recurrent versus state-only
within each topology. These are fixed-budget, incompletely optimized pilots;
they do not establish that all recurrent controllers or imitation methods must
fail. The next controlled comparisons are on-policy context collection versus
clean/corrupted teacher forcing, then intermediate subgoals versus direct
operation prediction. Do not enlarge the network or change the holdouts to
turn this negative result into a passing demonstration.

[analysis.json](../artifacts/phase2/adaptive_controller/20261124T115617491791Z/analysis.json)
retains mode-by-mode seed results and semantic shortcut strata. Checkpoints,
all task actions, budget exhaustion and false-stop cases remain available in
the run directory. Earlier smoke tests and benchmark-audit revisions are also
retained, with the final bounded enumeration and matched-topology audit linked
above.


## Retrospective primary-rollout audit

The completed [frozen-prior search study](GUIDED_SEARCH_RESULTS.md) compares the unchanged H1 checkpoints with breadth-first and residual native search at 64/256 primitive-call budgets. Recurrent guidance solves 49/174 held combinations at 256 calls versus 18/174 breadth-first, while solving 0/27 balanced cases without known training-grammar shortcuts. All 2,568 cases pass independent numerical replay. This adds supplied search and stopping, without retraining or claiming learned repair.

The [attribution controls](PRIOR_ATTRIBUTION_RESULTS.md) are also complete. Trained recurrence improves over random recurrence (49 versus 22/174), but a fixed training-only instruction-frequency prior scores 69/174 at the same native-call budget. This limits the learned-planning interpretation of the earlier search gain. The additional 1,926 cases and 416,399 candidate computations are independently replay-audited.

The [goal-conditioning diagnostic](GOAL_CONDITIONING_RESULTS.md) is complete: scrambling only the prior's goal drops trained held-combination counts from 49 to 30 recurrent and 45 to 27 state-only, with random controls unchanged at 22 and 31. Native search still uses the true task. This supports learned task sensitivity under the distribution-shift caveat, while leaving frequency-prior superiority and no-shortcut planning limitations intact. All 2,568 new cases pass independent numerical replay.

A [read-only reconstruction](ROLLOUT_AUDIT_RESULTS.md) reproduced all 2,064 primary H1 rollouts and 24,054 action states without loading or sampling a model. On recurrent free-operand held-out combinations,121/174 first disagreements with the canonical supervisor occur at step 0, and none of the first disagreements proposes STOP. The desired support outputs are still held out, so structurally eligible register banks do not imply in-distribution observations. This supports testing initial planning separately from later state correction. Retrospective held-out supervisor labels remain audit-only.
