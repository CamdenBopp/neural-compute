# Executable multimodal generation, v0.1

A local code model proposes executable computations. A bounded WebAssembly computer runs them, independent decoders check the media, and execution feedback drives repairs. Verified programs become external memory and supervised training data. This subsystem lives in `~/neural-compute/executable`; the original experiments, environment, checkpoints and root README remain historical baselines.

The first verified capabilities are an input-controlled oscillator and a DTMF encoder. The DTMF executable passed development/held-out messages and two fresh messages covering all 16 keypad symbols in different orders. Other benchmarks have substantial negative results. Read the [experiment journal](RESULTS.md) before interpreting demonstrations as generalization or learning.

## Permanent research objectives

- Executable instructions are the primary generative representation; one WebAssembly instruction set serves every modality.
- Acquire reusable computational capabilities and measure acquisition, external-memory reuse and weight-level internalization separately.
- Execution must be deterministic, inspectable and efficient, with bounded memory, work and output.
- Devices copy PCM, RGBA and UTF-8 buffers. They contain no oscillators, encoders, shapes, speech synthesis or image generation.
- Dedicated pretrained media generators are unnecessary in this initial system. Later pretrained perception models may evaluate output only, with their role disclosed.
- Investigate direct instruction/byte generation later; C and WAT are the initial interfaces. Preserve aligned source, Wasm assembly, LLVM IR, object files, executable bytes and outcomes.
- Preserve failures. Test architectural hypotheses against matched controls before redesigning the system.

A pretrained model probably already knows familiar signaling algorithms. Acquiring a working DTMF program is infrastructure and program acquisition, not proof of discovering a new algorithm. New codebooks, frequencies, timings, state rules and held-out messages make stronger tests possible, without proving absence from pretraining.

```mermaid
flowchart LR
    S[Task specification] --> M[Local code model]
    M --> C[C or WAT]
    C --> W[Compile and validate Wasm]
    W --> D[Bounded numerical devices]
    D --> V[Independent media verification]
    V -->|development failure| M
    V -->|development success| H[Sealed message tests]
    H -->|all pass| L[Verified program library]
    L -->|explicit reference retrieval| M
    L --> T[Verified code and repair dataset]
    T --> A[Separate LoRA adapter]
    A --> M
```

## Running on this Mac

Use the isolated environment. Dependencies are pinned in `requirements.lock`; model revisions are pinned in `download.py` and artifact manifests.

```sh
cd ~/neural-compute
python3.12 -m venv .venv-executable
.venv-executable/bin/pip install -r executable/requirements.lock
.venv-executable/bin/python -m executable.download --size qwen3-4b
source .venv-executable/bin/activate
python -m unittest executable.test_system executable.test_protocol executable.test_verifier_reference -v
python -m executable.experiment --preset v0.1 --only dtmf --seeds 11
```

The preset uses the pinned 4-bit Qwen3-4B-Instruct-2507 model, the standard-C SDK v2, final complete code-block extraction, explicit limits, numerical media observations, stable diagnostic paths, last-failure repair context, public worked specification examples, and at most five candidates. Sampling is temperature 0.7, top-p 0.8, top-k 20, following the [upstream model card](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507#best-practices). Each candidate is capped at 3,600 generated tokens. Explicit command-line arguments override preset settings; `--no-spec-examples` is an available ablation. The `legacy` preset preserves earlier defaults, not their archived source versions.

Select initial tasks with `--only dtmf`, `morse`, `invented-audio` or `invented-visual`. Omitting `--only` runs all four. `--only invented-text` adds an encoding-only subgoal: emit the differential encoded bits as ASCII digits through the same computer's text device. Each task starts a fresh chat; neither weights nor KV caches carry task experience into the next baseline task. `--adapter PATH` and `--library-source PATH` explicitly enable the other experimental arms.

To use an acquired program without generating it again:

```sh
python -m executable.library
python -m executable.library --digest c77f614ffe1c65064c520abd4f5708204efec74112197b2b80fef28aa88d24b9 --message '123A456B789C*0#D'
```

The command prints an output directory containing `audio.wav`, raw PCM, execution metadata and independent verification. The oscillator entry is `6a200bdf27d483d4bb2e7fac6536c947e005fae1380741454278986acd09a60d`; its message is a decimal frequency, for example `997`. These hashes identify existing local artifacts, not universal bundled examples.

For an external-memory experiment, give the generator the verified oscillator source:

```sh
python -m executable.experiment --preset v0.1 --only dtmf --seeds 11 --library-source artifacts/executable/library/6a200bdf27d483d4bb2e7fac6536c947e005fae1380741454278986acd09a60d/program.c
```

Reference selection is explicit. The model must adapt the source to the current task. Entries are complete programs; automatic subroutine discovery, learned retrieval and linking arbitrary stored functions into generated modules are not implemented. Stored modules can be replayed directly through the library CLI. Source-level reuse and direct module replay are different measurements.

## Computer and compiler boundaries

`worker.py` exposes seven typed imports and no WASI, guest filesystem, network, subprocess or host clock. Every message receives a fresh instance and seeded randomness.

| Capability | Interface | Host role |
| --- | --- | --- |
| Input | `input_read(ptr, capacity) -> length` | Copy the entire UTF-8 message; capacity must fit. Non-consuming snapshot: repeated calls return the same message, rather than reaching EOF. No NUL is appended. |
| Audio | `emit_pcm(ptr, count, sample_rate)` | Copy finite float32 PCM in [-1,1]; write WAV |
| Display | `emit_frame(ptr, width, height, timestamp_ms)` | Copy RGBA bytes; save PNGs and timestamps |
| Text | `emit_text(ptr, count)` | Validate and copy UTF-8 |
| Clock | `clock_ms()`, `advance_time(ms)` | Deterministic simulated time |
| Entropy | `random_u32()` | Seeded 32-bit LCG |
| Memory | Wasm linear memory | Bounded intermediate computation |
| Storage | Verified host-side program library | Explicit retrieval/replay; no guest file access |

Defaults: 8 MiB maximum linear memory, 30 million Wasmtime fuel, 4 MiB raw output, 160,000 PCM samples, 512 frames, 256×256 dimensions, 16,384 text bytes, 15,000 ms simulated time, 2 MiB module size, 512 KiB Wasm call stack and an 8-second worker deadline. The worker also has a five-second soft CPU limit. GC allocations, stack switching, exceptions, relaxed SIMD, threads and multiple memories are disabled. Tables and instances are limited. Fuel is a deterministic Wasmtime work budget, **not a hardware instruction count**; host callback work is bounded separately.

C modules start with 2 MiB memory and a 1 MiB C linear stack, inside the 8 MiB ceiling. Large local arrays can overflow that stack. Bounded buffers/chunks or appropriate allocations are necessary; declaring an enormous array is not made safe by a short runtime input.

`compiler_sdk.py` uses isolated Zig 0.14.1 to compile standard numerical C and statically link libc/libm into Wasm. SDK v2 automatically includes standard numerical declarations and device prototypes, without implementing any signal or graphics algorithms. Even if a C library call links successfully, any resulting WASI import is rejected by the runtime. Includes are literal/allowlisted; assembler and unsupported preprocessing are rejected. Compilation uses argument lists without a shell, process-tree deadlines and complete stdout/stderr logs. This is a restricted research interface, not a hardened public compiler service.

`compiler.py` preserves the earlier freestanding C and WAT paths. C runs retain `program.c`, Wasm-target `program.s`, LLVM `program.ll`, `program.o`, `program.wasm`, the SDK prelude and compilation records. Linked bytes also contain standard-library code, so their size is not just the generated function body. WAT retains its source and assembled binary. Apple Clang/Zig/package/hardware identities are in `artifacts/executable/toolchain.json`.

## Verification and evaluation separation

Independent software checks actual media, not guest claims. Audio is analyzed through energy, sinusoidal projections and timing; visual signals are checked through every pixel and timestamp. DTMF requires both row and column carriers. Morse requires correct mark, letter and word gaps. The invented protocol uses a random three-bit codebook and differential state, with equivalent frequency/color interpretations.

Two development messages supply repair feedback. On the **first development success**, four sealed messages are tested. A sealed failure ends that trial; it never initiates another repair. New message sets are unique/disjoint and chosen before generation. Generated source is retained only after all six cases pass. This is finite verification, not a proof over arbitrary input lengths or values. Initial random Morse cases cover uppercase letters/digits and word gaps; broader punctuation, case, whitespace and length stress tests remain necessary.

Prototype tolerances: ±2.1 ms per segment, ±2 byte values per RGBA channel, at least 75% explained energy for single carriers and 80% for DTMF mixtures, minimum carrier strength and ambiguity checks. These are decoder acceptance criteria, not telecommunications certification. Requested streams determine the current verdict; additional emitted streams are logged rather than separately penalized.

`diagnostics.py` adds bounded development-only spectral peaks, time segments and pixel observations. They never determine reward. `--spec-examples` derives symbolic worked examples from the public specification, without C implementation or media samples. These are a separate assistance condition, not unaided algorithm discovery.

`--feedback-detail trace` adds multiple visual-layout violations and the final frame's pixels without changing acceptance criteria. The [repair/search report](REPAIR_RESULTS.md) records paired fixed-failure probes, including a prompt-format confound and its correction. Literal-edit probes preserve raw JSON actions and mechanically reconstructed C separately; they do not silently become positive C-SFT examples.

`--generation-seed N` controls model sampling independently of `--seeds`, which select task specifications and evaluation messages. `--repair-context restart` restores the exact initial task chat after each development failure, producing fresh proposals instead of supplying repair feedback. All modes retain stop-on-first-development-success and single sealed evaluation. Success within a candidate budget is not necessarily repair success, and conditional repair probes are not fresh pass-at-one measurements.

`python -m executable.library --components` lists finite verified function contracts. The first palette-frame helper was extracted unchanged from a failed model program and passed 12 isolated probes; that does not make the parent program successful. The experimental `--component PATH` option links this helper into SDK-v2 visual programs and documents its contract to the model. It preserves both raw `candidate.c` and the composite compilation source. The seed-509 linked-helper condition still failed, as did raw-buffer repair and restart search. Automatic function discovery, learned retrieval and composition distillation remain unimplemented.

`source_replay.py` audits final-block selection on frozen responses. It never executes multiple blocks to pick a successful one. Replay scores are counterfactual candidate-quality measurements; they cannot replace original repair-loop results because later feedback would have differed. Earlier strict-parser failures remain intact. The final-block parser permits explanatory snippets before the final complete C/WAT block.

Important audit: seed 11's invented codebook is `{000,011,101,110}`. Every word has even parity, so resetting encoded state between symbols is observationally indistinguishable there. Seeds 22, 33, 77, 88 and 99 expose cross-symbol state. See `artifacts/executable/protocol_state_audit.json`; retain the weak case but do not claim persistent-state generalization from it.

The subsequent subgoal-curriculum pilot has a frozen plan in `artifacts/executable/subgoal-curriculum/plan.json`. It compares direct media generation with an explicitly retrieved, independently verified text-only encoder. Primary seed 401 and secondary acquisition seeds 402/403 use mixed-parity codebooks. Text verification inverts the submitted bitstream and checks the recovered labels; it rejects separators, missing/extra bits and resets that alter the message. A saved AST comparison confirms the original audio/visual acceptance functions remain unchanged. The seed-401 direct audio control already succeeded after one repair, independently of any text reference. A separate prospective extension compares visual generation with the acquired audio encoder, with an unrelated DTMF reference, and without a reference. This measures source-library reuse; it does not update model weights.

The completed [subgoal pilot report](SUBGOAL_RESULTS.md) records the audio acquisition, unsuccessful visual reuse, two short-message text acquisitions with later buffer failures, and a failed targeted length-repair test. `--evaluation-profile bounded-lengths` is a separate invented-protocol benchmark: development includes a four-label input and the maximum valid length under the device limits; sealed messages cover other lengths. It preserves full raw inputs while summarizing long repair feedback. The default `short` profile and all earlier scores remain intact.

## Data, learning and controls

Every run records source snapshots/hashes, configuration, prompts, full responses, compilation, bytes, inputs, outputs and verdicts. New generation records also contain exact prompt/action token IDs and streamed partial responses. Earlier records are text-only. Failed programs remain available as trajectories and never become positive SFT targets under the same failed condition.

```sh
python -m executable.dataset artifacts/executable/runs/RUN --output artifacts/executable/datasets/DATASET --validation-seeds 33
python -m executable.train --data artifacts/executable/datasets/DATASET --model-manifest artifacts/executable/model-qwen3-4b-upstream-template.json --output artifacts/executable/adapters/ADAPTER --loss-policy assistant
python -m executable.experiment --preset v0.1 --model-manifest artifacts/executable/model-qwen3-4b-upstream-template.json --adapter artifacts/executable/adapters/ADAPTER --seeds 77 88 99
```

Split whole task seeds, keeping paired modalities together. `--kind` and `--modality` restrict positive training targets. `--include-repairs` adds correct code targets with failed-code/error context; prompt masking supervises only the final correct assistant response. Unverified prose diagnoses are not positive targets. `--distill-library` opts into verified library-assisted programs and rebuilds their synthesis prompt **without the reference**, so later no-library evaluation actually tests internalization. `--verified-replays` explicitly opts into unchanged source validated under SDK-v2; these records are marked as compiler-condition replays and not on-policy RL episodes.

`python -m executable.stress TRIAL` probes acquired invented-protocol programs on fresh single labels, all label pairs and a length grid within the device limits, plus an over-budget diagnostic when applicable. Stress findings are appended to the matching executable's library metadata. Known failures within the resource domain exclude a program from future positive SFT exports; the original trial reward is retained with the later audit attached. Old datasets/checkpoints are not silently rewritten. Passing sampled lengths does not prove C memory safety or correctness between samples. In particular, two text acquisitions passed their six short cases but failed long inputs through undersized buffers; the audited export retains five trajectories and produces zero positive targets.

Audit matching uses exact non-custom Wasm sections, so path-dependent debug metadata cannot hide a known failure after recompilation. This is not equivalence analysis for different executable code. Full binaries and their original SHA-256 identifiers remain unchanged for integrity and provenance.

Training refuses insufficient independent targets or contexts that would truncate a target. The small QLoRA entry point uses two trainable layers, rank eight, batch size one, gradient checkpointing, a conservative learning rate and a separate adapter directory. Base weights are never overwritten. RL training itself is not implemented; histories/rewards and new exact token trajectories support subsequent work.

Training also checks that chat serialization preserves the inference prefix and begins with the literal requested assistant target. The cached Qwen3 conversion inserts unrequested reasoning markers and now fails that preflight. The explicitly versioned upstream-template manifest above selects a licensed tokenizer-only overlay; it links the same numerical weights and leaves the original conversion intact. See the [serialization audit and repair-teacher study](DISTILLATION_RESULTS.md). The two historical oscillator/DTMF adapters used the affected conversion; their negative behavioral results remain recorded, with this additional format confound.

New training defaults to `--loss-policy assistant`, which excludes padding from the pinned upstream loss. The compatibility adapter checks the upstream function's source hash and passes an explicit loss to the existing training API; installed package files are unchanged. `--loss-policy stock` reproduces the historical inclusive bound, including one padding label for these shorter examples. Registered request-diversity controls retain stock behavior and record the actual label counts. See the [training study](REQUEST_DIVERSITY_RESULTS.md).

Four intended arms: A base/no library, B base/library, C adapted/no library, D adapted/library. Keep model revision, specifications, decoding, repair budget and independent messages matched. Record pass-at-one, repair success, truncations, prompt/output tokens, generation time, compilation/worker time, fuel, program size, output size and MLX memory. Concurrently annotated runs do not support fair generation-speed comparisons.

The first DTMF four-arm pilot is only one task seed. Its oscillator-only adapter lowered validation loss but did not improve DTMF success. That validation family is tiny and does not establish algorithmic generalization. Future transfer claims require untouched specifications, multiple training seeds, unrelated-library/curriculum controls and matched training-token budgets. A visual task supplied a DTMF source reference tests general code/timing exposure; it is weaker than transfer from an encoder using the exact same new protocol.

The completed visual pilot scored 0/2 both without a reference and with the DTMF reference (seeds 77/88, three candidates). A second 40-update adapter trained on oscillator targets plus the verified DTMF source with its reference removed. A matched greedy, single-candidate no-library check scored 0/1 for both base and adapted models: the base failed compilation, while the adapter produced audio with incorrect timing. Neither pilot establishes transfer or internalization. All trials and training provenance remain available in the journal.

## Learned versus explicit computation

The later [computational vocabulary and repair report](HIERARCHY_RESULTS.md) records verified model-authored palette → segment → pulse routines and failed full-controller composition. `--component` links a hash-checked dependency graph; `--component-only-output` constrains the candidate's visible output vocabulary. Optional `--clock-api-docs`, `--named-palette`, `--pulse-contract documented|checked` and `--pulse-subgoals` are distinct experimental conditions. Constant checks are compiler diagnostics, not runtime proofs. Original component bodies remain unchanged.

A separately labeled native bounded-repair baseline produced the first passing visual protocol controller and passed 24 fresh-message probes. It is not counted as neural-only success. Library listings and dataset exports retain its native origin; default SFT and on-policy RL exclude it. All failed neural controllers remain available. Corpus export hashes and training preflight now validate the actual frozen bytes and current known stress audits before weight updates.

| Element | Status |
| --- | --- |
| Program tokens and repair proposals | Pretrained code/instruction model; optional LoRA |
| Choosing arithmetic, variables and control flow in source | Model proposal; correctness checked externally |
| Numerical arithmetic, sine, loops and state updates | Conventional code compiled into guest Wasm, not neural function approximation |
| Compilation / assembly / execution | Conventional deterministic tools |
| Buffer formats, validation, WAV/PNG writing | Explicit host infrastructure |
| Benchmark definitions, numerical decoders, worked examples | Explicit evaluation/specification software |
| Repair budget, sealed stopping, current-program context, restart policy | Explicit controller policy |
| Program storage | External memory |
| Which reference to retrieve | Explicit experiment choice initially |
| New capability in weights | Must be established behaviorally; a loss decrease is insufficient |
| Visual pulse hierarchy | Source-preserving model-authored functions; explicit linking and selection |
| Audio pulse backend | Native register repair of failed model source; public carrier macros bound externally |
| Function-only acquisition driver | Trusted argument/return harness, excluded from whole-program model targets |
| Cross-modal completion observation | Trusted finish-call marker; separate from unchanged numerical/media decoders |
| Pretrained media generation | Absent |

## Prioritized next experiments

1. Freeze the robust interface and replicate the library effect across untouched seeds; separate parsing/boilerplate failures from semantic failures.
2. Replicate mixed-parity audio acquisition on untouched specifications, then test the **same** encoding/timing abstraction on held-out visual specifications. The seed-401 acquisition succeeded; the matched visual pilot showed no transfer advantage.
3. Compare full-program references with verified factored subroutines, relevant versus unrelated references, and sparse versus numerical/state feedback under matched budgets.
4. Measure internalization and adaptation separately: reproducing a known encoder without a library versus adapting its frequencies, durations, codebooks, lengths and modality.
5. Add length/input-class stress tests, compiler-optimization invariance and C undefined-behavior checks before treating a finite verified sample as a broad skill contract.
6. Compare C, assembly/WAT, instruction tokens and function-body bytes later. Pretraining exposure confounds intrinsic representation claims; use matched from-scratch controls or describe results as adaptation difficulty. Swiftdc alignment must match the chosen ISA.

The [literature review](../docs/LITERATURE.md) covers the architectural hypotheses and implementation-license audit. No paper implementation was copied into this subsystem.

## Dependencies and licenses

Saved evidence is under `artifacts/executable/licenses/`; installed distributions retain their notices. MLX/MLX-LM are MIT, Wasmtime Python is Apache-2.0 with LLVM exception, and Zig is MIT. Zig's WASI libc has Apache/MIT and third-party notices, including musl and permissive math code; those are preserved in `licenses/wasi-libc/`. The inspected upstream Qwen model licenses are Apache-2.0; exact conversion revisions and license/card hashes are in manifests. The older Qwen2.5 conversion cards have inconsistent base-model metadata versus their bodies, which remains documented rather than silently resolved.

Primary sources: [MLX-LM](https://github.com/ml-explore/mlx-lm), [Wasmtime Python](https://github.com/bytecodealliance/wasmtime-py), [Zig 0.14.1](https://github.com/ziglang/zig/blob/0.14.1/LICENSE), [Qwen3 model/license](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507), [Qwen2.5 Coder 1.5B](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct/blob/main/LICENSE), [Qwen2.5 Coder 7B](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct/blob/main/LICENSE). Generated program provenance is retained; decoder success does not establish source originality. Do not redistribute third-party weights/binaries without their accompanying notices.

The [repair-teacher distillation study](DISTILLATION_RESULTS.md) now demonstrates 8/8 verified visual controllers on a prospective fresh cohort versus 0/8 for the frozen model, using the same linked function vocabulary, followed by 192/192 in-domain stress checks. This follows an explicitly audited chat-template correction; the original failed adapter remains preserved. Retention, no-library generation and cross-modal transfer require further controls.

The [retention audit](RETENTION_RESULTS.md) flags possible audio trade-offs after visual adaptation. Its apparent echo improvement disappears under complete input-device documentation. Future prompts use the explicit `snapshot-v2` contract; historical comparisons and corpora are preserved, and paired adapted evaluations reuse stored baseline requests. Disk-full interruptions now preserve live token prefixes and can resume without rerunning completed proposals.

The selected-family retention replication is complete; its additional paired samples retain the concern rather than establishing stable accumulation. The [audio backend study](AUDIO_BACKEND_RESULTS.md) preserves four failed neural helper-acquisition conditions and a separately labeled native register repair that passed eight original probes and 60 fresh stress checks. This backend is provided infrastructure for controller-transfer tests, not a newly acquired neural audio primitive.

Repeated frame emissions now preserve individual PNGs while sharing identical payloads with APFS copy-on-write clones where supported. Every emission still consumes its original raw-output budget. Files have separate inodes and subsequent writes are private; ordinary PNG writing remains the fallback. Worker requests record the storage implementation hashes. Historical worker snapshots and results remain intact.

The [paired controller-transfer study](CONTROLLER_TRANSFER_RESULTS.md) tests eight new codebooks across audio and visual backends with a common pulse API. The audio implementation is explicitly native-assisted. Registered prompts, independent media decoders and a separate finish observation distinguish controller behavior from rendering. Library entries can carry that additional acceptance contract into replay; publication rechecks the original outputs before accepting it.

The [Morse controller study](MORSE_RESULTS.md) records 0/3 for 4B acquisition, 0/1 for a matched 7B code-model condition and a failed two-query literal-edit diagnostic. Its stronger punctuation/whitespace stress set was frozen before generation; zero accepted controllers means zero audited controllers, not successful stress coverage.

The controller study now isolates a substantial request-condition effect: on the same eight visual tasks, the fixed adapter passes 8/8 under its original formulation and 1/8 under the new formulation. Native byte-preserving relinking of those visual controllers produces 8/8 correct audio programs, while neither neural arm passes any primary audio task. This demonstrates source-level reuse through the common guest API; robust neural selection and cross-modal transfer remain unestablished.

Later Morse diagnostics supply exact public lookup data, actual rejected-argument state, helper source visibility and diagnosis-first prompting. Lookup binding improves compilation, but no completed condition yet passes media acceptance. Failure-only guest logging preserves valid PCM/completion output; it does not supply an encoder or change the media decoder. The [request-diversity study](REQUEST_DIVERSITY_RESULTS.md) holds computational targets fixed across two seeds and includes an example-order-controlled follow-up. All four mixed-formulation checkpoints pass 24/24 observed diagnostic requests, including audio despite visual-only training targets; both single-formulation controls pass 0/8 audio requests. These are controller results with supplied renderers and fixed three-bit topology. The broader Morse diagnostic yields **0/7 policies**, limiting the transfer claim. Fresh-codebook evaluation is complete: all four mixed-request adapters pass 24/24, the single-request controls pass 12/24 and 10/24, and the base passes 0/24. Eight reserved codebooks are paired across three request conditions. Retention is complete (108 requests) and still flags interference: adapter totals4–7/18 versus base 7/18 on selected historical requests. The Morse repair/restart comparison is complete at0/7 in each arm, despite28 additional proposals.

On the completed reserved fresh cohort, all four mixed-formulation checkpoints pass 24/24; their single-formulation controls pass12/24 and 10/24, and the unmodified model 0/24. Both order-controlled comparisons are complete. A separate [byte-representation audit](BYTE_REPRESENTATION_RESULTS.md) finds that 104 published raw binaries reduce to 16 debug-excluded fingerprints; debug sections embed trial paths. Library observations must not be counted as distinct acquired skills. Raw IDs, executables and results are preserved, and compiler/training representations remain unchanged.


The [registered word-length diagnostic](TOPOLOGY_RESULTS.md) tests explicit versus neutral wording and three-bit, four-bit and variable-length codewords with the same supplied numerical routines. It keeps the historical verifiers and all trained weights unchanged. Preflight passed 106 tests and 6 native boundary cases. The complete 160-trial result is 30/32 and 29/32 for mixed-request models versus 6/32 and 13/32 for single-request controls and 2/32 for the base. Both mixed models pass 8/8 variable-length requests; source helpers remain supplied.


The [project evidence inventory](../docs/RESEARCH_STATUS.md) distinguishes the numerical-core and executable-system tracks and records all eight research requirements, supplied computation and remaining controls.


The [registered Morse argument-role comparison](MORSE_ROLE_RESULTS.md) is running with 21 new one-proposal conditions and 7 reused original controls. It changes only prompt naming and the explicitness of already specified carrier/duration roles, while preserving backend, public data, messages, decoder and sampler. 109 preflight tests passed; no new weight updates are involved.
