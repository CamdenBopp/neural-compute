# Morse controllers with a supplied audio pulse backend

This study asks a pretrained local model to implement Morse input handling, lookup, timing, gap replacement and termination. It supplies the disclosed native-repaired pulse backend from the [audio backend study](AUDIO_BACKEND_RESULTS.md). The model writes the C controller; it does not write or learn the renderer in this condition. Familiar Morse is likely pretraining recall, not evidence of novel algorithm discovery.

The common pulse interface requires a positive tone duration and following gap. Selector 0 produces the required 623-Hz tone; selector 1 produces an unrelated 1421-Hz tone. Both selectors produce tones. Giving them the same frequency would conceal wrong argument selection, so the control deliberately keeps them distinct. The controller must implement dot/dash duration and the 1/3/7-unit replacement gaps, including the final three-unit silence. It must call finish exactly once.

The original independent PCM Morse decoder determines recognition and timing. A separate trusted finish marker enforces completion. The model receives only development feedback; first development success triggers sealed messages once and ends that trial even if sealed verification fails. No pretrained media generator or perception judge is used.

## Completed 4B condition

The [registered Qwen3-4B condition](../artifacts/executable/morse-controller/pilot-1/plan.json) uses three generation seeds, up to three proposals each, temperature 0.7, top-p 0.8 and top-k 20. The official upstream tokenizer-template overlay and base numerical weights are frozen; no adapter, source reference or further training is supplied.

| Measure | Result |
|---|---:|
| Verified trials | 0/3 |
| Proposals | 9 |
| Compiled proposals | 1/9 |
| Proposals hitting the 3,600-token cap | 6/9 |
| Development passes | 0 |
| Total sampled output tokens | 26,192 |

[Per-proposal analysis](../artifacts/executable/morse-controller/pilot-1/analysis.json). In the compiled proposal, actual marks call selector 1 and therefore produce the unrelated carrier. It also inserts extra tone calls around gaps. The independent decoder rejects the waveform. This is a caller/control error with the supplied numerical backend, rather than a failed learned sine approximation. Compilation, incomplete generation and media failures remain preserved separately.

The [61-message stress plan](../artifacts/executable/morse-controller/pilot-1/stress-plan.json) was registered before generation and covers every supported single character, punctuation, lowercase, collapsed whitespace and longer combinations, with maximum specified duration seven seconds. Because no controller passed acquisition, **zero controllers were stress-audited**. The existence of 61 planned messages must not be reported as 61 passed tests. [Stress result](../artifacts/executable/morse-controller/pilot-1/stress/summary.json).

## Matched local code-model control

A [separate registered condition](../artifacts/executable/morse-controller/code-model-control-1/plan.json) uses the already downloaded Qwen2.5-Coder-7B configuration on the first 4B task, with the same initial messages, development/sealed messages, backend, sampler and three-proposal budget. [Matched-input receipt](../artifacts/executable/morse-controller/code-model-control-1/matched-input-check.json). Its own stress plan is also frozen before generation.

Different pretraining, conversion metadata and chat templates prevent interpreting this as an intrinsic parameter-count or architecture comparison. It is an engineering control using an available local code model. Its execution history and results remain in its own directory. No model downloads or pretrained media renderers are introduced.

This control is complete: **0/1** verified trial, three complete proposals, zero compiled, zero truncated, and 2,406 sampled output tokens. [Analysis](../artifacts/executable/morse-controller/code-model-control-1/analysis.json). All three responses are [byte-identical](../artifacts/executable/morse-controller/code-model-control-1/repeated-response-audit.json) despite different generation seeds and intervening compiler feedback. The lookup macro contains character/string pairs but initializes a `const char *` array, producing C type errors. Other controller issues also remain; no inference should be drawn from compilation alone. Its stress audit consequently covers zero accepted controllers.

## Focused literal-edit repair diagnostic

A [separate diagnostic](../artifacts/executable/morse-controller/literal-repair-1/plan.json) starts from that exact failed first 7B proposal and supplies its original compiler feedback. It permits two model-proposed literal-edit queries, matching the two full-regeneration repair queries, generation seeds, sampler, public task, backend and acceptance messages. Response representation and subsequent context management differ; input-token budgets are not matched. No human corrections or suggested fixes are supplied. The harness applies exact unique replacements atomically and never repairs JSON or searches fuzzily.

The diagnostic also yields **0/1** verified trial. The first edit set applies but still fails C compilation; the second is atomically rejected because a search is not unique. The queries use 491 and 790 output tokens, respectively, in addition to the inherited 802-token initial program. [Edit histories and analysis](../artifacts/executable/morse-controller/literal-repair-1/analysis.json). It reuses the byte-identical 61-message stress plan frozen before the original generation, with no stress feedback; zero accepted controllers again means zero audited controllers.

These small conditions do not establish a general superiority of edits or full regeneration. A useful next controlled step is to separate lookup-data representation, pulse-argument interpretation and gap planning, rather than quietly simplifying the original benchmark or introducing a hand-corrected positive target.

The conclusions must distinguish program acquisition with this provided backend, raw-PCM synthesis, reusable library behavior, and weight-level learning. None of these completed neural conditions establishes a Morse capability in any of those categories.

## Public lookup data and contract-state observations

The [public-data condition](../artifacts/executable/morse-controller/public-data-1/plan.json) keeps the original JSON codebook and additionally supplies its exact contents as a compiled ASCII-indexed C array. This is explicit data-binding assistance, not a Morse encoder or learned lookup operation. All other task, actor, sampler, seed and budget fields are [matched to the 7B control](../artifacts/executable/morse-controller/public-data-1/matched-input-check.json). A fixture checks all supported entries and a NULL unsupported entry through Wasm.

All three proposals compile, versus zero in the preceding control, but the trial still scores **0/1**. Each calls `nc_finish_sequence` after letters and asks it to advance time. The backend rejects those calls because finish is a single final operation at the existing cursor. [Per-proposal analysis](../artifacts/executable/morse-controller/public-data-1/analysis.json). There are no accepted controllers to stress-audit.

A separate [state-feedback diagnostic](../artifacts/executable/morse-controller/state-feedback-1/plan.json) instruments the guest helper to report rejected arguments and its actual stored cursor immediately before the unchanged backend traps. It does not emit extra text on successful calls. Source renaming is mechanically reversible; fixtures compare exact PCM and completion output on valid calls, rejected PCM prefixes, the 15-second boundary and signed-int32 diagnostic formatting. No host synthesis operation or media-decoder change is introduced.

Replaying the frozen failed proposal on its two development messages preserves the PCM prefixes byte for byte and reports finish arguments **595 versus stored 490**, and **525 versus stored 420**. These are actual execution states, not teacher waveforms or source fixes. The first two repair queries match the original remaining budget; four more queries are an explicitly larger engineering extension. All six compile but fail, reproducing the same erroneous controller. [Analysis](../artifacts/executable/morse-controller/state-feedback-1/analysis.json) · [Exact-input serialization audit](../artifacts/executable/morse-controller/state-feedback-1/input-serialization-audit.json). The audit confirms the additional rejection records reached the sampled input. Failure alone does not establish a general inability to repair programs.

## Source visibility × diagnosis-policy diagnostic

All four [registered conditions](../artifacts/executable/morse-controller/source-diagnosis-factorial-1/plan.json) share the same public lookup data, observed backend, task, sampler, three-proposal budget and acceptance messages. Source-visible conditions show the underlying linked helper, with no Morse encoder. Diagnosis conditions request a brief plan before code and a concrete diagnosis on repairs. All four conditions finish generation before any stress result is inspected.

| Condition on the same observed task | Verified trials | Compiled proposals |
|---|---:|---:|
| Contract only, basic repair | 0/1 | 3/3 |
| Helper source visible, basic repair | 0/1 | 0/3 |
| Contract only, diagnosis first | 0/1 | 3/3 |
| Helper source visible, diagnosis first | 0/1 | 3/3 |

[Complete comparison](../artifacts/executable/morse-controller/source-diagnosis-factorial-1/comparison.json). One source-visible basic proposal accesses a forbidden private state variable; the remaining proposals in that condition fail compilation. The diagnosis conditions compile but still fail execution or media acceptance. Every stress audit has zero accepted controllers. These are four conditions on one reused task, not four independent algorithms or a general success-rate estimate.

The observations motivate training and evaluation of shared API semantics and request robustness. They do not justify weakening Morse timing, treating zero as silence, exposing a stock speech generator, or counting a native repair as neural acquisition.

## Transfer from visual-only controller adaptation

The [seven-policy comparison](../artifacts/executable/request-diversity/morse-transfer-1/comparison.json) tests the frozen Qwen3-4B base, both single-formulation controls, both alternating-formulation adapters and both example-order-controlled adapters. Every adapter was trained on the same 16 visual-controller targets; none received a Morse or audio target. All policies receive the same public C lookup table, native pulse backend, exact prompt token IDs, six acceptance messages, generation seed and greedy 3,600-token budget. The [registration](../artifacts/executable/request-diversity/morse-transfer-1/plan.json) predates these Morse generations, after preliminary fixed-graph diagnostic observations. Every policy is included regardless of its earlier performance. There is one candidate and no repair per policy.

| Policy | Accepted | Compiled | Output tokens | Token cap |
|---|---:|---:|---:|---|
| Frozen base | 0/1 | No | 3,208 | No |
| Single-formulation7101 | 0/1 | No | 3,600 | Yes |
| Alternating mixed7101 | 0/1 | No | 3,600 | Yes |
| Single-formulation7102 | 0/1 | Yes | 283 | No |
| Alternating mixed7102 | 0/1 | No | 362 | No |
| Order-controlled mixed7101 | 0/1 | No | 3,600 | Yes |
| Order-controlled mixed7102 | 0/1 | No | 379 | No |

Overall: **0/7 policies**, one compiled proposal, three truncated proposals and 15,032 generated tokens. The compiled proposal traps on a pulse with selector 1, start 36 ms, signal 105 ms and gap 0 ms; the actual stored cursor is 36 ms. The unchanged contract requires a positive following gap, and selector 1 also chooses the unrelated carrier. No policy reaches sealed acceptance. All seven stress summaries correctly report zero audited controllers; the 61-message stress set has not established input-class coverage for any of these policies.

This limits the positive [fixed-graph controller result](REQUEST_DIVERSITY_RESULTS.md): every mixed-formulation checkpoint passes all 24 observed fixed-three-bit requests, but that benefit does not establish a working Morse controller. Morse additionally changes protocol, normalization, codeword lengths, gap rules and request formulation. It is a broader structural diagnostic, not an isolated causal test of variable codeword length or a general algorithm-learning rate. One greedy failure per policy also does not establish failure under larger search or repair budgets.

A [post-hoc repetition audit](../artifacts/executable/request-diversity/repetition-audit-complete.json) preserves descriptive statistics for all 127 physical generation records in the two new-checkpoint diagnostic cohorts and this Morse comparison. The single-formulation7101 Morse response repeats one stripped line 165 times consecutively; the frozen base repeats a 16-token window 71 times. In contrast, none of the successful alternating-formulation diagnostic responses repeats a 16-token window. These counts describe output pathology, without proving its cause. Window occurrences overlap, and no threshold or feedback from this audit selects candidates, checkpoints or repairs.

## Registered feedback versus restart follow-up

A [post-hoc follow-up](../artifacts/executable/request-diversity/morse-feedback-control-1/plan.json) freezes all seven policies in both conditions, with at most two additional stochastic full-program queries per condition. Each condition inherits the exact failed greedy proposal; the parent is not sampled again. Execution-feedback repair receives that response and its actual development feedback. Independent restarts receive only the original public request on every new query. Actor, helper, public data, messages, output budget and new generation seeds match. Failed-source context and input-token cost differ as well as feedback, so a gain would support this repair policy rather than isolate numerical feedback alone.

First development success still triggers sealed evaluation once and ends the path, even if sealed fails. Tests reject any parent that already reached that boundary and reject a restart request containing historical feedback. The endpoint is success within the inherited first proposal plus two additional queries; success on the child's first query is not original pass-at-one. All 14 conditions finish generation before stress. No human code correction, target waveform, sealed feedback, new training or checkpoint selection is supplied. [Reviewed preflight](../artifacts/executable/request-diversity/morse-feedback-control-1/preflight-reviewed.json). This study is registered and not started; its place is after the existing prospective and retention evaluations.


## Completed seven-policy repair/restart comparison

All 14 conditions are complete: seven policies with execution feedback and the same seven with independent restarts. Each condition inherits its actor’s failed greedy response and permits at most two additional queries. The result is **0/7 for execution-feedback repair and 0/7 for independent restarts**, across **28 new proposals** and **60,435 newly generated tokens**. No policy reaches development acceptance or a sealed-success endpoint.

The 14 post-generation stress summaries record no qualifying successful controllers, so there are **zero audited controllers**, not a passed stress cohort. No library program is published. [Complete comparison](../artifacts/executable/request-diversity/morse-feedback-control-1/comparison.json) · [Publication decisions](../artifacts/executable/request-diversity/morse-feedback-control-1/library-publication.json).

This is a negative result for these actors, requests, supplied interfaces and budgets. It does not establish that all repair/search strategies fail. Feedback and restart arms differ in source context and input length as well as numerical feedback. The fixed-graph request-diversity gain does not extend to this Morse task under either tested search policy. Preserve these outcomes before designing further interventions.


A [post-hoc blocking-stage audit](../artifacts/executable/request-diversity/morse-feedback-control-1/failure-stage-audit.json) counts14 parse/policy,8 compilation,4 runtime and2 media/finish failures among the28 additional proposals. All14 parse/policy failures reach the token cap. This motivates a separately registered [word-length and wording diagnostic](TOPOLOGY_RESULTS.md), which does not modify these results or claim one cause for all failures.


## Registered argument-role follow-up

The [completed role-binding diagnostic](MORSE_ROLE_RESULTS.md) separates the public first-argument name from an explicit restatement of the already specified carrier/duration binding. It reuses all seven original greedy controls and generates 21 fresh single proposals across three prompt variants per actor. No controller source or failed-response feedback is supplied. Model generation, compilation and decoder dependencies match the original archive; numerical media and stopping rules are unchanged. All four conditions score 0/7. The new cohort contains 17 token-capped parse/policy failures and four compilation failures, with no media execution or library publication. These results preserve the earlier negatives and do not isolate numerical role understanding from code-generation failure.
