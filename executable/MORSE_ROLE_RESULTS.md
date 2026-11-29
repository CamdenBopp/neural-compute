# Carrier selection versus mark duration

The completed [word-length study](TOPOLOGY_RESULTS.md) found variable-length successes in both mixed-request adapters and one single-request control. Variable codeword length therefore cannot, by itself, explain every earlier Morse failure. This follow-up tests a narrower interface hypothesis without changing the architecture or teaching a Morse implementation.

The [registered role-binding diagnostic](../artifacts/executable/morse-controller/role-binding-1/plan.json) holds the native pulse backend, compiled public lookup table, independent Morse decoder, six acceptance messages, model weights and sampler fixed. It includes the frozen base and all six historical visual-controller adapters, regardless of earlier outcomes.

## Factors

| Condition | Public first-argument name | Task-specific binding wording |
|---|---|---|
| Original | `encoded_bit` | Existing wording; reused failed greedy proposal |
| Carrier name | `carrier_selector` | Existing wording |
| Explicit binding | `encoded_bit` | Add the explicit carrier/duration restatement |
| Both | `carrier_selector` | Add the same explicit restatement |

The original prompt already states that selector 0 emits the required 623-Hz carrier and selector 1 an unrelated 1421-Hz tone. It therefore already entails that both Morse marks need selector 0. The new restatement says both marks use first argument 0 and differ in `signal_ms`: 35 ms for a dot and 105 ms for a dash. This is prompt assistance expressing existing public semantics more directly. It supplies no controller, loop, source correction, waveform, gap-planning procedure or teacher execution trace.

Only occurrences of the exact public parameter name change in the rename factor. Compiled headers, function names, argument positions, backend bodies and runtime semantics are identical. The new name and binding factors commute; tests can reverse the rename and recover the byte-identical original request. Both roles still require the model to handle input bytes, public C lookup data, variable mark strings, replacement gaps, whitespace/case handling and the final cursor correctly.

## Fixed budgets and controls

Seven original failed greedy proposals are reused through their preserved paths and hashes. There are 21 new proposals: three changed-prompt conditions × seven actors, one greedy 3,600-token candidate each. Generation seed 98001, temperature 0, top-p 1 and top-k 0 match the original controls. Each starts with only the public system/user request; no failed program or development feedback is supplied, and there is no repair or selection among responses. Parent actions are not regenerated or counted as new physical work.

All 21 new generations finish before stress testing begins. First development success triggers the same four sealed messages once; failure is retained. A successful controller must separately pass the entire previously frozen 61-message stress plan before library publication. Stress feedback never returns to generation. Zero accepted controllers would mean zero audited controllers, rather than successful input-class coverage. Primary acceptance and later stress qualification remain separate fields.

The library, if used for qualified publication, preserves the native-renderer assistance and exact finish contract. Default standalone SFT exclusions remain unchanged. Saving a controller is external memory, not new knowledge in neural weights.

## Preflight and provenance

The [109-test preflight](../artifacts/executable/morse-controller/role-validation-1/full-preflight.log) passed. Three focused role tests check factor isolation, reversibility, commutation, identical public controls across actors and the absence of inherited assistant feedback. Existing decoder, contract, execution and publication tests also pass.

A [source comparison](../artifacts/executable/morse-controller/role-validation-1/computational-source-audit.json) matches all nine inspected model-generation, extraction, compilation, runtime, worker, decoder and source-policy files byte for byte to the original greedy-control archive. The shared harness now records correct fresh/contextual/repair metadata and an explicit policy identifier; those changes do not alter generation or scoring. Historical raw labels remain unchanged. The new caller passes the declared policy identifier into that metadata field.

All model prompts, raw token streams, candidate source, compiler output, executable bytes and media are retained. The study runs sequentially on the cached local model without new dependencies or pretrained media generators. 

## Interpretation limits

This is a known-task prompt/interface diagnostic, not untouched-task generalization. Morse is familiar enough to appear in pretraining. Seven actors share a base model and training targets; they are not seven independent algorithms. The explicit-binding factor changes context length as well as emphasis. Output proposal budgets match, while input tokens and FLOPs may differ.

A positive result would support clearer argument roles or semantic restatement under this interface. It would not prove autonomous vocabulary discovery, neural arithmetic, intrinsic superiority of an instruction representation, or weight-level acquisition during this run. A negative result would not rule out all role-binding approaches, especially where C generation, data lookup or gap planning blocks execution first. Report compilation, truncation and actual media errors alongside acceptance.

## Completed results

All 28 conditions and their post-generation stress summaries are complete. The [complete comparison](../artifacts/executable/morse-controller/role-binding-1/comparison.json) and [read-only audit](../artifacts/executable/morse-controller/role-binding-1/completed-audit.json) agree on every outcome, unchanged sampler/backend/data, one-proposal budget and publication decision.

| Condition | Accepted / 7 | Token caps / 7 | Parse/policy failures | Compilation failures | Runtime failures |
|---|---:|---:|---:|---:|---:|
| Original, reused | 0 | 3 | 3 | 3 | 1 |
| Carrier name | 0 | 4 | 4 | 3 | 0 |
| Explicit binding | 0 | 7 | 7 | 0 | 0 |
| Both | 0 | 6 | 6 | 1 | 0 |

The 21 new proposals generated 64,612 tokens. All 17 parse/policy failures in the new cohort hit the 3,600-token cap; the other four proposals failed compilation. Thus none of the new candidates reached independent audio verification or sealed evaluation. The original failed runtime candidate remains a separate reused observation. Primary acceptance is zero throughout. Stress summaries contain zero audited controllers, and no library entry is published; this is not a passed 61-message stress test.

The completed audit also verifies that all fresh variants record `initialization=fresh`, `prompt_source=provided`, no parent trial and `evaluation_policy_id=morse-media-v1-exact-DONE`. Historical raw metadata remains unchanged. All 21 publication records preserve the native-renderer assistance rules.

Renaming the argument and restating its existing semantics were insufficient under these budgets. This does not isolate a failure of numerical role understanding: the new programs are blocked before media execution. In particular, every explicit-binding-only response reaches the token cap, so additional emphasis does not reliably produce a complete executable here. Context length and generation behavior remain confounds; the study does not establish their causal mechanism. No benchmark, token budget, candidate or decoder was changed after observing these failures.
