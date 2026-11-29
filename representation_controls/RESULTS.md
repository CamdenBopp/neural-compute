# Aligned executable representations: dataset and execution floor

The first aligned corpus is complete. This is a benchmark-control result, not a trained representation comparison or evidence of machine-code comprehension. The earlier machine-code experiments and negative results remain unchanged.

## Why this corpus

The old affine/quadratic numerical demonstrations already identify their simple functions, leaving little extra information for code to contribute. The new [registered corpus](../artifacts/representation_controls/aligned-1/plan.json) uses a bounded parity-augmented family:

`f(x) = a*x + b + c*(x & 1)`

There are 18 `(a,b)` families and three `c` values, giving 54 semantic functions. Four supplied demonstrations use only even inputs 0, 8, 16 and 24. All three functions in each family therefore have identical demonstrations, while their outputs differ on every odd query input 1..31. Source variants express the same function directly or through an explicit conditional. Nonnegative bounded inputs avoid overflow and ambiguity about negative remainder conventions; no equivalence outside the tested domain is claimed.

For balanced hidden `c`, a predictor receiving only those four demonstration pairs and the query coordinate cannot exactly answer more than one of the three different targets for that identical input. Its exact-query ceiling is one third; the minimum mean squared error is 218/9 in original output units. This bound assumes no task description, program ID, file path, family metadata or other `c`-correlated side channel. It is an information control, not an observed neural score.

## Collected views and verification

Each function has two C forms compiled at `O0`, `O2` and `Oz`: **324 builds**. All use the identical exported symbol `compute`. C source, object file, linked native library, LLVM IR, disassembly, exact commands, stdout/stderr and model-facing views are preserved.

| View | What is represented | Limit |
|---|---|---|
| Raw ARM64 bytes | Complete single-function object text section | No new emulator or intermediate register trace |
| Decoded instructions | Mnemonics, operands and relative offsets, verified against raw bytes | Decoding alone is not understanding instruction effects |
| Normalized operands | Register first-use naming, width/ABI roles, internal branch indices, exact immediates | Syntactic normalization, **not normalized instruction semantics** |
| LLVM IR | Function-body instructions with local identifiers normalized; source paths removed | Compiler-specific IR, not an architecture-independent learned language |
| IR graph | SSA def-use, block references and conservative textual memory-order edges | Not complete alias analysis, control dependence or a canonical semantic graph |
| Numerical demonstrations | Four even-input pairs and a query coordinate | Deliberately insufficient to identify the hidden parity contribution |

Native execution agrees with the oracle for all **10,368 build/input pairs**. Loaded native instruction bytes match the object text section before execution. The artifact audit verifies all saved views, compiler outcomes, graph references, grouped splits and numerical ambiguity. It reconstructs representations from retained outputs without rerunning native execution or claiming independent emulator agreement. [Audit](../artifacts/representation_controls/aligned-1/audit.json) · [Complete corpus](../artifacts/representation_controls/aligned-1/corpus.json).

All 54 functions have byte variation across optimization levels for each C form. There are 198 raw instruction fingerprints across 324 builds; these are representation variants, not 198 acquired skills. No identical raw instruction fingerprint is assigned incompatible semantic functions in this corpus.

Twelve entire `(a,b)` families form training data and six form test data: 216/108 builds, 36/18 semantic functions. Every `c`, source form and optimization level of a family stays in the same split. This is stronger grouping than randomly splitting object files. Model-facing views contain no artifact paths, source filenames or family identifiers. Numerical targets and provenance metadata must remain separate from future model input features.

Four preflight tests pass, including actual compilation/parsing of both forms at all three optimization levels, support ambiguity, branch/register normalization and malformed-object rejection. The builder uses original project code and installed Apple Clang/LLVM tools, standard Python and existing NumPy. No third-party implementation was copied or vendored, and no new dependency was installed. The implementation-license requirement remains in force before incorporating outside code.

## What remains

No representation model has been trained on this corpus. The ongoing controller-context study retains exclusive neural-model execution; native corpus work did not load another model. Compiler work ran concurrently, so it is not a throughput benchmark.

The next registered comparison should use numerical-only, raw bytes, decoded instructions, normalized operands, IR and graph conditions with matched backbone capacity and training/task budgets. Add code-only and code-plus-demonstration conditions, measure exact/approximate query errors, and report sequence lengths/token truncation and total inference cost rather than assuming equal tokens imply equal information. Distinguish held-out semantics from source/optimization invariance. Reserve separate validation families before choosing hyperparameters, preserve all seed outcomes and keep identical-function variants grouped.

This small grammar makes code information useful in principle. It does not establish general program understanding, intrinsic superiority of machine-code tokenization, pretrained-model adaptation quality, execution of arbitrary instructions or unified media generation. Full normalized semantic representations and broader data-flow/control-flow behavior remain unresolved requirements.

## Subsequent trained comparison

A CPU linear probe has now been fitted on all five archived views, with both code-only and code-plus-demonstration conditions. The shared neural sequence-backbone experiment remains open. [Grouped test results, compiler holdout and pairing control](../artifacts/representation_controls/linear-probe-1/RESULTS.md)
