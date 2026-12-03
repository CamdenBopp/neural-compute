# Neural Compute

Neural Compute investigates whether a model can acquire a computational routine in one medium and reuse it in another. The executable experiments train a small code model to generate C, compile it to WebAssembly, and verify its audio and visual output. A separate MLX track studies learned numerical primitives and composition.

[Visual patch renderer: equal-budget color and outline experiment](visual/outline-plans-v1/README.md)

[6,000-sentence speech checkpoint, listening samples and evaluation](speech/six-thousand/README.md)

[DECtalk-trained voice, listening samples and spoken replies](speech/README.md)

**First public research snapshot.** On eight matched tasks the frozen code model passed one audio task and zero visual tasks. Two audio-trained adapters each passed five audio tasks. They passed one and three visual tasks, respectively. Software supplies the runtime, output devices and verifier. Generalization varies across training seeds.

[Listen to a verified model-generated signal](examples/verified-signal/audio.wav) · [Download the MLX adapters](https://huggingface.co/cebopp1/neural-compute) · [Matched results](artifacts/executable/audio-visual-library/width-curriculum-1/paired-audio/RESULTS.md) · [Literature review](docs/LITERATURE.md)

## Learned resonance and auditory feedback

The same learned resonance kernel generated sound and estimated its controls from measured harmonics. The inverse fit recovered 192 of 192 synthetic pitch and bandwidth extrapolation cases. The archive also compares recorded words with no-TTS synthesis from learned controls and reports the remaining error on held-out word types. [Results, negative controls and reproducible code](experiments/resonance-feedback-v1/README.md)

## Speech verification and repair

A 50-sentence benchmark compared connected words, fixed mild settings and an automatic selector. They passed the word and join checks on 1, 5 and 8 clips. A blind listening check exposed within-word artifacts and final intonation that those scores missed. The release includes the reward, verifier, model source, full text and score replay, and a workflow for rerunning the study with authorized audio. [Speech methods, failures, and reproduction](experiments/speech-verification-v1/README.md)

The standalone voice repaired 59 of 85 controlled substitutions using a sound generated in a different sentence. On spontaneous errors, ranked whole-word regeneration recovered 5 of 24 familiar words and regressed 4 of 24 correct controls. A conservative post-edit check recovered one familiar word and preserved every correct control. [Pronunciation repair methods and score audit](experiments/standalone-pronunciation-repair-v1/README.md)

## Editable 3D parts and streamed shape completion

CAD experiments produced resizable mounting plates and recovered missing dimensions through an interactive clarification loop. A separate depth-to-3D model trained on 3,802 credited meshes from nine collections. The latest training improved hidden-surface overlap on fresh and earlier test objects. [Results, limitations, samples and replay](experiments/streamed-3d-v1/README.md)

## Verified audio envelope transfer

An image-derived routine library recovered 72 of 72 requested gain envelopes on two carriers per task. Matched search controls recovered 5 of 72. A listening check exposed why exact byte recovery had overstated the earlier audio claim. [Results, failed approaches and replay](experiments/acoustic-envelope-transfer-v1/README.md)

## Cross-modal repair experiments

A bend learned from 128 grayscale drawings recovered 245 of 432 curved audio tracks, matching the exact mathematical bend. Follow-up experiments tested which track to edit, when to leave it alone and how to verify the result from the waveform. [Release, results and replay instructions](experiments/cross-modal-repair-v1/README.md)

## Learning to choose repairs

The repair-selection-v1 release includes 23 studies on visual transfer, repair selection and learning from withheld audio measurements. A selector trained on within-recording error ranks recovered 121 of 144 crossing tracks, matching the true-label training arm on the 18-source cohort. [Results, limitations and replay](experiments/repair-selection-v1/README.md)

## Acoustic track experiment

On 15 held-out environmental recordings, fitting background and sweeps together reduced unmatched predictions from 45 to 5 while recovering 56 of 75 injected sweeps, down from 59. The release includes the original clips, frozen weights, per-recording decisions and replay instructions. [Experiment and results](experiments/acoustic-tracks-v1/README.md)

## Replay the released executable

On Apple Silicon with Python 3.12, run these commands from this checkout.

```sh
python3.12 -m venv .venv-executable
.venv-executable/bin/pip install -r executable/requirements.lock
PYTHONPATH=. .venv-executable/bin/python examples/verified-signal/replay.py
```

The independent decoder should recover `BBAC`. The replay checks the WAV against the recorded bytes. The example includes model-generated C, compiler IR, assembly, the sandboxed executable with its debug sections removed, and notices for the linked runtime. This public snapshot includes source, research reports and selected results. Some historical report links refer to larger local experiment archives.

## Numerical experiments


A small MLX research sandbox for reusable numerical computation on Apple Silicon.
The numerical networks and bounded intent classifier train locally. The separate
vowel-label experiment uses macOS's stock speech voice as teacher software.

Try the current bounded language interface with the installed environment:

```sh
cd ~/neural-compute
.venv/bin/python neural_compute.py "generate a 440 Hz tone that gradually fades out for 2 seconds" --output artifacts/my-tone
.venv/bin/python neural_compute.py "generate a fading image with 8 cycles at 256 pixels with decay 5" --output artifacts/my-image
afplay artifacts/my-tone/output.wav
open artifacts/my-image/output.png
```

The numerical operators and a tiny intent classifier are learned. Numeric
parsing, graph decoding, coordinates and file encoding are explicit software.
The stock macOS voice used for the separate vowel-label experiment is pretrained
teacher software; it is not part of numerical/media inference.

## Setup and run

```sh
cd ~/neural-compute
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python experiment.py
python composition.py
afplay artifacts/tone.wav
afplay artifacts/fading-tone.wav
open artifacts/pattern.png artifacts/fading-pattern.png
```

The existing `.venv` already has these dependencies installed. MLX requires a
supported Apple Silicon macOS installation; measured software versions are
recorded in each metrics file.

`experiment.py` trains the 1 → 64 → 64 → 1 tanh network (4,353 parameters)
on random sine samples for 3,000 steps. It saves weights, reloads them, evaluates
10,001 independent grid coordinates, and generates two seconds of 440 Hz audio
and a 512 × 512 diagonal grayscale pattern using the same weights.

`composition.py` loads those sine weights and independently trains two more
networks: multiplication on [-1, 1]² and exponential decay on [0, 6] (normalized
to [0, 1] as network input). It manually composes the networks into
`multiply(sine(phase), decay(rate × elapsed))`. No composite examples appear in
training. It evaluates nine combinations of frequency and decay rate plus a
spatial image, and generates a fading tone and fading pattern.

Sine and exponential library functions supply training labels and evaluation
references only. `primitives.py` contains inference and media adapters, with no
analytic sine or exponential implementation. Python supplies phase wrapping,
time/spatial coordinates, intermediate clipping, routing, PCM encoding and PNG
encoding. Linear layers still use ordinary arithmetic, including multiplication.
Those first two experiments test learned function approximation and manually
composed reuse. The routing experiment below adds learned operation selection.
None demonstrate exact arithmetic, algorithm discovery, modality understanding,
or generalization outside trained domains.

## Outputs and accuracy gates

Outputs go to `artifacts/` by default:

| File | Contents |
| --- | --- |
| `compute.safetensors` | Learned sine weights |
| `multiply.safetensors`, `decay.safetensors` | Independently learned primitive weights |
| `tone.wav`, `fading-tone.wav` | Mono 44.1 kHz, 16-bit, two seconds; amplitude limited to about one quarter full scale |
| `pattern.png`, `fading-pattern.png` | Grayscale images |
| `metrics.json`, `composition-metrics.json` | Accuracy, baselines, configuration and environment |

Both scripts exit unsuccessfully if RMSE reaches 0.01 or maximum error reaches
0.05 on any gated evaluation. Sine also checks its periodic seam (< 0.05), exact
checkpoint reload agreement, and FFT peak (440 Hz ± 0.5 Hz). Gates are deliberately
coarse starter tolerances, not audio fidelity guarantees; seam discontinuity can
produce harmonics. The grid tests interpolate the trained scalar domains.
Composition holds out expressions, not the underlying domains of their inputs.

Run another seed with a separate artifact directory:

```sh
python experiment.py --seed 43 --output artifacts/seed-43
python composition.py --seed 43 --output artifacts/seed-43
```

Regenerate and evaluate saved weights without training:

```sh
python experiment.py --checkpoint artifacts/compute.safetensors --output artifacts/reloaded
python composition.py --load
```

Use `--steps N` to change training duration. A short run may fail accuracy gates;
that failure is intentional. Reports always expose measured error.

## Initial measured results

All three seeds passed the stated gates at 3,000 steps per primitive on this Mac.
These are three initial trials, not a statistical reliability guarantee.

| Seed | Sine grid RMSE | Worst composed audio RMSE | Composed image RMSE |
| --- | --- | --- | --- |
| 42 | 0.000789 | 0.005952 | 0.003314 |
| 43 | 0.002788 | 0.006106 | 0.002485 |
| 44 | 0.005846 | 0.009557 | 0.005321 |

Each seed passed nine composition cases (110, 440 and 997 Hz crossed with decay
rates 0.5, 2 and 5). The seed-42 sine WAV and PNG were byte-identical after loading
the saved checkpoint in a fresh process. Media headers/dimensions were verified.
Saved composition weights were also evaluated in a fresh process without training.
See `artifacts/validation.json` and each run's metrics for the recorded evidence.

## Next research gates

1. Tighten primitive precision, periodic seams and whole-media accuracy.
2. Extend the initial operator catalogue to broader domains and expression structures.
3. Improve the held-out sequence inference benchmark below. Feed-forward
   composition currently fails, task-time latent fitting is incomplete, and
   exhaustive search is the reliable baseline only within the bounded grammar.
4. Extend the machine-code and trace ablations below to more programs and builds;
   currently neither helps the tested numerical baseline.
5. Extend recurrent computation beyond running sums and language conditioning
   beyond the current synthetic positive-request grammar.

General graph discovery, unrestricted language conditioning, connected speech and
generalized multimodal generation remain research work. Bounded language
conditioning, periodic vowel resynthesis, sequence inference, machine-code and
recurrent-state experiments are implemented below.

## Learned operation selection from demonstrations

```sh
python learn_routing.py
python learn_routing.py --load
python render_routed.py
python -m unittest test_routing -v
```

An 8,836-parameter set encoder receives numerical `(a, b, output)` demonstrations
and selects sine, multiplication, decay, or rejection. It never receives an
operation name or ID as input. Supervised training labels identify the three
known operations; a fourth label rejects mismatched input/output pairs. Only
individual operations appear in training, never composite expressions.

All expert inputs and outputs use [-1,1]. The frozen sine expert computes
approximately `sin(pi*a)` using phase `a/2`, multiplication computes `a*b`, and
decay approximates `exp(-3*(a+1))`. Both unary operations ignore `b`. An executor
evaluates the experts and hard-gates the result with the selector's choice.
Python supplies graph topology, register references, clipping and media adapters.
The selector identifies operations; it does not invent graphs or new functions.

The benchmark evaluates 111 untrained graphs: all 39 operation chains of lengths
1–3, 24 sampled chains each at lengths 4 and 8, and 24 branching graphs with six
nodes. Comparators use explicit correct routing, an untrained selector forced to
choose an expert, and a deliberately wrong mapping. Reports distinguish routing
success from numerical error accumulation; the latter is substantial for some
deep graphs. Per-graph errors and counts meeting RMSE < 0.01 / maximum error <
0.05 are recorded even when routing succeeds. Deep-graph accuracy is exploratory
and does not control the routing benchmark's exit code.

The first selector classified shuffled input/output pairs too confidently. That
baseline is preserved in `artifacts/routing-v1/`. The revised training shuffles
outputs within a demonstration set, preserving the marginal distribution while
breaking correspondence, and trains rejection explicitly. This reduces the
distribution shortcut. It does not establish reliable rejection of every unknown
operation. Training uses support sets of 4, 8 and 16 examples; evaluation also
tests 32 and checks invariance to demonstration order.

`artifacts/routing/routing-metrics.json` records training and independent test
results; `routing-metrics-reloaded.json` records saved-weight evaluation.
`demonstrations.json` contains only numerical examples and graph register
references. `render_routed.py` consumes it and saved weights without importing
training targets or analytic sine/exponential functions. The default request
renders the fading tone/pattern; other graphs can consume the same coordinates.

Repeat with independent selector and primitive seeds:

```sh
python learn_routing.py --seed 43 --primitives artifacts/seed-43 --output artifacts/routing-seed-43
python learn_routing.py --seed 44 --primitives artifacts/seed-44 --output artifacts/routing-seed-44
```

With eight examples, the revised selector achieved supported-operation accuracy
of 100%, 100% and 99.96% for seeds 42–44; shuffled-pair rejection was 99.46%,
99.48% and 99.58%. All three runs passed routing/media gates. Saved-weight
evaluation reproduced metrics, and standalone rendering reproduced media bytes.

## ARM64 corpus and matched machine-code ablation

```sh
python build_machine_corpus.py
python machine_ablation.py
python machine_ablation.py --load
python trace_ablation.py
python trace_ablation.py --load
```

The corpus contains 108 compiled C functions `a*x+b` and `a*x*x+b` with bounded
int32 inputs. It records original C, ARM64 bytes and disassembly, native outputs,
and instruction execution states. All 3,456 program/input pairs agree between
native execution, Unicorn emulation and an independent mathematical reference.
The traces cover 11,712 instructions, recording x0–x15, SP and NZCV before each
instruction and final integer state. This is a deliberately small straight-line
corpus, not general binary execution coverage.

Twelve of 54 coefficient pairs are held out across both expression families:
84 training programs and 24 test programs. Training uses even-valued input
coordinates only. Each minibatch has four numerical demonstrations and a
distinct query. The strict test uses held-out programs at odd coordinates with
four even-coordinate demonstrations. Thus it tests few-shot adaptation to
unseen programs and queries; test-program demonstrations are intentionally
provided and are not training updates.

The three ablation variants share architecture, random initialization, example
schedule, optimizer and 5,000-step budget. They receive numerical demonstrations,
raw machine bytes, or both; inactive inputs are constant-masked. No source code,
function names, coefficient metadata, disassembly labels or trace states enter
these regressors. Outputs use one fixed scale of 6,000. Reported RMSE below is
normalized; reports also expose error in original integer units. None are exact
integer execution models.

| Seed | I/O only | Code only | Code + I/O |
| --- | --- | --- | --- |
| 42 | 0.01195 | 0.03492 | 0.01669 |
| 43 | 0.00683 | 0.03449 | 0.02783 |
| 44 | 0.01336 | 0.01701 | 0.01528 |

**Raw machine-code inputs did not improve the numerical baseline in any of these
three trials.** This is a negative result for this representation, corpus and
training setup, not evidence that machine-code supervision can never help.

The trace ablation adds an auxiliary decoder for w0, w8 and w9 across up to eight
instruction/final states. It compares output-only training, correct state
supervision and a control using states from other training programs. All use
code + I/O, the same architecture and primary minibatches, and auxiliary loss
weight 0.1 when active. Padding is masked; held-out programs and odd-coordinate
traces are never auxiliary training targets. Final-output inference needs no
trace targets or trace decoder execution.

| Seed | Output only | Correct traces | Shuffled traces |
| --- | --- | --- | --- |
| 42 | 0.01669 | 0.02320 | 0.02617 |
| 43 | 0.02783 | 0.02899 | 0.02786 |
| 44 | 0.01528 | 0.01948 | 0.01755 |

**This auxiliary state loss also failed to improve held-out final outputs.**
All checkpoint reload checks passed. Artifacts include compiler/version
provenance, dataset hashes, full metrics and compressed execution trajectories.

## Recurrent computational state

```sh
python recurrent.py
python recurrent.py --load
python recurrent.py --architecture linear
python recurrent.py --architecture linear --load
python -m unittest test_routing test_machine_code test_recurrent -v
```

The GRU learns a running sum from prefix-sum labels on lengths 4, 8 and 16, with
inputs uniform in [-0.05,0.05]. Its hidden state persists across chunks. It is
tested at lengths up to 256, with random, positive-only, alternating and
cancellation sequences. Length and distribution extrapolation are separate
measurements; success at training lengths does not imply reliable long sums.

The linear alternative learns two coefficients in `h_next = w_h*h + w_x*x`
from random initialization and the same examples. Its explicit linear recurrence
is a strong arithmetic prior; this is an architecture comparison with different
parameter counts (2 versus the GRU's 3,329), not a matched-capacity ablation.

| Seed | GRU RMSE at length 16 | GRU RMSE at length 256 | Linear RMSE at length 256 |
| --- | --- | --- | --- |
| 42 | 0.000781 | 0.136663 | 0.000018 |
| 43 | 0.000736 | 0.130447 | 0.000011 |
| 44 | 0.000673 | 0.156354 | 0.000008 |

These rows use independently generated zero-mean random sequences. The learned
linear weights approach [1,1]; they are not set to those values. Both
architectures passed training-length accuracy, serialization and state-carry
checks. Full stress cases, including sums outside the possible training range,
remain in each `recurrent-metrics.json`. Architectural structure substantially
improved this particular learned computation.

## Inferring operation sequences instead of supplying them

```sh
python learn_composer.py
python evaluate_latent.py
python infer_program.py --method search
python infer_program.py --method neural --output artifacts/inferred-neural.json
python infer_program.py --method latent --output artifacts/inferred-latent.json
```

The last two methods may fail the support-fit check; their candidates and
residuals are saved for inspection. The default inference method is explicitly
conventional exhaustive search, with frozen neural operators as its evaluator.
The standalone inference script imports no analytic training target functions.

The grammar is a chain `v <- op(v, original_y)` with a supplied length of 1–3.
Operation tokens represent sine, multiplication and decay. A set encoder receives
numerical task demonstrations and the requested length, and predicts operation
tokens. It is trained on 21 sequences. Eighteen sequences containing withheld
adjacent pairs `(sine,decay)`, `(multiply,sine)` or `(decay,multiply)` are never
training programs. All individual tokens and all sequence lengths occur in
training. The network learns which tokens to select; it does not infer arbitrary
register wiring or program length.

Despite 99.4%–100% exact sequence accuracy on new examples of seen programs, the
feed-forward composer performed poorly on withheld combinations. This is a
negative compositional-generalization result, not a successful learned compiler.

An alternative optimizes 3 × length latent logits per restart against each new
task's numerical support examples. Frozen expert networks form a differentiable
supernetwork. After 400 optimization steps with eight random starts, gates are
discretized; the best hard program is chosen by support residual and evaluated
on separate queries. Soft mixtures cannot count as discrete solutions. No expert
weights are updated, but this approach does perform task-time optimization.

The paired comparison below uses identical held-out tasks for all methods: 144
tasks per seed, 16 support examples and 512 independent query points each. The
random control selects the best of the same eight initial hard candidates.
Search enumerates all 9 or 27 possibilities, depending on chain length.

| Seed | Feed-forward exact sequences | Latent fitting | Random candidates | Exhaustive search |
| --- | --- | --- | --- | --- |
| 42 | 2.08% | 66.67% | 34.03% | 100% |
| 43 | 4.17% | 67.36% | 34.03% | 100% |
| 44 | 3.47% | 69.44% | 29.17% | 100% |

Exact sequence recovery does not imply exact numerical output. On these paired
queries, mean RMSE under exhaustive search was 0.00488, 0.00368 and 0.00918,
matching explicit correct-sequence execution. The operators' approximation
errors remain the limiting factor once a correct sequence is found. Full
functional accuracy and comparator errors are in each `latent-metrics.json`.

Repeat with paired selector/primitive seeds:

```sh
python learn_composer.py --seed 43 --primitives artifacts/seed-43 --output artifacts/composer-seed-43
python evaluate_latent.py --seed 43 --primitives artifacts/seed-43 --composer artifacts/composer-seed-43/composer.safetensors --output artifacts/latent-seed-43
```

The neural planner, task-time latent optimizer and exhaustive search are distinct
capabilities. None constitutes unrestricted algorithm invention, and the 39
possible programs form a deliberately small search space.

## Video from the same numerical primitive

```sh
python render_video.py
open artifacts/moving-pattern.mp4
```

This uses the existing sine checkpoint to evaluate space/time coordinates,
encoding 48 frames at 256 × 256 and 24 fps. FFmpeg and ffprobe must be on PATH
(they are available on this Mac). The script verifies decoded frame count,
dimensions and changing frame checksums, and records the checkpoint hash. It
also writes a PNG preview. Audio, still images and video reuse the same scalar
network weights; Python defines coordinate interpretation and wrapping, and
FFmpeg encodes the pixels. Motion understanding is not learned.

Run all contract/regression checks after generating the artifacts:

```sh
python -m unittest discover -v
```

## Expanded primitive library

```sh
python train_library.py
python train_library.py --load
```

The library now covers the initial operation catalogue with explicit bounds:

| Operation | Implemented scope |
| --- | --- |
| Addition | Two learned linear weights; two bounded real inputs |
| Multiplication | Original tanh MLP on [-1,1]² |
| Sine | Original phase-coordinate network with software wrapping |
| Exponential | Decay `exp(-x)` for x in [0,6] |
| Interpolation | Learned scalar interpolation between two bounded values |
| Convolution | Learned three-tap valid 1D convolution, including kernel reversal |
| Rotation | Composition of learned sine, multiplication and addition |
| Noise | Learned truncated-normal quantile transform of external uniform entropy |
| Integration | Learned linear recurrent prefix sum of supplied increments |

Four new networks learn addition, interpolation, convolution and normal
quantiles independently, with no combined media examples. Training includes
domain boundaries and a decaying learning rate. After one of the initial
6,000-step seed trials missed the maximum-error gate, the budget was increased
to 12,000; those earlier results remain in `artifacts/library*-v1/`.

| Seed | Interpolation RMSE | Convolution RMSE | Normal quantile RMSE |
| --- | --- | --- | --- |
| 42 | 0.000659 | 0.003077 | 0.003551 |
| 43 | 0.000790 | 0.002834 | 0.003664 |
| 44 | 0.000650 | 0.002790 | 0.003774 |
| 45 | 0.000695 | 0.003210 | 0.004160 |

Quantile errors use the normalized [-1,1] training output; multiply by 3.090232
for normal-variate units. Normal tails are truncated at the .001/.999 quantiles.
Entropy comes from a conventional seeded RNG and is not learned. All four seeds
passed RMSE < 0.01 and maximum error < 0.05 for new primitive tests. Seed 45 is an
additional new-primitive initialization check and reuses seed-42 base/integrator
weights; seeds 43/44 use their corresponding base/integrator models.

Artifacts demonstrate resampled audio, filtered noise, rotation, bilinear image
sampling and streamed integration using independently learned weights. Full
rotated-pattern image RMSE was 0.1091, 0.0799 and 0.2040 for seeds 42–44. These
image results are **not precision graphics**: small coordinate errors shift the
high-frequency pattern, and boundary disagreements can cause large pixel errors.
Arithmetic and whole-media metrics are reported separately rather than hiding
the accumulated error.

## Bounded learned language conditioning

```sh
python train_language.py
python train_language.py --load
python neural_compute.py "generate a steady 660 Hz tone for 0.5 seconds"
python neural_compute.py "make a fading pattern with 5 cycles at 128 pixels"
```

The current intent network has 340 parameters. Additive token evidence feeds
separate heads for media (audio/image/unsupported) and envelope (steady/fading).
It is trained on synthetic requests and ordinary defaults, with **all fading
image requests withheld**. Numeric literals become `<num>` for neural input;
the strict software parser extracts Hz, seconds, cycles, pixels and `decay N`.
Unknown words are ignored by the additive model, and the interface separately
rejects excessive unknown vocabulary, negation, unsupported tasks, conflicting
units and invalid numeric bounds.

An initial shared nonlinear encoder classified none of the withheld fading
images correctly. The additive model supplies a stronger compositional prior.
Zero initialization avoids arbitrary random token contributions in unseen
combinations; the embedding weights remain learned from examples. No pretrained
language model or general linguistic reasoning is claimed.

The additive classifier achieved 100% structured intent accuracy on seen
phrasings, all 96 withheld fading-image phrasings, 128 requests from new templates,
and six unsupported paraphrases across seeds 42–45. These are small synthetic
sets, not a general-language benchmark. The deployment interface also requires
minimum category confidence 0.8. Some correct but low-confidence predictions are
refused: fresh-process accepted/correct runtime coverage on withheld fading
images was 95.83%, 87.50% and 90.62% for seeds 42–44, with no incorrect accepts in
those sets. Runtime coverage and classifier accuracy are both recorded.

Accepted requests choose an explicit graph decoder, which evaluates the existing
learned sine/decay/multiplication networks. Audio checks verify requested pitch,
duration and decay; image checks verify dimensions and amplitude decay. This is
a bounded learned conditioning baseline, not arbitrary text-to-image, music or
speech generation. Manifest files record the request, inferred intent and weight
hashes beside every output.

## Periodic vowel-like resynthesis

```sh
python train_vowels.py
python train_vowels.py --load
python vowel_synthesis.py "ah eh ee oh oo" --pitch 180 --duration 0.3
afplay artifacts/vowel-render/vowels.wav
```

Five short stock-voice utterances are generated locally with macOS `say`. The
software selects a high-energy voiced region, estimates its period, averages
eight cycles and normalizes/resamples a cycle. These extracted periodic cycles
are the labels, rather than full recorded utterances or phoneme-aligned speech.
The cached AIFF sources, extraction metadata and hashes are retained locally.

A 640-parameter learned linear head combines 64 sine/cosine harmonic pairs
supplied by the original learned sine network. No analytic sine implementation
is called by the waveform inference module. The renderer composes these learned
waveforms with learned interpolation for amplitude ramps and learned
multiplication for envelopes. Software supplies phase, token order, timing and
silence gaps. macOS speech is used only when constructing training labels.

| Seed | Worst token reconstruction RMSE | Minimum magnitude-spectrum similarity |
| --- | --- | --- |
| 42 | 0.013422 | 0.99935 |
| 43 | 0.018490 | 0.99855 |
| 44 | 0.014782 | 0.99905 |

All runs passed the stated periodic reconstruction gates at independent phase
coordinates and exact checkpoint reload checks. Render tests verify WAV timing
and periodicity at the requested pitch. These checks do **not** establish
perceived vowel identity or intelligibility. Changing pitch also moves spectral
formants, and this model has no consonants, learned phoneme alignment, prosody,
connected words or general text-to-speech ability.

## Reproduce the complete bounded experiment suite

```sh
# Reevaluate saved weights, regenerate demos and rerun all tests:
python run_experiments.py --seeds 42,43,44 --reuse

# Retrain all selected models and rebuild the native corpus:
python run_experiments.py --seeds 42,43,44
```

The runner retains command lines, dependency status, per-stage logs, runtime
source hashes and a final report in `artifacts/runs/`; `latest-run.json` points
to the latest results. It verifies that runtime source did not change during the
run. Seed 42 supplies the standard regression fixtures and must be included;
individual experiment scripts can run other seeds. `--reuse` reevaluates loaded
weights with current code rather than accepting an old metrics file as proof.
Missing checkpoints are trained. A failed stage is preserved and its dependent
stages are skipped explicitly, while independent experiments continue.

An operationally successful run can contain negative scientific results. Green
execution does not imply that machine code helped, the feed-forward composer
generalized, or unrestricted multimodal generation was achieved.

The training loop follows the official
[MLX optimizer documentation](https://ml-explore.github.io/mlx/build/html/python/optimizers.html).
Related work: [SIREN](https://www.vincentsitzmann.com/siren/) and
[DeepMind CLRS](https://github.com/google-deepmind/clrs).
