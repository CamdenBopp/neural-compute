# Visual repair and search experiments

These experiments investigate the controller and feedback interface without changing the pretrained model, WebAssembly devices or numerical reward verifier. A repair probe begins from a selected failed program, so it is not a fresh task-acquisition score.

## Fixed-failure diagnostics

The frozen seed-401 visual source from the [matching-audio-reference trial](../artifacts/executable/runs/20261124T152911245773Z/401-invented-visual/attempt-2/program.c) produced only 14 frames instead of 25 for a four-label message. It omitted gap frames and ended with a signal color. The decoder reported the final-color failure first.

A [registered comparison](../artifacts/executable/visual-repair/plan.json) gave two candidates to each arm: original media observations, or those observations plus layout-contract diagnostics. The added diagnostics check frame count, permitted signal/gap colors, segment durations and the final frame. They neither generate C nor supply encoded carrier bits, and never determine reward.

Both arms failed. More specifically, **all four candidates compiled to exactly the same non-custom Wasm sections as the failed parent**. Verbal diagnoses claimed corrections that the emitted computation did not contain. See the [stagnation audit](../artifacts/executable/visual-repair/stagnation-audit.json) and [paired run](../artifacts/executable/runs/20261124T154310876202Z/summary.json). This is a concrete reason to measure executable changes rather than accepting a model's explanation as evidence of repair.

## Source-only and literal-edit interfaces

A [second registered probe](../artifacts/executable/visual-repair/edit-plan.json) removed stale verbal diagnoses and supplied the exact current C source plus detailed layout feedback. Two candidates could either regenerate full C or propose JSON search-and-replace edits.

Both arms failed. Full regeneration produced one changed but invalid computation and then returned to the original failed computation. Both JSON proposals used identical search and replacement text, so the strict guard rejected them as no-ops. No source was manually repaired.

[Run evidence](../artifacts/executable/runs/20261124T154840111080Z/summary.json)

There was an implementation confound: the inherited system directive requested C while the edit-arm user directive requested JSON. The model did emit JSON, but the conflict remains a limitation; it is not evidence that the conflict caused the no-ops. The [limitation record](../artifacts/executable/runs/20261124T154840111080Z/limitations.json) preserves this finding. Future source-only format comparisons use the same format-neutral system directive in both arms. The original prompts and results are unchanged.

Literal edits are sequential, exact and atomic. Every search must be nonempty and unique, including overlapping matches. Invalid JSON, missing/ambiguous searches, unchanged replacements, excessive edits or an oversized result reject the proposal. The harness does no fuzzy matching or semantic correction. Successful applications retain raw actions, the base C, offsets, reconstructed C and hashes. Reconstructed C is not misrepresented as literal model output: raw edit trajectories are exported, while automatic positive C-SFT export excludes the edit format until explicit distillation support exists.

## Fresh proposals versus repeated repair

The [restart plan](../artifacts/executable/restart-search/plan.json) selects a fresh mixed-parity specification, task seed 509, and a separate generation seed 1701. Two arms have eight candidate slots each:

- `last`: use the most recent failed program and development feedback.
- `restart`: restore the exact initial task context, ignore feedback and sample another program with the next generation seed.

Both arms use the same initial prompt, seed sequence, model, compiler, devices and acceptance checks. Prompt-token costs differ. Each stops at the first development success and tests sealed messages once; a sealed failure ends the search. Results belong to this selected task/policy experiment and cannot establish a general architecture advantage. Complete runs are indexed in the [journal](RESULTS.md).

The separate generation-seed option prevents task randomization from being inseparable from model sampling. The restart mode is a conventional explicit controller; it is not a learned search or termination policy.

## Consequences

The observed failure is not just inadequate numerical precision. A model can name an error without modifying the corresponding executable behavior. Candidate diversity, verified edits and explicit state representations therefore need controlled evaluation before expanding the capability catalogue or training on self-described corrections. Only execution-verified outcomes should provide positive targets; all failed proposals remain research evidence.

## Completed policy and linked-component results

For seed 509, repeated last-candidate repair and fresh restart proposals both failed within eight candidates. Their initial prompts and initial model responses match exactly. See the [policy comparison](../artifacts/executable/restart-search/20261124T155400905460Z/summary.json). This single case establishes no policy advantage.

An unchanged palette-frame function was extracted from the earlier failed model program using Clang source ranges, then compiled with a trusted calling driver. It passed **12/12** independent checks: kinds 0/1/2 at timestamps 0, 1, 73 and 15,000, with every RGBA pixel checked. The failed parent remains a failed whole program. Function selection and the test driver are explicit experiment infrastructure, not autonomous discovery by the tested model. An initial Zig AST-driver invocation failed; that log is retained. Extraction succeeded with Apple Clang using the same Zig/WASI headers, followed by independent component compilation.

[Function probe and provenance](../artifacts/executable/component-probes/20261124T160600274479Z/summary.json)

A separately [registered linked-component condition](../artifacts/executable/visual-repair/component-plan.json) made that unchanged function available to the model through its tested signature and contract. The display device still only copied pixels; the function executed inside Wasm. The model wrote its own control logic. This arm also failed within eight candidates, principally through timing/sequencing and compilation errors. It had access to explicit external program memory and is not a weight-level learning experiment.

[Raw-buffer versus linked-helper comparison](../artifacts/executable/visual-repair/component-comparison.json)

Each linked attempt preserves the raw model response, `candidate.c`, unchanged `linked-function.c`, and composite `program.c`, assembly, IR, object and Wasm bytes. Composite programs are excluded from default positive C-SFT export, including `--distill-library`, until explicit composition-distillation support exists. Raw actions, rewards and component identities remain in trajectories. This avoids claiming the combined source was literally emitted in one model response.

## Output checks and C behavior differ

A compiler-instrumentation replay found a specific limitation of output-only validation. The seed-403 text program passed both 128- and 256-label messages in its original build. With the same source, optimization level and bounds-trap instrumentation, 128 passed while 256 trapped on an array bounds check. The original reward is unchanged. This replay is a compiler-condition counterfactual, not another model-generation trial or a proof that sanitizers catch all memory errors.

[Bounds-trap evidence and exact command](../artifacts/executable/bounds-probe/20261124T155827043946Z/summary.json)

A separate [generation-integrity audit](../artifacts/executable/visual-repair/generation-integrity.json) decoded recorded action-token IDs with the pinned tokenizer and confirmed that the streamed text matched. The inspected stagnation is not a discrepancy between stored tokens and emitted source text.

## Literature-informed next hypotheses

The [literature review](../docs/LITERATURE.md) motivates controlled work on intermediate subgoals, verified computational vocabularies, hierarchical abstraction and inference-time search. These small code-model probes are not reproductions or refutations of the reviewed architectures.

The next controlled interface tests should separate numerical state accumulation from argument naming: expose the existing simulated-clock API, compare ordinal palette arguments with verified semantic labels, and test acquisition of a segment-emission subroutine before a full encoder. Keep the scoring rules, source provenance and failure records fixed. Linked components do not themselves establish learned retrieval, cross-modal transfer or internalization.
