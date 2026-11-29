# Invented-protocol acquisition and subgoal pilot

The frozen base model acquired an executable encoder for a new signaling specification. It did **not** demonstrate a visual transfer advantage or robust text encoding. No weights were updated during this pilot.

## Conditions

The [initial plan](../artifacts/executable/subgoal-curriculum/plan.json) selected primary seed 401 and secondary text-acquisition seeds 402/403 before generation. All use mixed-parity codebooks, so cross-symbol state matters. The pinned Qwen3-4B model, standard-C SDK v2, v0.1 prompt/sampling preset and three-candidate budget were fixed. Each task used a fresh chat. No generated program was manually edited.

Two development messages can drive repair. The first development success receives four sealed messages; sealed failure stops the trial without another attempt. All six initial messages contain four labels. These are finite acquisition tests, not a complete input contract.

| Task | Outcome | Candidates used |
| --- | --- | ---: |
| Seed 401 audio, no reference | Passed all six messages | 2 |
| Seed 401 visual, no reference | Failed | 3 |
| Seed 401 text-only encoding | Failed; repetitive initialization exhausted the output budget | 3 |
| Seed 402 text-only encoding | Passed all six short messages | 1 |
| Seed 403 text-only encoding | Passed all six short messages | 1 |

See the [stage log and summaries](../artifacts/executable/subgoal-curriculum/20261124T152054140119Z/steps.json). The primary text acquisition failed, so its registered text-to-media comparisons were **not run**. Successful secondary seeds were not substituted into that comparison.

## Audio acquisition and length tests

The primary audio specification uses A→001, B→100, C→010, D→011, cumulative XOR state, 649/1328 Hz carriers, 73 ms tones, 17 ms within-symbol gaps and 97 ms symbol gaps. A single model repair added the missing within-symbol silences. The frozen C source is in the [successful trial](../artifacts/executable/runs/20261124T152054895741Z/401-invented-audio/attempt-1/program.c).

The unchanged executable passed **24/24** fresh probes: single labels, all 16 pairs and lengths 7, 16, 32 and 57. At 57 labels it produces 159,600 samples. A 58-label diagnostic exceeds the 160,000-sample limit; the program truncates and the verifier rejects the incomplete signal. That case is excluded from in-domain accuracy. No statement is made about correctness beyond the finite tested messages.

[Stress evidence](../artifacts/executable/subgoal-curriculum/audio-linked-stress/summary.json) · [Generated signal WAV](../artifacts/executable/subgoal-curriculum/audio-linked-stress/case-20/audio.wav)

## Matched audio-to-visual reuse

A [prospective extension](../artifacts/executable/subgoal-curriculum/audio-transfer-plan.json), registered after audio acquisition but before observing the visual control outcome, compared no reference, the exact protocol's audio source, and an unrelated verified DTMF source. All three visual arms failed within three candidates. Configuration matching is recorded in the [comparison](../artifacts/executable/subgoal-curriculum/audio-transfer-20261124T152910474422Z/summary.json).

The no-reference arm had one truncation followed by two verification failures. All matching-audio-reference candidates compiled but failed verification. The unrelated-reference candidates failed compilation. References differ in length, so token budgets were not matched. These counts establish no cross-modal advantage; they also do not prove that relevant references are generally useless.

The existing media acceptance functions were preserved. An [AST audit](../artifacts/executable/subgoal-curriculum/media-verifier-equivalence.json) checks that adding text dispatch did not alter the original audio/visual verifier branches.

## Short successes concealed buffer errors

Extended stress probes scored seed 402 text **25/29** and seed 403 text **26/29**. Both fail long inputs within the text device's valid resource domain. Their C output arrays are undersized for the stated maximum of 4,096 labels. Passing some lengths despite an overrun does not establish C memory safety.

[Seed 402 audit](../artifacts/executable/subgoal-curriculum/text-402-extended-stress/summary.json) · [Seed 403 audit](../artifacts/executable/subgoal-curriculum/text-403-extended-stress/summary.json)

Audits are appended to library metadata. Future SFT export excludes known in-domain failures. The [audited text dataset](../artifacts/executable/datasets/subgoal-encoding-audited/manifest.json) retains five trajectories, including the two original short-case rewards, and supplies zero positive training targets. Original runs and older datasets/checkpoints are not rewritten.

A separately [registered length-profile test](../artifacts/executable/subgoal-curriculum/length-profile-plan.json) gave seed 402 development inputs of lengths 4 and 4,096. Sealed lengths were 1, 2, 17 and 257, chosen before generation. The model failed all three candidates on the long development case and never reached sealed evaluation. This was a targeted debugging experiment on an inspected task, not a fresh generalization estimate. Full inputs remain on disk; repair feedback summarizes long strings and reports lengths and the first mismatch index.

The initial source and prompt in the length-profile run exactly match the original short-profile run. Compiled files differ only in path-dependent debug strings; their non-custom sections match. Audit lookup now follows that executable identity across recompilation, while retaining full original binary hashes. See the [identity comparison](../artifacts/executable/subgoal-curriculum/length-profile-initial-candidate-comparison.json).

[Length-profile trial](../artifacts/executable/runs/20261124T153429026711Z/402-invented-text/metrics.json)

## Consequences for the next experiments

1. Retain the audio encoder as a finite verified acquisition. Replicate acquisition on untouched specifications before making a general capability claim.
2. Strengthen development input lengths before collecting more positive training targets. Short-message pass rates alone are insufficient.
3. Investigate compiler-assisted bounds diagnostics and clearer device-specific limits. The model confused the frame limit with text buffer sizing; this is a hypothesis about interface interpretation, not a demonstrated causal finding.
4. Inspect intermediate timing/color traces and test structured subgoals under new registered conditions. Preserve this unsuccessful primary curriculum result.
5. Keep program-library reuse separate from weight-level internalization. These experiments execute native arithmetic and stored source; they do not establish new neural computational primitives or learning in the weights.

All model runs used local inference on the existing Mac. CPU-only stress audits overlapped some inference; timing comparisons are not exclusive-hardware benchmarks. No external implementation was copied and no pretrained media generator was used.
