# Fixed versus variable codeword length

This study separates a structural change from several changes introduced together by Morse. It does not redesign or retrain the computational architecture. The completed request-diversity study established a gain on a fixed three-bit graph using supplied rendering routines. The subsequent Morse study failed under all seven policies, including feedback and independent restarts.

A [read-only audit of the 28 additional Morse proposals](../artifacts/executable/request-diversity/morse-feedback-control-1/failure-stage-audit.json) finds 14 parse/policy failures, eight compilation failures, four execution failures and two media/finish failures. All 14 parse/policy failures hit the token cap. These are first recorded blocking stages, not mutually exclusive explanations of the model's reasoning. They do not isolate variable-length control as the cause.

## Registered hypotheses and comparisons

The [registered plan](../artifacts/executable/topology-transfer/pilot-1/plan.json) evaluates four additional whole codebooks, seeds 31001, 31003, 31004 and 31005. They exclude executed and teacher codebooks at registration and use timings outside the teacher training Cartesian product. Differential encoding, state persistence, carrier frequencies, colors, devices, pulse API and runtime quotas stay fixed within each matched task.

| Condition | Codeword lengths | Request wording |
|---|---|---|
| Original three | All three | Existing explicit three-bit linked-API request |
| Neutral three | All three, identical codebook | Omit the fixed width and refer to the final bit |
| Neutral four | All four | Same neutral wording |
| Neutral variable | Three, four or five within one codebook | Same neutral wording |

Four-bit words append one random bit to each original codeword. Mixed-length words retain the distinct three-bit prefixes and append independently sampled suffixes. Every variant has both codeword parities, so state resets cannot silently coincide with the desired differential encoding throughout the alphabet. Appending bits changes the bit values and workload as well as lengths; this is not a perfectly isolated latent-graph intervention. Distinct three-bit prefixes also simplify the variable-length problem relative to arbitrary programs.

The neutral requests differ only in the public codebook. Comparing original-three with neutral-three measures the wording change independently of actual word length. Comparisons among neutral conditions then investigate length transfer without changing the request's algorithmic instructions. No extra loop template or implementation is supplied.

Five policies participate: the frozen base and both single-formulation/order-controlled mixed-formulation pairs, seeds 7101 and 7102. This choice follows the example-order-matched training contrast, rather than choosing checkpoints by the new test results. The alternating-order policies remain preserved in the preceding study and are not part of this registration. Every policy evaluates all 32 requests: four tasks × four conditions × two modalities. There are 160 single-proposal trials, one greedy candidate each, with no repairs, new weight updates, retrieval or checkpoint selection.

All conditions/modalities for a task receive the same two development and four sealed messages. The maximum shared message length is derived conservatively from the longest codeword, waveform output budget, frame limit and simulated-time limit; these tasks use bounds 30 or 32 labels. Sealed results are checked only after development success and cannot drive another proposal. Four codebooks are task units, not32 independent algorithms per actor.

## Independent measurement and preflight

The existing three-bit and Morse decoders remain unchanged. The separate [topology decoder](topology_verifier.py) measures existing audio carriers or framebuffer colors, inverts differential state, and identifies symbol boundaries from the specified long silence. It checks actual gap and signal durations and looks up the resulting complete codeword. It does not evaluate submitted C or synthesize the expected signal. The exact single `DONE` finish contract remains independent of the media score.

[Five focused tests](../artifacts/executable/topology-transfer/validation-1/decoder-tests.log) passed. They include exhaustive short-message inversion, persistent-state errors, compatibility with the historical decoder on three-bit signals, invalid boundaries, paired request identity and actual Wasm-generated audio/framebuffer outputs. The [full idle suite passed 106 tests](../artifacts/executable/topology-transfer/validation-1/full-idle-tests.log). A [separate native boundary check](../artifacts/executable/topology-transfer/validation-1/native-boundaries/summary.json) passed 6/6 audio/visual cases at the fixture's common 33-label bound with default runtime quotas. Its first invocation failed to import the local package; the failed log is preserved and the corrected invocation is documented by the succeeding log. These native fixtures validate feasibility and measurement, not neural acquisition. They are never supplied to the model, retained in the verified program library or exported as positive SFT targets.

The renderers are the unchanged visual-derived function DAG and the explicitly native-repaired audio phase-register backend. Any success concerns controller use of supplied computational routines. Candidate source, linked source, assembly, IR, objects, Wasm, raw streamed action tokens, media and all failures are retained.

## Interpretation and reporting commitments

Report every final policy by condition and modality, with paired prompt-token, sampler, actor and acceptance-manifest checks. A neutral-three regression would limit attribution of later failures to codeword length. A length gain would demonstrate a bounded form of data-driven iteration, not general program induction or autonomous vocabulary discovery. Audio and visual results are paired output conditions; they are not independent training interventions.

No controller is automatically published to the historical library/SFT exporter because its default invented-protocol replay assumes three-bit words. Raw successes remain available under their explicit new decoder. No new weights are trained from this study.

Behavioral evaluation is complete; the registered result and descriptive report are linked below. Authoritative completion is in the study's `status.json` and `comparison.json`. The runner uses one local model process at a time, preserves completed request prefixes and stops for inspection if an incomplete neural action exists. The broader research objective remains unfinished.


## Metadata interpretation

The label `original-three` denotes the pre-existing linked-API request, not the original teacher-training formulation used in earlier tables. Two shared-harness labels also need care: supplying a fresh explicit system/user pair yields `initialization=repair` even without a parent or feedback, and overriding the message lists leaves the default `evaluation_profile=short` string. This study uses one first proposal and the six explicit registered messages, including 30/32-label inputs. The [provenance note](../artifacts/executable/topology-transfer/pilot-1/provenance-notes.json) preserves that distinction; raw metadata and frozen code are unchanged. These labels do not change acceptance, sample counts or stopping.


## Final-report preparation

The complete-cohort reporter will tabulate acceptance, token caps, compilation stages, generated/prompt token counts, source/module sizes and observed execution fuel. It also records paired wording/length contrasts and identical-source portability. These are descriptive audits, not new scoring or selection rules. The reporter refuses an unfinished cohort. A disposable integration fixture reused the 32 completed base records through five synthetic aliases to check report arithmetic and matched-pair accounting; its passing test is **not 160 completed neural trials or evidence about trained policies**. The fixture data were removed with the temporary directory and real inputs stayed unchanged. [Fixture receipt](../artifacts/executable/topology-transfer/pilot-1/reporter-fixture-test.json).

A separate observer waits for the actual registered driver to finish before final reporting, the already reviewed metadata-only harness correction and its regression checks. It does not submit model proposals. The study status and actual metrics remain the authoritative progress evidence.


## Complete registered results

All 160 one-proposal trials are complete. The table combines the paired audio and visual conditions: each cell is successes out of eight requests on four underlying codebooks. These are not eight independent algorithm-learning tasks.

| Policy | Explicit three | Neutral three | Neutral four | Neutral variable | Total |
|---|---:|---:|---:|---:|---:|
| base | 0/8 | 0/8 | 2/8 | 0/8 | 2/32 |
| single-7101 | 1/8 | 0/8 | 1/8 | 4/8 | 6/32 |
| single-7102 | 1/8 | 1/8 | 3/8 | 8/8 | 13/32 |
| aligned-7101 | 8/8 | 8/8 | 6/8 | 8/8 | 30/32 |
| aligned-7102 | 8/8 | 7/8 | 6/8 | 8/8 | 29/32 |

[Separate modality tables and costs](../artifacts/executable/topology-transfer/pilot-1/COMPARISON.md) · [Complete paired analysis](../artifacts/executable/topology-transfer/pilot-1/descriptive-analysis.json).

The order-controlled mixed-request adapters pass 30/32 and 29/32, compared with 6/32 and 13/32 for their same-seed single-request controls and 2/32 for the base. Both mixed adapters pass all eight variable-length requests. The single-request 7102 control also passes 8/8 in that condition; variable length is therefore not a capability unique to mixed-request training. All neutral-four conditions score lower than the corresponding variable condition in the mixed models, so these results do not support a monotonic word-length difficulty story.

Both mixed models compile all 32 proposals and have zero token-cap failures. The single-request controls compile 12/32 and 14/32 and hit the cap 19 and 16 times. Mixed models generate 9,304 and 9,365 output tokens, compared with 74,342 and 64,898 for the single-request controls on the same requests. These are measured token counts, not a matched wall-time or total-compute claim. Syntax/format robustness contributes to the gain; it should not be relabeled as discovering new arithmetic.

For mixed 7101, 14/16 matched visual/audio pairs pass both modalities and 13 of those use byte-identical controller source. For mixed 7102, 13/16 pass both and 12 use identical source. These are finite portability observations with supplied renderers. Different source bytes need not imply different algorithms.

The remaining mixed-model failures compile but still contain executable mistakes: a pulse is called twice with the same starting cursor, a symbol gap is selected at the wrong bit, or differential state is reset by an incorrect XOR assignment. Their original candidates and rejected media remain preserved. No manual repair is substituted into the primary scores.

This positive result concerns bounded data-driven iteration with four codebooks that retain distinct three-bit prefixes and public lookup strings. It does not establish arbitrary expression-graph generalization, autonomous function discovery, learned retrieval or reliable continual learning. The previous Morse and retention negatives remain unchanged. Word length alone is insufficient to explain the Morse failures; carrier/duration argument binding, gaps, normalization and protocol-specific reasoning remain separate hypotheses.

No variable-width controller is published to the historical three-bit library/exporter. Supporting this decoder in replay and training provenance remains explicit subsequent work, rather than quietly using a mismatched acceptance rule.

## Reporting error and final verification

The original final summarizer raised `KeyError: revision` after all 160 trials because it reused the model-manifest variable name for a per-trial evaluation manifest. The original source and error log are preserved. A report-only copy renamed that binding, ran all existing identity/message gates and produced the complete comparison without regenerating or executing a program. The active reporting function was corrected afterward. [Fix receipt](../artifacts/executable/topology-transfer/pilot-1/summary-reporting-fix/receipt.json) · [Regression on actual saved records](../artifacts/executable/topology-transfer/pilot-1/summary-reporting-fix/regression.json).

The final integrity audit checks all 160 raw records. After completion, the reviewed metadata-only harness correction was applied; 106 regression tests and four isolated metadata tests passed. Historical scores and fields are not rewritten. The frozen source archive remains authoritative for reproduction, since the active harness now has corrected metadata/reporting code.
