# Repair-teacher distillation pilot

This pilot asks whether a frozen pretrained code model can learn caller composition from execution-verified repairs. It follows the failed neural controllers and successful bounded native repair documented in [the vocabulary study](HIERARCHY_RESULTS.md). The original pilot, template diagnostic and fresh confirmation are complete. The [registered plan](../artifacts/executable/repair-distillation/pilot-1/plan.json) fixed splits, training settings and evaluation before model evaluation.

## Teacher provenance

The starting controller is the failed 7B model program repaired by a registered, hand-designed native mutation grammar. It was independently verified before use. The corpus builder substitutes only its four public codewords and three public durations; it preserves differential state updates, iteration and routing. These specialized controllers are **native teacher programs**, not newly sampled neural-model actions. They are retained outside the default neural-acquisition corpus and program library. No paper implementation was incorporated into the controller corpus. A later tokenizer-only correction uses the licensed upstream template, documented below.

Each of the 16 training and four validation programs passed 24 independent message probes: the bounded-length development and sealed sets, all four single symbols, and all 16 pairs, deduplicated. Their longest messages reach the resource limit for that specification. The corpus uses candidate-controller targets, not composite source containing the linked component bodies. Prompts expose the component signatures and behavioral contracts; they contain no teacher implementation or decoder outcomes.

The previously model-authored palette → segment → pulse dependency graph remains unchanged. Native execution performs arithmetic and rendering. This pilot supplies that vocabulary explicitly; it does not investigate autonomous vocabulary discovery or retrieval.

## Split and controls

Every codebook is distinct across training, validation and evaluation. Training and validation use signal durations 53/61 ms, between-bit gaps 17/23 ms and after-symbol gaps 83/97 ms. Each of eight evaluation specifications lies outside that Cartesian product. All codebooks mix parity, so resetting differential state at every symbol is distinguishable from the required behavior.

The frozen and adapted arms use the same Qwen3-4B conversion revision, prompt constructor, component bundle, compiler, runtime, decoder, greedy decoding, one-candidate budget and bounded-length message profile. The first development success triggers sealed evaluation once; failures receive no repair attempt. The test codebooks, constants and message sets are fixed before evaluation. Test source programs, scores and feedback never enter training or validation. Seed 617 remains an engineering case and is excluded.

Training is an 80-update, two-layer QLoRA pilot with batch size one, learning rate 1e-5 and seed 7101. The existing training entry point validates corpus hashes and known audits, then freezes its actual input bytes. Existing weights and adapters remain unchanged. Each periodic validation-loss report uses one batch from the four-example validation corpus, following the existing trainer configuration; it is not an average over all four specifications. Validation loss measures teacher imitation, not verified execution.

There is no unrelated-program training control or second training seed in this pilot. A behavioral gain would support adaptation to the supplied computational vocabulary; it would not establish a curriculum-specific causal effect, autonomous discovery, no-library internalization, transfer across modalities, new expression topology or broad algorithmic generalization. A null result would be a result for this training budget and configuration, not a proof that repair distillation cannot work.

## Evidence

- [Corpus manifest and provenance inventory](../artifacts/executable/repair-distillation/pilot-1/corpus/manifest.json)
- [All independently verified native teachers](../artifacts/executable/repair-distillation/pilot-1/teachers/)
- [Frozen-model evaluation artifacts](../artifacts/executable/repair-distillation/pilot-1/base/)

The frozen arm completed **0/8** verified programs. It compiled 0/8 candidates and hit the token cap on 2/8. The adapter completed all 80 updates, with reported validation loss falling from 1.195 to 0.036. It scored **0/8**, compiled 0/8 and hit the token cap on 8/8; its outputs repeated tool-call markers instead of C. This pilot supervises final successful controllers only. It does not train on failed programs, feedback or edit actions, so it cannot demonstrate learning a repair procedure. No passing teacher program is counted as a model acquisition.

[Machine-readable comparison](../artifacts/executable/repair-distillation/pilot-1/comparison.json) · [Training provenance](../artifacts/executable/repair-distillation/pilot-1/adapter/provenance.json)


## Serialization discrepancy and registered control

The pinned conversion's [assistant template](https://huggingface.co/mlx-community/Qwen3-4B-Instruct-2507-4bit/blob/50d427756c6b1b2fe0c0a10f67fbda1fc8e82c1b/chat_template.jinja) inserts an empty reasoning block before a final assistant answer. The official non-thinking model's [pinned tokenizer configuration](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507/blob/cdbee75f17c01a7cc42f958dc650907174af0554/tokenizer_config.json) does not. Downloaded pinned conversion files match the cached files byte for byte, so this discrepancy was not introduced by a local cache edit. [Audit evidence](../artifacts/executable/repair-distillation/pilot-1/template-audit/comparison.json) records hashes and serialized boundaries.

Both templates produce identical initial generation prompts for all 20 corpus examples. The original training targets nevertheless contain inserted reasoning markers absent from the literal C-only targets. The first adapted generations repeat tool-call tokens and fail; decoded generated token IDs confirm this is actual model output, not a streaming-display artifact. The source audit establishes a serialization discrepancy. It does not establish that the discrepancy caused degeneration or that the rest of the computational problem is solved.

Training preflight now rejects a serialized assistant target that changes the inference prefix or inserts unrequested leading text. An actual preflight with the original conversion was rejected before creating a new adapter directory. Template and adapter-weight hashes are now recorded in new generation histories. Historical runs, corpora and adapters remain unchanged.

A tokenizer-only overlay uses the official template and links the original numerical weight files. The audited Apache-2.0 license accompanies the copied template with its source revision and modification notice. No model weights were copied, downloaded or modified. The new manifest is `artifacts/executable/model-qwen3-4b-upstream-template.json`; selection is explicit rather than a silent change to the existing model manifest.

The [registered template control](../artifacts/executable/repair-distillation/template-control-1/plan.json) keeps the same native teacher text, optimizer settings, update count and training seed. It reuses the frozen base trajectories only after verifying all eight complete inference token sequences and the underlying numerical weight file are identical. This is a diagnostic comparison on an already inspected cohort, not an untouched replication. The original failed adapter and all its outputs remain evidence. A fresh cohort and additional adaptation seeds are still required before a broad learning claim.

A post-evaluation [token-loss audit](../artifacts/executable/repair-distillation/pilot-1/template-audit/token-loss-audit.json) reproduced mean target loss 0.0357 on one validation program. The two inserted reasoning tokens account for 95.4% of its total token loss. At both positions the model predicts a closing tool-call token; the subsequent C tokens are predicted correctly when the intended prefix is supplied through teacher forcing. This explains how low average loss can coexist with an immediate autoregressive failure on this example. It does not establish performance with corrected training.

Both historical oscillator/DTMF adapters also used this conversion revision. Their recorded failures remain valid observations of those pipelines, but cannot isolate computational learning from the newly identified training-serialization confound. No old score or checkpoint has been rewritten.

A [fresh confirmation cohort](../artifacts/executable/repair-distillation/fresh-confirmation-1/plan.json) was registered while corrected-template training was in progress, before its behavioral evaluation. It selects eight mixed-parity codebooks absent from prior executable-specification history, with timing values outside the training Cartesian product. Both frozen and corrected-adapter arms were run anew; this still uses one adaptation seed and does not supply an unrelated-training control.


## Completed template diagnostic

| Condition | Compiled | Verified programs | Token-cap failures |
| --- | ---: | ---: | ---: |
| Frozen base, identical inference prefixes | 0/8 | 0/8 | 2/8 |
| Original-template adapter, 80 updates | 0/8 | 0/8 | 8/8 |
| Official-template adapter, same 80-update settings | 8/8 | **8/8** | 0/8 |

[Complete corrected-adapter comparison](../artifacts/executable/repair-distillation/template-control-1/comparison.json) · [Training provenance](../artifacts/executable/repair-distillation/template-control-1/adapter/provenance.json) · [Retained verified programs](../artifacts/executable/repair-distillation/template-control-1/retained.json)

The corrected adapter's final reported validation loss is 0.001. Its eight generated controllers passed both development messages and all four sealed messages per specification, including maximum-resource-length cases. They use previously unseen codebooks and timing values relative to training, but this cohort was already inspected to diagnose serialization. Generation histories record the template hash and adapter-weight hash; both match the registered training artifacts. The programs are actual neural-model proposals, with no native search, manual edits, provided controller body or inference-time repair. Previously acquired palette/segment/pulse bodies remain explicitly linked.

The serialization-only comparison supports correcting the training pipeline and demonstrates useful adaptation to a fixed supplied computational vocabulary in this cohort. It is not a clean test of repair-specific learning versus unrelated program training, an untouched replication, no-library internalization or cross-modal transfer. The frozen baseline's failures were interface/parse/compilation failures rather than executable semantic failures, so the gain includes learning to obey the supplied API. The fresh confirmation below evaluates both arms anew.

Timing values are supplied explicitly in the request and copied into native C operations. Success on new timing values does not establish extrapolation of a learned numerical function. The held-out codebooks test adapting symbol lookup and persistent-state control within the fixed three-bit expression structure; new expression topologies remain untested here.


## Prospective fresh confirmation

| Condition | Compiled | Verified programs | Token-cap failures |
| --- | ---: | ---: | ---: |
| Frozen base | 0/8 | 0/8 | 1/8 |
| Corrected adapter, no further updates | 8/8 | **8/8** | 0/8 |

[Registered cohort](../artifacts/executable/repair-distillation/fresh-confirmation-1/plan.json) · [Complete comparison](../artifacts/executable/repair-distillation/fresh-confirmation-1/comparison.json) · [Retained programs](../artifacts/executable/repair-distillation/fresh-confirmation-1/retained.json)

All eight adapted programs passed at their first and only candidate, without repair, source references or native mutation. The linked primitive implementations and their contracts were supplied equally to both arms. No weights, prompts, parser, decoder or acceptance thresholds changed between diagnostic and fresh evaluation. This supports neural caller adaptation to new codebooks and supplied timing values under this fixed interface.

Each passing program then passed **24/24** finite in-domain stress checks, for **192/192** total. The checks cover all four single symbols, all 16 pairs, and seeded random longer messages through the per-specification resource limit of 40–49 symbols. Sixteen checks repeat acceptance messages to ensure full short-input coverage; 176 use messages outside their program's acceptance set. The eight one-symbol-over-budget cases were rejected and remain separate diagnostics. This is not a proof over all strings.

[Stress plan](../artifacts/executable/repair-distillation/fresh-confirmation-1/stress-plan.json) · [Per-program stress results](../artifacts/executable/repair-distillation/fresh-confirmation-1/stress-summary.json) · [Message overlap audit](../artifacts/executable/repair-distillation/fresh-confirmation-1/stress-message-overlap.json)

The result uses one adaptation seed and one fixed expression family. It establishes neither preservation of earlier capabilities nor a unified multimodal foundation model. Those remain empirical requirements, not consequences of the visual score.

## Next controlled experiments

1. Audit retention first: compare frozen and adapted weights on matched oscillator, DTMF, Morse and text tasks. A new visual capability is insufficient if adaptation damages earlier behavior. Preserve negative regression results and distinguish absent baseline skills from forgetting.
2. Repeat adaptation with additional initialization/data-order seeds and add unrelated-program training with matched update and token budgets. Keep the prospective cohort fixed for replication, and reserve new specifications for any configuration changes.
3. Test control transfer across media: keep the learned controller interface fixed while providing independently verified, model-authored audio and visual implementations of the same pulse contract. Compare relevant, unrelated and absent curricula. State explicitly which abstraction and backend choice are supplied.
4. Test consolidation without linked function bodies by training explicitly labeled complete-program teachers and evaluating raw-device generation. Keep this separate from controller learning with supplied primitives.
5. Hold out expression topology, codeword lengths and operation graphs; then investigate learned register selection and termination. The present three-bit loop cannot establish those capabilities.
6. Train repair trajectories separately from final-program imitation, with exact actor/token provenance and independent execution rewards. Continue auditing literal target boundaries and token-level failures alongside mean validation loss.

The subsequent [retention audit](RETENTION_RESULTS.md) flags possible audio interference and shows that the apparent echo gain disappears when input semantics are fully documented. The selected-family sampling replication is complete: combined base/adapted scores are oscillator 5/9 versus 3/9, DTMF-reference 2/9 versus 0/9, and text encoding 2/9 versus 1/9. The visual 8/8 result remains valid; stable capability accumulation is not established. These selected tasks and one adaptation seed do not establish a general forgetting rate.
