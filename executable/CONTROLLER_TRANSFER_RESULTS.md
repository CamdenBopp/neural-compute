# Cross-modal controller transfer with supplied pulse backends

This is a fixed-adapter test of **controller transfer**, not autonomous vocabulary acquisition. The corrected-template adapter previously trained for 80 updates on 16 native-teacher visual controllers remains frozen. Its source-preserving visual pulse hierarchy and a separately native-repaired audio pulse implementation expose the same two-function API. Neither model sees the implementations. Both models receive the same backend for a given task.

The [registered plan](../artifacts/executable/controller-transfer/pilot-1/plan.json) contains all requests, specifications, development messages and sealed messages before generation. Eight new mixed-parity codebooks are excluded from prior `spec.json` records and the teacher's train/validation/test splits. Timings fall outside the teacher training Cartesian product. Audio and visual variants share each codebook, duration specification and message set. Maximum lengths use the common visual-derived 15-second bound, rather than giving audio longer messages.

There are 16 one-candidate greedy trials per model: eight visual controls and eight audio targets. There is no repair, retrieval, further fine-tuning, candidate selection or held-out feedback. The new interface wording has its own frozen-model controls; earlier visual 0/8 and 8/8 scores are separate conditions. Both arms use the same official upstream tokenizer template and numerical base weights, with only the existing adapter differing.

## Completed result

| Model | Modality | Verified controllers | Compiled | Hit 3,600-token cap | Total sampled output tokens |
|---|---|---:|---:|---:|---:|
| Frozen base | Visual | 1/8 | 7/8 | 0/8 | 5,272 |
| Frozen base | Audio | 0/8 | 3/8 | 1/8 | 7,436 |
| Visual-trained adapter | Visual | 1/8 | 3/8 | 5/8 | 19,719 |
| Visual-trained adapter | Audio | 0/8 | 0/8 | 8/8 | 28,800 |

[Complete comparison, per-trial errors and 16 matched-input checks](../artifacts/executable/controller-transfer/pilot-1/comparison.json). All pairs have identical messages, prompt token IDs, evaluation manifests, sampler settings, numerical base revision and chat template. Only the registered adapter differs. The one base visual success and one adapted visual success are on different codebooks.

This cohort shows **no cross-modal advantage** and no net visual advantage. All eight adapted audio proposals are incomplete at the generation cap and never reach compilation. Several prefixes repeat incomplete statements; these are generation failures, not evidence that the supplied audio renderer failed. Total adapted output-token cost is 48,519 versus 12,708 for the base model. Concurrent verification and storage work prevent treating wall-time differences as a controlled model-speed comparison.

The two accepted visual controllers were retained with the finish requirement and each passed **24/24** post-cohort in-domain stress messages. Each set contains 22 messages absent from that controller's acceptance set and two repeats used for complete alphabet/pair coverage. These 48 checks are finite stress evidence for two selected successes, not additional independent controller trials. [Publication and stress receipt](../artifacts/executable/controller-transfer/pilot-1/publication/summary.json).

The earlier 8/8 visual result remains valid under its original request distribution. This new cohort changes both codebooks and instruction wording, so it does not causally isolate wording alone. A matched diagnostic should apply the original request style to these same specifications, with unchanged backends and decoders, before attributing the failure to cross-modal representation or redesigning the architecture. Such a diagnostic reuses observed tasks and must not be advertised as an untouched generalization cohort.

That [request-formulation diagnostic is separately registered](../artifacts/executable/controller-transfer/wording-diagnostic-1/plan.json). It reuses all eight primary visual specifications without success-based selection. Its prototype is the frozen original corpus request with only the codebook and three durations replaced. [All eight substitutions are reversible](../artifacts/executable/controller-transfer/wording-diagnostic-1/request-binding-check.json); no teacher assistant solution is supplied. The historical request also includes redundant raw-device documentation and incomplete snapshot wording, so this comparison concerns the whole request formulation rather than individual words or token count.

The diagnostic is complete:

| Model, same eight visual tasks | New formulation | Original formulation |
|---|---:|---:|
| Frozen base | 1/8 | 0/8 |
| Visual-trained adapter | 1/8 | 8/8 |

Under the original formulation the adapter compiles all eight controllers without truncation, sampling 2,219 output tokens in total, versus 19,719 under the new formulation. The frozen original-formulation baseline compiles none, often referencing the forbidden raw frame device. [Complete diagnostic comparison](../artifacts/executable/controller-transfer/wording-diagnostic-1/comparison.json). All eight base/adapted inputs are matched within this condition. This supports a substantial request-condition effect on these observed tasks; it does not establish which wording/detail caused it or establish robust cross-modal learning.

The [cross-formulation audit](../artifacts/executable/controller-transfer/wording-diagnostic-1/cross-formulation-check.json) additionally checks all 16 actor/task pairs against the primary cohort: task, messages used for scoring, numerical actor/adapter, chat template, sampler and backend match; the initial request formulation differs.

All eight original-formulation adapted controllers are retained with their completion contract and pass **192/192** post-cohort in-domain stress checks: 176 messages absent from the corresponding controller's acceptance set and 16 repeats for alphabet/pair coverage. [Publication receipt](../artifacts/executable/controller-transfer/wording-diagnostic-1/publication/summary.json). These are finite checks on selected successful controllers, not additional independent training seeds or untouched task definitions.

If formulation explains the gap, a subsequent controlled training test should keep the assistant targets, trainable layers, optimizer, target-token budget and seed matched while varying only visual request diversity. Evaluate both visual formulations, audio transfer and raw-output retention on a new cohort. This hypothesis should be tested before expanding the operator vocabulary or claiming that the numerical architecture caused the current failure.

## Native cross-modal source-reuse ceiling

The [separately registered relink control](../artifacts/executable/controller-transfer/native-relink-2/plan.json) copies each of the eight verified original-formulation visual controllers **without changing its source bytes**, links the supplied audio backend, and binds the same task's public carrier constants. It uses the primary audio specifications and exact development/sealed messages. No neural generation, new controller logic, source editing or repair occurs.

All **8/8** audio programs pass their six acceptance messages, for **48/48** media-and-finish checks. [Result](../artifacts/executable/controller-transfer/native-relink-2/summary.json) · [Exact-source/condition audit](../artifacts/executable/controller-transfer/native-relink-2/correction-receipt.json). These are the existing acceptance messages, not an additional fresh-message stress cohort. This establishes that the common API and provided guest implementations support the intended source-level reuse. It does not establish that the model selected the abstraction from an audio request. The neural audio result remains 0/8 for each model.

The first relink harness appended a newline in its fenced-response wrapper; the exact-source guard rejected all eight attempts before compilation. That [harness failure remains preserved](../artifacts/executable/controller-transfer/native-relink-1/harness-failure.json). The second condition corrects only wrapper serialization and verifies parser round-trips and source hashes; source, tasks, backend and acceptance remain unchanged. No failed numerical result was repaired or relabeled.

The eight programs are retained with origin `native-cross-modal-source-relink`. Their outcome trajectories remain available, while the [export audit](../artifacts/executable/controller-transfer/native-relink-2/export-audit.json) confirms zero default neural SFT examples and zero on-policy-eligible actions. Ordinary guest C/Wasm performs the rendering; no host media generator is introduced.

## Learned and explicit contributions

The model supplies the C controller: reading labels, selecting codewords, maintaining differential XOR state across labels, choosing pulse arguments, updating the caller cursor, and terminating. Carrier constants are public data bound externally at compilation. Audio waveform generation uses native compiled arithmetic/libm and a native-repaired phase operand. Visual rendering uses the previously acquired source-preserving component DAG. API selection and linking are experimenter supplied. No pretrained media generator is used.

The audio backend passed eight original probes and 60 fresh carrier/duration/state probes before this study. It remains outside the model-authored component registry because native search changed its source. See the [audio backend report](AUDIO_BACKEND_RESULTS.md). Neural-only audio helper acquisition remains 0/3 in all four earlier conditions.

The actual PCM and RGBA output is scored by the existing independent media decoders. A separate trusted instrumentation step emits the text marker `DONE` inside `nc_finish_sequence`; success additionally requires exactly one marker. This addresses an observability asymmetry: audio finish adds no PCM, whereas visual finish emits a required final frame. Candidate code cannot directly reference raw output devices. Instrumentation is disclosed, separately hashed, and mechanically removable to recover the original backend source exactly. A fixture checks both instrumented backends before the cohort runs. The instrumentation supplies no codeword, timing or differential-state logic.

## Interpretation boundaries

This comparison can show whether the existing visual-controller adapter helps a structurally equivalent audio task under a common supplied abstraction. It cannot establish raw-audio generation gains, neural sine acquisition, standalone no-library internalization, learned retrieval, or discovery of a new instruction vocabulary. A positive result would still need additional adaptation seeds, unrelated-curriculum controls, matched training-token budgets, more expression structures and interference checks. The [raw-output retention results](RETENTION_RESULTS.md) remain separate, including their negative findings.

Generation histories preserve exact prompt/action tokens; compiled C, assembly, LLVM IR, object files, executable Wasm, runtime outputs and verification results remain under each trial. Future training must identify these as supplied-backend controller actions, rather than present the linked native source as neural output.

The generic harness labels explicitly supplied initial messages as `initialization: repair`; in this study they contain only the registered system/user request, with no earlier program or feedback. The one-candidate budget and generation histories establish that these are fresh proposals rather than repair attempts.
