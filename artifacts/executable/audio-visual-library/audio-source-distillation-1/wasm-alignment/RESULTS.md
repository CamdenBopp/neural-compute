# A renderer changes the machine code of an unchanged controller

We compared twelve model-written C controllers, including two failed proposals. Each exact source was compiled once for audio and once for visual output under each build setting. The dataset contains 48 aligned function bodies. Each links the original C, the compiler's assembly and LLVM IR, the final Wasm instruction listing, the exact body bytes including locals, and the enclosing module. Run-body spans were verified against decoded byte offsets in the original binary. Replacing each span with the exported file reproduced its original module exactly. This does not make a body independently executable.

| Same controller across two renderers | Original optimized build | With both renderer calls kept out of line |
|---|---:|---:|
| Identical raw function bodies | 0/12 | 0/12 |
| Identical instruction sequences after resolving direct calls to names | 0/12 | 11/12 |
| Audio run-body size | 2,427–2,584 bytes | 220–401 bytes |
| Visual run-body size | 264–417 bytes | 220–401 bytes |

The original compiler could embed renderer work inside the controller. Adding a noinline attribute to the two renderer entry points left the model's code unchanged. Across the 24 recompiled modules, each produced byte-identical media, frame manifests and completion text on its first development message compared with the corresponding original module. This checks one message per module, including failing cases.

The remaining normalized mismatch is the failed controller for task 102006. The only four differing instructions load integer constants. The pre-link assembly refers to four named switch tables at these sites; the LLVM IR gives identical table contents in both builds. Their linked addresses differ by 2,848 bytes. Dropping all integer operands would also erase semantically essential codewords and timings. The operand's role matters.

**Implication for the representation experiment.** Keep raw modules and raw function bodies as measured conditions. Pair them with a condition using resolved function references and, where applicable, identified static-data references. Preserve the renderer boundary when the learning target is controller behavior. The 11/12 result measures consistency of two compilation outputs; it does not measure neural learning or intrinsic superiority of an instruction representation.

[All sources, binaries and media checks](results.json) · [Per-controller instruction comparisons](normalized-comparison.json) · [Protocol](PROTOCOL.md)

A follow-up resolved only operands that the compiler explicitly marked for linker relocation. It preserved all other instruction operands, local declarations and the contents of referenced switch tables. Every non-relocated instruction matched its linked counterpart. With the renderer calls kept out of line, the resulting representations matched across all 12 audio/visual pairs. All twelve distinct controllers still had distinct representations. This provides a reproducible aligned target for these programs. The procedure depends on retained compiler metadata and its supported relocation kinds. [Per-controller matches](relocation-comparison.json) · [Extraction and checks](relocations.py)
