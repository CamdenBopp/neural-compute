# Executable identity and debug-metadata audit

The 104 newly published successful controller observations contain **104 distinct raw Wasm hashes but only 16 distinct binaries when `.debug_*` custom sections are excluded from the fingerprint**. Every original executable and library ID remains intact. No compiler flag, model, training target, runtime or score changes in this audit.

This matters for measuring library growth and for the eventual machine-byte experiments: different archived binaries do not necessarily represent different computations.

## What was measured

The [read-only audit](../artifacts/executable/request-diversity/byte-representation-audit-1/summary.json) covers all successes from the five newly evaluated checkpoints in the observed-request cohort. The original single-formulation7101 checkpoint is outside this particular publication set. Each record retains its raw executable hash, full C source/header hashes, section fingerprints and recorded-media fingerprint.

| Measure | Result |
|---|---:|
| Successful controller observations | 104 |
| Distinct raw executable hashes | 104 |
| Distinct full C source/device-header pairs | 19 |
| Distinct fingerprints excluding `.debug_*` sections | 16 |
| Distinct fingerprints excluding all custom sections | 16 |
| Identical source/header groups with multiple copies | 18 |
| Those groups with differing raw executable hashes | 18/18 |
| Executables containing their absolute trial-directory path | 104/104 |
| Repeated core/input groups with identical recorded media | 16/16 |

The 16 debug-excluded binaries correspond to the eight tested configurations in two modalities. They are configuration-specific program instances, not a count of distinct learned algorithms. Across all observations, debug sections account for **71.2% of raw executable bytes**: 1,661,942 bytes total versus 478,234 without those sections. The core-section view is 434,418 bytes; the debug-only view also retains other custom metadata.

For example, two byte-identical complete visual C sources compiled in different trial directories produce 10,976-byte and 10,966-byte executables. Their 2,098 bytes of non-custom sections match exactly. Differences occur in debug information and strings containing the directory names. [Per-module fingerprints](../artifacts/executable/request-diversity/byte-representation-audit-1/modules.json) · [Same-source groups](../artifacts/executable/request-diversity/byte-representation-audit-1/same-source-groups.json).

## Why a file hash differs from a computational identity

A Wasm file contains executable sections and optional custom sections. The official specification treats custom sections as outside core execution semantics; debugging information is one intended use. [WebAssembly specification](https://webassembly.github.io/spec/core/binary/modules.html#custom-section).

The audit computes two views in memory. One excludes only custom sections whose names begin `.debug_`. The other excludes all custom sections. It does not edit or execute either derived view. The raw files remain the authoritative archived artifacts and retain their original SHA-based library addresses.

Neither view is a general semantic-equivalence solver. Different core bytes can implement the same algorithm. Matching recorded media demonstrates equality on the six recorded inputs, not all possible inputs. The reader checks binary framing and custom-section name boundaries; Wasmtime performed the original module validation. Tests check that instruction changes and semantic data changes remain visible in the fingerprints. An absolute-looking string in executable data must remain: a program can legitimately observe `__FILE__` or use a string as output.

## Implications for this project

The existing C-target adaptation results remain observations of model-generated controllers. They did not train on Wasm bytes, so this finding does not demonstrate metadata leakage in those models. The [fixed-graph results](REQUEST_DIVERSITY_RESULTS.md), fresh-cohort evaluation and [failed Morse transfer](MORSE_RESULTS.md) retain their original outcomes.

The publication counts should be read as **successful observations retained**, rather than newly acquired skills. The shared renderer and configured protocol account for much of the program structure. Acquisition, library reuse and internalization still require separate behavioral tests.

Raw compiled program-size measurements also include this debug overhead and the provided backend. Future reports should retain that archival size while separately recording generated controller-source size, code-section size and execution fuel. A shorter path in a debug string is not a smaller learned computation.

A [supplementary cost audit](../artifacts/executable/request-diversity/byte-representation-audit-1/execution-cost-groups.json) finds identical recorded fuel, logical counters, sample rate and simulated clock within all16 repeated core/input groups. Physical elapsed times are not treated as execution identities. [Post-storage verification](../artifacts/executable/request-diversity/byte-representation-audit-1/post-storage-integrity.json) rechecks every published raw module/source/media fingerprint and all166 canonical library entries after lossless storage maintenance.

For future raw-byte training, debug paths would consume supervision and could expose task, checkpoint or split names. A split based only on raw executable hashes could also place equivalent instruction/data payloads in both training and test sets. These are risks identified before that training, not measured leakage or performance improvements. Raw whole-module targets would additionally include the provided backend implementation, which the controller model did not author.

## Controlled experiments to run before changing representations

1. **Compiler reproducibility:** compile the same frozen source/header pair in separate directories under each optimization level. Compare raw bytes, debug-excluded sections, instruction bodies and media. Preserve every raw artifact. Test debug-disabled and path-mapped compilation as separate conditions; do not alter the active evaluator.
2. **Metadata versus length:** compare full and debug-free byte targets with identical semantic examples. Record actual target tokens and compute budgets. Add a matched irrelevant-metadata control to distinguish shorter sequences from removal of misleading information.
3. **Generalization splits:** group related source programs and identical core payloads before splitting, then hold out expression structures, operand combinations, ranges and lengths. Core hashes alone do not prove algorithm-family independence. Include equivalent programs compiled under different optimizations.
4. **Aligned output languages:** compare C, Wasm text, decoded/normalized instructions and raw function bodies under equivalent supplied interfaces. A harness may assemble container lengths. From-scratch models address intrinsic representation questions; pretrained-model comparisons measure adaptation from their unequal prior exposure.
5. **Library measurement:** retain raw IDs for provenance and add secondary fingerprints in a separate inventory. Count independently verified capabilities and cross-task reuse rather than raw-file growth. Do not merge or delete canonical acquisitions on the strength of this audit alone.

These are data and benchmarking hypotheses. They do not require another computational architecture. The reader and tests are original project code; no external parser implementation is incorporated and no new dependency is installed.


## Reserved-codebook cohort

The independent [fresh-cohort audit](../artifacts/executable/request-diversity/byte-representation-audit-fresh/summary.json) examines 118 accepted adapted-controller observations. Their 118 raw module identities reduce to 21 fingerprints after removing debug/custom sections. All contain trial-specific paths. Raw modules total 1,860,467 bytes, compared with 529,632 without debug sections and 479,980 for core sections. All 17 repeated core/input groups have identical recorded media. These are representation fingerprints, not counts of acquired algorithms; differing fingerprints need not imply differing computational meaning. Original binaries and canonical library identities remain unchanged.
