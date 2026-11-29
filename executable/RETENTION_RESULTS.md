# Retention after visual-controller adaptation

The [distillation study](DISTILLATION_RESULTS.md) demonstrated a new visual-controller capability under a supplied function interface. That result does not show that one set of adapted weights retains earlier audio or text skills. This prospective audit checks that requirement before expanding the curriculum.

The [registered plan](../artifacts/executable/retention/pilot-1/plan.json) compares frozen Qwen3-4B weights with the existing corrected-template adapter. Both arms use the same official-template overlay, C SDK, device ABI, parser, numerical decoders, public requests, runtime messages and sampler settings. No weights are updated. Each condition samples three programs at temperature 0.7, top-p 0.8 and top-k 20, with one candidate and no repair. The generation seeds are paired across arms. Three sampled programs for a fixed standard task are not three independent task definitions.

Conditions cover UTF-8 echo, an input-controlled oscillator, DTMF without a reference, DTMF with the same previously verified oscillator source, Morse, and mixed-parity invented-protocol text encoding. No linked visual pulse functions are supplied. Text encoding uses the bounded-length message profile; other conditions use the existing short profile. Every proposal has independent development and sealed message sets.

Only a capability demonstrated by the frozen arm can be flagged as possibly lost. Base-success/adapted-failure pairs are exploratory interference evidence; three stochastic proposals cannot establish a population forgetting rate. Gains on a family absent from the base are also exploratory. The old acquisition scores remain separate conditions and are not rewritten.

## Interface observations

The first three frozen echo programs compiled but looped until `input_read` returned zero. The actual worker implements a non-consuming snapshot, so those loops repeat the same input until an output limit is reached. The existing bootstrap prompt describes copying and the length return but does not explicitly state repeat-call semantics. This omission makes echo a weak retention probe under that prompt. Its original registered messages, source and scores remain unchanged; the general device documentation now states the actual snapshot behavior. Any prompt clarification must be a separate matched condition after this audit, rather than a silent change to one arm.

Both registered arms are complete. The oscillator, DTMF-reference and text conditions contain frozen-base successes and can therefore flag possible interference.

A [separate storage operation](../artifacts/executable/storage/repair-distillation-cow/summary.json) shared duplicate completed frame data through APFS copy-on-write clones. All 39,360 paths retained their SHA-256, size, mode and modification time; clones have separate inodes and private subsequent writes. None of the retention inputs, model weights or outputs were targets. This overlapped part of frozen-arm inference, so wall-time differences between arms must not be treated as controlled speed comparisons.

## Completed pilot

| Condition | Frozen base | Visual-adapted weights |
| --- | ---: | ---: |
| echo | 0/3 | 3/3 |
| oscillator | 2/3 | 1/3 |
| dtmf | 0/3 | 0/3 |
| dtmf-reference | 1/3 | 0/3 |
| morse | 0/3 | 0/3 |
| invented-text | 1/3 | 1/3 |

[Complete comparison and matched-input checks](../artifacts/executable/retention/pilot-1/comparison.json)

All 18 paired proposals have identical initial message objects, prompt token IDs, evaluation message manifests, generation seeds and sampler settings. The two audio conditions with a frozen-base success decline in these samples. Text retains the same aggregate count but changes which codebook/seed passes: one base-only success and one adapted-only success. One oscillator proposal passes in both arms. Three proposals per condition are insufficient to distinguish a reliable rate change from sampling variability; these observations flag interference rather than establish catastrophic forgetting. Do not pool unlike families to claim net capability accumulation.

One adapted oscillator program takes the absolute value of the sine samples. It compiles and executes but removes the requested carrier's fundamental; the independent spectral verifier rejects it. This is a generated-program semantic error rather than a parser or device failure. Morse remains unacquired in both arms under this budget; its failure is not evidence of forgetting.

## Input-contract diagnostic

The separately [registered echo diagnostic](../artifacts/executable/retention/snapshot-contract-1/plan.json) appends the actual non-consuming input semantics, without supplying a C implementation or changing the worker. With this clarification, both models pass **3/3**. [All three paired inputs are identical](../artifacts/executable/retention/snapshot-contract-1/comparison.json). The original echo gap is therefore sensitive to incomplete API documentation and must not be presented as clean evidence of general transfer.

Future default prompts now share the explicit `snapshot-v2` device description: every input call returns the same complete message, capacity must fit, and calls do not progress to EOF. Runtime behavior and numerical verifiers are unchanged. Historical prompts, corpora and scores remain frozen. Adapted comparisons now load the stored initial baseline request so later documentation changes cannot silently alter one arm.

## Infrastructure interruption and preservation

The original adapted process exited with `ENOSPC` during generation of `morse-2`, after 14 completed trials. No complete proposal, compiler invocation or media execution existed for that job. All completed jobs were skipped on resume. The incomplete directory was archived with file hashes, then the same registered prompt and generation seed were restarted. The completed response begins with the entire preserved 8,188-byte prefix. The original prefix predates live token-ID persistence and contains text rather than a complete actor-token record; no token IDs are fabricated for it.

[Original interruption log](../artifacts/executable/retention/pilot-1/adapted/original-interruption.log) · [Restart prefix check](../artifacts/executable/retention/pilot-1/adapted/resume-prefix-check.json) · [Preserved incomplete generation](../artifacts/executable/retention/pilot-1/adapted/interrupted/)

This is one completed proposal per registered job, plus one explicitly recorded infrastructure-interrupted generation start. Its extra generation cost is not a semantic repair or an additional evaluated candidate. The restarted Morse proposal still failed. New generation histories persist actor/prompt metadata and sampled token IDs before appending display text; a simulated disk-full test verifies that a failed text write leaves the sampled token prefix recoverable. Resume refuses to regenerate an already completed or evaluated proposal.

Space was recovered through copy-on-write sharing of identical completed frames, lossless compression of the new storage inventory, and deletion of reproducible Python bytecode/project-local Zig cache entries. Numerical modules, source, assembly, retained object files, media paths, checkpoints and model weights remain intact. New long-running Python commands use `-B`; training child processes do so too. Timing comparisons are additionally confounded by storage work, cache state and the explicit infrastructure restart; this audit supports correctness comparisons, not model-speed claims.

## Selected-family replication

Before changing the curriculum, the [registered selected-family replication](../artifacts/executable/retention/paired-replication-1/plan.json) adds six paired generation seeds each for oscillator, DTMF-reference and text encoding. It reuses the same three specifications/messages and frozen initial requests, with no weight updates. This probes sampling variability in the conditions with an established base success. It is not fresh-task generalization or an unbiased survey of all skills. Rehearsal training and additional adaptation seeds should follow evidence about reproducibility of the observed trade-offs.

The replication is complete. All 18 base/adapted pairs have identical requests, prompt token IDs, evaluation manifests and sampler settings. [Complete comparison](../artifacts/executable/retention/paired-replication-1/comparison.json).

| Family | Six additional base samples | Six additional adapted samples | Combined base | Combined adapted |
|---|---:|---:|---:|---:|
| Oscillator | 3/6 | 2/6 | 5/9 | 3/9 |
| DTMF with source reference | 1/6 | 0/6 | 2/9 | 0/9 |
| Invented text encoding | 1/6 | 0/6 | 2/9 | 1/9 |

The additional samples do not resolve the observed retention concern. These are selected conditions, three underlying specifications, and one adaptation seed; they do not establish a general catastrophic-forgetting rate. The separately clarified echo result remains 3/3 for both models. A controller supplied with a stronger backend is a separate assistance condition and cannot erase failures on these raw-output tasks.


## Six-adapter request-diversity retention diagnostic

The [registered comparison](../artifacts/executable/request-diversity/retention-1/plan.json) evaluates all six final adapters on the same 18 historical requests across six families. The [single7101 comparison](../artifacts/executable/request-diversity/retention-1/single-7101/comparison.json) is complete:

| Family | Reused base | Adapted |
|---|---:|---:|
| Snapshot-documented echo | 3/3 | 3/3 |
| Oscillator | 2/3 | 1/3 |
| DTMF | 0/3 | 0/3 |
| Reference-assisted DTMF | 1/3 | 0/3 |
| Morse | 0/3 | 0/3 |
| Invented text | 1/3 | 1/3 |

The equal invented-text total hides one base-only and one adapted-only success. These are selected historical requests with reused seeds and baseline outcomes, not an independent replication of the earlier single7101 finding. The remaining five adapters are incomplete; no aggregate retention claim is warranted yet. Clean storage pauses preserve completed request prefixes without resampling.


The alternating7101 adapter has also [completed all 18 historical requests](../artifacts/executable/request-diversity/retention-1/alternating-7101/comparison.json): echo 2/3, oscillator 2/3, DTMF 0/3, reference-assisted DTMF 0/3, Morse 0/3 and invented text 1/3. Matching oscillator totals include one base-only and one adapted-only success. Thus its strong fixed-graph signaling results coexist with selected historical losses. Four adapter comparisons remain unfinished.

The following single7102 run was interrupted during an unevaluated response after nine completed requests. [Explicit recovery](../artifacts/executable/request-diversity/continuation-9/registration.json) preserves the original prefix and every completed outcome, restarts the same request/seed once, and audits prefix equality before continuing. Interrupted-token compute is additional physical work and is not a completed candidate or independent sample.


## Completed six-adapter diagnostic

All 108 adapted requests are complete. Each entry below is successes out of three historical proposals; the frozen baseline is reused, not six independent replications.

| Policy | Echo | Oscillator | DTMF | DTMF + reference | Morse | Invented text | Total /18 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Frozen base | 3 | 2 | 0 | 1 | 0 | 1 | 7 |
| single-7101 | 3 | 1 | 0 | 0 | 0 | 1 | 5 |
| alternating-7101 | 2 | 2 | 0 | 0 | 0 | 1 | 5 |
| single-7102 | 3 | 0 | 0 | 0 | 0 | 2 | 5 |
| alternating-7102 | 3 | 1 | 0 | 0 | 0 | 3 | 7 |
| aligned-7101 | 3 | 1 | 0 | 0 | 0 | 0 | 4 |
| aligned-7102 | 3 | 0 | 0 | 0 | 0 | 2 | 5 |

No adapter exceeds the base total on this selected historical set. Individual improvements coexist with losses: alternating7102 reaches 3/3 invented text versus 1/3, while every adapter loses the base reference-assisted DTMF success. All four mixed adapters retain their separate 24/24 reserved fixed-graph signaling scores. This supports request robustness with supplied routines, while leaving retention and broader composition unresolved.

[Complete paired aggregate](../artifacts/executable/request-diversity/retention-1/aggregate.json). Raw failures, the archived interruption and additional physical generation work remain preserved.
