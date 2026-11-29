# Literature review for neural-compute

Reviewed 24 November 2026. This is a research assessment and proposed experimental protocol. It does not change the architecture, replace baselines, or report new training results.

## Main assessment

The strongest common direction is **learning how to organize computation while making the execution assumptions explicit**. The papers support several distinct mechanisms: selecting supplied operations, predicting intermediate results, repairing failed programs, searching a learned latent space, learning a reusable vocabulary, and compressing solutions into hierarchical libraries. These mechanisms should be tested separately before combining them.

NLI is the closest match to learning a computational vocabulary and a shared neural executor. NPI is the closest match to a shared controller with persistent program memory, arguments, calls and learned return decisions. CrossBeam supplies the clearest model for selecting operands from a growing collection of computed values. ExeDec and SED motivate subgoal prediction and repair. LPN and DSR show two different ways to spend computation on a task at inference. DreamCoder addresses the growth of reusable abstractions. DDSP and SIREN address structured numerical representation and output generation rather than autonomous program construction.

None of these papers establishes the entire intended system: a shared, precise computational core that discovers abstractions, selects registers, adapts its execution length, repairs mistakes, and transfers computational knowledge between audio, images and other domains. Several demonstrate parts of that system under substantially different supervision and execution assumptions. Their benchmark scores are not directly comparable.

## Sources, versions and review coverage

The review used complete PDF texts, rather than abstract summaries, including embedded appendices and supplementary methods, proofs, ablations and implementation details. Critical result tables were also rendered and inspected visually. References below use the paper's printed section/table labels; PDF page numbers are identified explicitly where needed.

| Short name | Exact document reviewed | PDF pages | Additional coverage |
| --- | --- | ---: | --- |
| NLI | [Gradient-Based Program Synthesis with Neurally Interpreted Languages, v1](https://arxiv.org/pdf/2604.18907v1), Macfarlane et al., ICLR 2026 | 26 | Appendices A-I: data, baselines, hyperparameters, temperature ablation, program supervision, code examples, reuse regularizer |
| ExeDec | [ExeDec: Execution Decomposition for Compositional Generalization in Neural Program Synthesis, v2](https://arxiv.org/pdf/2307.13883v2), Shi et al., ICLR 2024 | 30 | Appendices A-L: DSLs, splits, beam search, aligned attention, training, step accuracy, failure cases, prompts, proposed hierarchy |
| SED | [Synthesize, Execute and Debug: Learning to Repair for Neural Program Synthesis, v2](https://arxiv.org/pdf/2007.08095v2), Gupta et al., NeurIPS 2020 | 13 | Appendices A-D: architectures, training, grammar, search and mutations |
| CrossBeam | [CrossBeam: Learning to Search in Bottom-Up Program Synthesis, v1](https://arxiv.org/pdf/2203.10452v1), Shi et al., ICLR 2022 | 17 | Appendices A-E: encoders, DSL, larger search budgets, wall-clock comparisons, logic tasks |
| LPN | [Searching Latent Program Spaces, v3](https://arxiv.org/pdf/2411.08706v3), Macfarlane and Bonnet, NeurIPS 2025 | 58 | Appendices A-I and checklist; training/search ablations, composition failures, algorithms, priors, architecture and compute accounting |
| Neural Programmer | [Neural Programmer: Inducing Latent Programs with Gradient Descent, v3](https://arxiv.org/pdf/1511.04834v3), Neelakantan et al., ICLR 2016 | 18 | All operation definitions, training details, comparisons and template appendix; identified through the [requested Google Research page](https://research.google/pubs/neural-programmer-inducing-latent-programs-with-gradient-descent/) |
| NPI | [Neural Programmer-Interpreters, v4](https://arxiv.org/pdf/1511.06279v4), Reed and de Freitas, ICLR 2016 | 13 | Appendix program library, execution trace, stronger addition baselines and length generalization |
| DreamCoder | [DreamCoder: Growing generalizable, interpretable knowledge with wake-sleep Bayesian program learning, v1](https://arxiv.org/pdf/2006.08381v1), Ellis et al., 2020 | 22 | Also [author-hosted manuscript with supplement](https://www.cs.cornell.edu/~ellisk/documents/dreamcoder_with_supplement), 68 PDF pages: S1-S4, including library-learning proofs, search, recognition objective, hyperparameters and software architecture |
| DSR | [Deep symbolic regression: Recovering mathematical expressions from data via risk-seeking policy gradients, v4](https://arxiv.org/pdf/1912.04871v4), Petersen et al., ICLR 2021 | 26 | Appendices A-G: sampling algorithms, gradient proof, baseline tuning, constants, noise, benchmark variations and runtime |
| DDSP | [DDSP: Differentiable Digital Signal Processing, v1](https://arxiv.org/pdf/2001.04643v1), Engel et al., ICLR 2020 | 19 | Appendices A-D: signal decomposition, network details, perceptual loss, parameter counts, evaluation and limits |
| SIREN | [Implicit Neural Representations with Periodic Activation Functions, v1](https://arxiv.org/pdf/2006.09661v1), Sitzmann et al., 2020 | 35 | Embedded supplementary material §§1-10: initialization derivation, derivatives, PDEs, image priors, audio/video and hypernetworks |

Two naming corrections matter: “Neural Language Interpreter” is the NLI architecture, not the paper's title; the supplied LPN identifier is titled *Searching Latent Program Spaces*. The Neural Programmer PDF says ICLR 2016; the arXiv abstract's comment has an inconsistent 2015 label.

The author-hosted DreamCoder supplement is explicitly marked **draft in progress**, with a different title and some different dataset counts from the requested arXiv manuscript. Its algorithmic details are identified as supplementary-draft material below; quantitative claims attributed to arXiv v1 are not silently merged with its differing experimental protocol. The later PLDI title is also different. This review is pinned to the supplied arXiv paper plus the identified supplement, not a claim that all published variants are identical.

Downloaded PDFs, extracted full texts, source URLs, hashes, inspected pages and license evidence are retained in [the source ledger](../artifacts/literature/20261124/REVIEW_LEDGER.json). The review did not reproduce the authors' experiments or audit their complete implementation code. Linked audio/video demonstrations were not independently assessed by listening or playback; perceptual claims remain author-reported. An unavailable or unverified separate supplement/repository is not treated as reviewed evidence.

## Where neural-compute currently stands

These are local observations, separate from published findings. The existing artifacts remain the authority for individual seeds and complete curves.

| Local evidence | What it establishes | What remains supplied or unproven |
| --- | --- | --- |
| [Primitive and composition implementation](../composition.py) | Independently learned operations can be reused in a new supplied graph and across output interfaces | Software provides coordinates, operation identities, dependencies and output encoding |
| [Latent search with accurate primitives](../artifacts/latent-precision/latent-metrics.json), plus seed-43/44 companion runs | Task-time optimization recovers about 67-69% of held-out programs in the small grammar; exhaustive search recovers all tested cases | Vocabulary, length and chain topology are given; search is over mixtures of three known operations, not learned language discovery |
| [Controller experiment](../artifacts/controller/controller-metrics.json) and companion seeds | Intermediate numerical observations and narrow beam search can help, but held-out composition remains poor | Caller supplies length; no demonstrated learned STOP, repair or general operand selection |
| [Precision comparison](../artifacts/precision-comparison/comparison-metrics.json) | Strong arithmetic priors dramatically improve numerical composition | Better execution precision has not solved program selection; the functional families are provided |
| [Recurrent baseline](../recurrent.py) and retained GRU/linear artifacts | A two-weight accumulator extrapolates much better than a 3,329-parameter GRU on running sums | Linear recurrence embodies the required accumulation structure; parameter count alone does not isolate the cause |
| [Machine-code ablation](../artifacts/machine-ablation/ablation-metrics.json) and [trace ablation](../artifacts/trace-ablation-seed-44/trace-metrics.json), with companion seeds | Raw ARM64 code and the tested auxiliary trace objective have not beaten numerical demonstrations | Small polynomial corpus, one optimization configuration, and sufficient numerical support make this a limited negative result |
| [Matched shared-core study](../artifacts/phase2/shared_core/20261124T105207672886Z/metrics.json) | Sharing is not a general precision win: mean sine RMSE is about .00325 shared, .00203 independent and .00107 soft MoE | Operation code and all evaluation graphs are supplied; matched parameter counts are not matched FLOPs |
| [Soft/hard routing study](../artifacts/phase2/routing_modes/20261124T110436274071Z/metrics.json) | Hard selection restores native precision for the fixed native bank, but damages the learned MoE's compensating mixtures | Gate maps supplied codes to supplied functions; this is not autonomous operation discovery |
| [Transfer study](../artifacts/phase2/operation_transfer/20261124T105715197013Z/metrics.json) | Other-operation pretraining improves sine target-sample efficiency for shared/MoE models against fresh initialization | Neither beats the total-budget target-only control at the reported endpoint; this is not cross-modal transfer |
| [Vowel model](../vowel_synthesis.py), [language model](../language.py), [video renderer](../render_video.py) | Bounded output demonstrations and restricted request classification work | Periodic vowel fitting is not connected speech; modality reuse is not a measured transfer gain |

The current [inventory](../phase2/audit.json), [protocol](../phase2/protocol.json) and [progress record](../artifacts/phase2/progress.json) make those boundaries explicit. The newer adaptive-controller source files are **unvalidated drafts**, not completed experimental evidence. Their presence must not be reported as a demonstrated learned stopping or register-selection capability.

## 1. Neural Language Interpreter (NLI)

### Architecture in plain language

NLI learns a small language of internal instructions and a network that interprets them. An encoder looks at several example input/output pairs and proposes a sequence of vocabulary tokens. A shared execution network repeatedly transforms the current state, one token at a time. Reusing the same executor makes longer sequences possible without adding a separate network for every step. The vocabulary includes a supplied skip token that preserves the state.

The tokens' meanings are learned rather than assigned names such as sine or multiplication. The encoder processes pairs separately and averages corresponding token-position embeddings, making the specification order irrelevant. Gumbel-Softmax relaxations make both instruction choices and intermediate categorical execution states differentiable. Training uses leave-one-out prediction: the pair being predicted is excluded from the evidence used to infer its program. A small batch-level penalty encourages reuse of vocabulary entries. At test time, the encoder's proposal seeds multiple gradient searches through the frozen executor. Search improves the latent program using the support examples. [NLI §§3.1-3.4, Algorithms 1 and Appendix H](https://arxiv.org/pdf/2604.18907v1).

### Findings and qualifications

On its custom sequence suite, gradient-search NLI reports OOD accuracies of 99% for larger shifts, 100% for extracting smaller shifts, and 91% for composing isolated primitives. The corresponding direct NLI encoder scores are 0%, 0% and 17%. These are strong **architecture-plus-search** results, not evidence that the encoder alone generalizes compositionally. The learned shift representations reuse one-step and two-step tokens. Ablating recurrence or discrete program/intermediate-state structure collapses the aggregate OOD result to roughly 1-5%; removing skip gives 24%, removing the reuse-related encoder loss gives 66%, and removing inductor Gumbel sampling gives 76%, against 97% for the full configuration. These effects are within this experimental setting, not universal necessity results. [NLI Table 1, Figure 3, Appendix G](https://arxiv.org/pdf/2604.18907v1).

Important implementation details qualify the word “discrete.” The paper explicitly retains the optimized **soft** representation for final execution to avoid a hard-sampling mismatch. Skip gates effective computation within a chosen token budget; it is not a separately learned return instruction or a register allocator. Appendix C uses 100 search steps and 1,024 starts for the shift tasks, and 8,192 starts for Comp-I. Those budgets are far beyond our eight-restart baseline and must be counted when comparing results. Temperature annealing matters: Appendix D reports Shift-L ID accuracy 0 at a 1k-step anneal, .41 at 5k, and 1.0 from 10k onward. Appendix C labels schedules exponential while Appendix D describes linear annealing; a reproduction must resolve that configuration difference rather than assume one schedule.

DeepCoder results include both I/O-only and program-supervised variants. Appendix E's additional encoder consumes tokenized DSL programs, not ordinary user instructions. It trains the executor through program reconstruction while stopping I/O reconstruction gradients into the executor. Keep that condition separate from vocabulary discovery using only I/O examples. The paper also contains a dataset-size inconsistency: Appendix A.2 prose says 2M tasks, whereas its Table 3 and main discussion say 11.6M. [NLI §§4.5,6 and Appendices A,C-E](https://arxiv.org/pdf/2604.18907v1).

### Relevance, reproduction and open questions

Our latent search already supports the value of task-time refinement, but its primitives have fixed semantics. A miniature NLI-style study would test whether a **learned token vocabulary plus recurrent execution** improves held-out composition over a continuous whole-task latent, a discrete nonrecurrent latent and the current fixed-operation search. First compare with equal search budgets, then compare scaling curves.

Reproduce leave-one-out induction, shared recurrent execution, skip gating, soft/hard evaluation and vocabulary-use diagnostics separately. Probe each token on independent states: a reusable token should produce a consistent transformation beyond the contexts where it was discovered. Count dead entries, collapse, task-specific tokens and seed-to-seed semantic variation. The reuse loss can itself collapse to a one-token language and depends on batch/vocabulary size. Unresolved issues include parameterized operations, conditional branches, accurate continuous arithmetic, explicit registers, learned stopping and cross-modal transfer. The authors themselves identify sequential flow, lack of parameterized primitives and search cost as limitations. **Hypothesis H5** below tests the transferable mechanism without adopting the full architecture.

## 2. ExeDec

### Architecture in plain language

ExeDec plans in terms of **what the next computation should produce** before choosing its code. One model predicts an intermediate output for every support input. A second model finds a small program that should produce those intermediate values. A native interpreter executes that program, and the real execution results become the next state. The process repeats, with a beam maintaining multiple possible decompositions. For list programs, all existing variable bindings remain available; for string concatenation, software removes the already produced prefix from the desired output. [ExeDec §4 and Algorithm 1](https://arxiv.org/pdf/2307.13883v2).

Both models are specification-conditioned Transformers. Training is teacher-forced using ground-truth programs and their intermediate results. Aligned Relative Attention helps the subgoal decoder align its sequence of per-example outputs to the corresponding example encodings. It is an alignment mechanism, not proof of compositional reasoning. At inference, a predicted subgoal can be imperfect: the synthesized program's **actual** output replaces it in the execution state. Stopping is a software check that the remaining examples are solved, not learned termination. [ExeDec Appendices C-E,G](https://arxiv.org/pdf/2307.13883v2).

### Findings and qualifications

Appendix F reports average compositional-generalization success over five splits at beam 10: RobustFill 87.0% for ExeDec versus 80.2% without predicted subgoals and 42.4% for the whole-program Transformer; DeepCoder 23.1%, 18.1% and 5.7%, respectively. At beam 1, ExeDec's corresponding averages are 73.1% and 8.4%. Five training initializations and 1,000 test problems per generalization task underpin the trained-model comparison. ExeDec-Small keeps the **total** parameter count approximately matched to a single-model baseline and retains most of the improvement. This is stronger evidence than comparing the two-model system only against a smaller total network. [ExeDec §5.1 and Appendix F Table 2](https://arxiv.org/pdf/2307.13883v2).

Subgoals are not uniformly beneficial. Direct step prediction is slightly better on DeepCoder IID and length generalization. DeepCoder remains difficult, and a low single-step match to the annotated intermediate state need not imply failure: another subgoal or program can also solve the task. Appendix H explains plausible spurious training patterns, while Appendix I supplies case studies; those explanations should be treated as hypotheses rather than fully isolated causal findings. Few-shot LLM prompting also helps in some settings but absolute success remains low, with most errors being wrong behavior rather than syntax. Hierarchical ExeDec in Appendix L is proposed pseudocode, **not an evaluated hierarchical result**. [ExeDec §§5,7 and Appendices G-L](https://arxiv.org/pdf/2307.13883v2).

### Relevance, reproduction and open questions

Our state-conditioned controller predicts an operation directly. ExeDec motivates a matched comparison against a subgoal head followed by operation-and-register selection, using the same support data and native executor. Compare oracle subgoals, predicted subgoals, a shuffled-subgoal control and no subgoal; otherwise extra trace supervision or capacity could explain the gain. Report reachability of predicted subgoals and the ability of the second model to recover when they are slightly wrong.

Adopt its five split categories: length, mixing concept groups, reversing their order, composing a previously isolated operation, and adding functionality to a familiar operation. Its DeepCoder generator also checks that all minimal support-consistent solutions belong to the intended test distribution; it acknowledges that longer train-distribution solutions can still exist. That is a useful warning for our empirical semantic fingerprints.

Randomize variable names/register positions during training, as ExeDec does to avoid length-dependent variable-name failures. Keep exact goal checking separate from learned STOP. Main unresolved questions are where subgoals come from without trace labels, how to represent large continuous states compactly, and whether hierarchical subgoals help after their annotation and inference costs are counted. **H3** tests those claims on our numerical domain.

## 3. Synthesize, Execute and Debug (SED)

### Architecture in plain language

SED first writes a complete program, runs it, and then learns to edit it when it fails. The debugger sees the specification, the existing code and its execution traces. Its edit vocabulary is KEEP, DELETE, INSERT-token and REPLACE-token. It can alter earlier code rather than merely append another operation. A best-first frontier preserves earlier candidates so search can return to a promising branch instead of being trapped by the latest edit. Native execution scores how many support examples pass. [SED §§3.1-3.4](https://arxiv.org/pdf/2007.08095v2).

The trace encoder connects each code token to the execution states it affected, including states inside loops or conditionals. It averages the associated trace embeddings and combines them with a bidirectional code representation before predicting edits. Training first corrupts known programs with syntax-preserving mutations, then fine-tunes on the actual synthesizer's mistakes. Direct training on those mistakes alone made little progress: there were relatively few errors and the correct solution could be far from the annotated program. [SED §§3.2-3.3 and Appendices A,D](https://arxiv.org/pdf/2007.08095v2).

### Findings and qualifications

On Karel, SED reduces greedy LGRL's generalization error from 39.00% to 16.12% in the reported 100-edit configuration. A stronger execution-guided synthesizer improves from 12.64% to 10.20% with the no-trace fine-tuned debugger, or 10.48% with the trace version. This last comparison matters: **trace embeddings do not win every condition**. The trace/no-trace difference is also small for beam-search LGRL. Fine-tuning can overfit, and extra trace parameters are not automatically useful. [SED Table 1 and §4.4](https://arxiv.org/pdf/2007.08095v2).

With approximately 141 expanded candidate programs per sample, SED has 16.64% error versus 18.52% for synthesizer beam search; at approximately 687 expansions the comparison is 14.60% versus 15.92%. These budget-matched results support learned repair beyond simply spending more candidate evaluations. Best-first search beats the tested greedy strategy. Mutations outside the training count are sometimes repaired, but the dataset is synthetic Karel with supplied grammar and execution semantics. “Generalization” here means passing five support cases and one held-out case; this is not a proof of semantic equivalence. Exact source recovery improves much less because multiple programs behave correctly. [SED §4 and Table 2](https://arxiv.org/pdf/2007.08095v2).

### Relevance, reproduction and open questions

Our controller's beam and latent search can reconsider candidates, but they are not trained debuggers. The draft UNDO action is also weaker than arbitrary code editing. Start with one wrong operation or register pointer and ask whether a learned repair policy can fix it at equal execution budget to restart sampling, beam search and random edits. Train on syntax-valid mutations before introducing mistakes actually made by the controller. Keep these training contexts out of held-out semantic families.

Compare full traces, final residuals, no traces and shuffled traces. The negative ARM64 trace-supervision result does not refute SED: an auxiliary state-prediction loss is different from supplying causally aligned trace evidence to an editor. Conversely, SED does not justify assuming traces will help our numerical domain. Measure genuine recovery, edit locality, regressions after initially correct programs, and support-fit/query-error disagreement. **H4** tests repair without conflating it with larger search budgets.

## 4. CrossBeam

### Architecture in plain language

CrossBeam keeps a growing workbench of computed values. To build a new expression, a pointer network selects existing values as its arguments. The native DSL operation executes on those arguments, and the result joins the workbench if its behavior on the support examples is new. The policy sees the target, the available values, their estimated sizes and a summary of the search history. It can build two useful branches independently and combine them later. [CrossBeam §§2-3, Algorithms 1 and Figure 2](https://arxiv.org/pdf/2203.10452v1).

A crucial boundary: the algorithm loops over the supplied DSL operations. The learned component selects **arguments for the currently supplied operation**; it does not learn the operation vocabulary or independently choose every aspect of execution scheduling. Autoregressive operand pointers support a variable number of available values. Type masks remove invalid operands. String encoders use hand-engineered property signatures; logic encoders use MLPs or relational Transformers.

Training runs the current search policy to obtain realistic states, then supervises argument choices from a known solution trace. Missing ground-truth values are inserted to allow later supervised steps. Thus it is on-policy context collection with oracle assistance, not unsupervised discovery of every search trajectory. UniqueRandomizer samples without replacement at inference to avoid repeatedly proposing the same argument lists. [CrossBeam §§2-3 and Appendix A](https://arxiv.org/pdf/2203.10452v1).

### Findings and qualifications

With 50,000 candidate evaluations, CrossBeam solves an average 95.4 of 127 string tasks versus BUSTLE's 59; at one million, the comparison is 104.6 versus 94. Its random-training, beam-only and ordinary-sampling ablations all lose to the main approach. Beam-only search is competitive early but stalls later. Candidate counts include candidates removed as observational duplicates, an accounting practice we should retain. [CrossBeam §4.1 and Appendix C](https://arxiv.org/pdf/2203.10452v1).

The wall-clock result is a negative finding: CrossBeam's Python implementation solves fewer tasks than BUSTLE's optimized Java implementation in the tested time budgets, even after an attempted adjustment for language overhead. Candidate efficiency is not runtime efficiency. Logic results are strong, including 28/30 handcrafted tasks, but predicates are evaluated over the small, fully supplied domain 0-9 with arity at most two. Recursion and predicate invention are available through the hand-designed DSL. The method sacrifices completeness; neural guidance is not guaranteed to explore every program. [CrossBeam §4.2 and Appendices D-E](https://arxiv.org/pdf/2203.10452v1).

### Relevance, reproduction and open questions

This is the most direct source for our register-selection experiment: encode register contents, select pointers, and retain useful computed branches. Compare that workbench against a chain-only controller while holding operations and executor accuracy fixed. Randomize register order and distinguish generated register values from metadata such as creation index. Test shared dependencies and independently built branches, not just longer chains.

Adopt on-policy context collection, a replay mix, duplicate-proposal accounting and a without-replacement control. On-policy contexts can expose held-out operations or combinations even when their target program is nominally held out; audit every committed state and record exploratory probes separately. Observational equivalence is equality on finite support, not universal equivalence. Approximate float deduplication can merge genuinely different functions, so retain provenance and test false merges on independent probes. **H1-H2** isolate operand selection and exposure bias before a full CrossBeam-style search is attempted.

## 5. Latent Program Networks (LPN)

### Architecture in plain language

LPN compresses an inferred task into a continuous vector. An encoder maps each support input/output pair to a Gaussian distribution over possible program vectors. Pair vectors are averaged; a decoder takes the combined vector and a new input and predicts its output. At test time, gradient optimization changes the **task vector**, with model weights frozen, to better explain the support set. This differs from test-time training, which modifies model weights. There is no explicit instruction list, register file or native program execution in this decoder. [LPN §§4.1-4.3](https://arxiv.org/pdf/2411.08706v3).

Training excludes each predicted pair from both induction evidence and latent adaptation. A KL term regularizes pair latents toward a normal prior. Training can itself include a small latent-search step, preparing a decoder landscape that is easier to search later. The paper tests both differentiating through the inner gradient update and stopping that higher-order gradient. “Stop-gradient” here is an optimization detail, not execution termination.

### Findings and qualifications

On the synthetic Pattern task, training with one latent gradient step and using 100 at inference yields 99.5% mean exact match, compared with 67.5% for training without adaptation and the same 100-step inference. Allowing higher-order gradient flow gives 94.1% in that condition; more expensive differentiation is not automatically better. Training with five steps also does not dominate one-step training. Three seeds and standard deviations are provided for these small experiments. [LPN Table 1 and Appendix B.1](https://arxiv.org/pdf/2411.08706v3).

On ARC-AGI evaluation, top-two exact accuracy rises from 7.75% to 15.5% as inference FLOPs increase from roughly 2e11 to 2e15. This doubles a low baseline; it does not solve ARC. At 2e14 FLOPs, TTT reaches 16.0%, slightly above LPN's 15.5%. Appendix B.11's single-seed search ablation shows encoder-initialized gradients reaching 15.5% at 400 steps versus 10.75% for encoder-initialized local perturbations and 10.75% for prior-initialized gradients. The encoder and search direction both help, but those are not all multi-seed findings. [LPN Table 4 and Appendix B.11](https://arxiv.org/pdf/2411.08706v3).

Search can still overfit or saturate. In the sequence experiment, one-step-trained LPN falls from 86.1% at ten inference steps to 81.8% at 100; TTT falls much more sharply. Appendix B.10 shows both a successful novel composition and a three-operation failure. Larger support sets help the pooled latent method more consistently than the concatenated-context baseline, but some specification-size studies use only one seed. Full ARC training uses a 178M-parameter model and TPU resources, not a laptop-scale reproduction. Appendix B.8 also has a 5k/10k tuning-step caption inconsistency; use explicit run configurations in a reproduction. [LPN §§5-6 and Appendices B,E](https://arxiv.org/pdf/2411.08706v3).

### Relevance, reproduction and open questions

Our task-time gate optimization is an instance of task-specific latent refinement, but it searches a supplied operation grammar and discretizes its final choice. It is not an implementation of LPN. The most useful reproduction is a small continuous latent baseline trained with zero or one adaptation step, using the same tasks, support/query split and compute accounting as fixed-grammar search and NLI-style tokens.

Test encoder initialization against prior initialization; gradients against sampling/local perturbations; leave-one-out versus self-reconstruction; and zero-step versus adaptation-aware training. Report the best support-scored candidate and its independent query performance without using query labels for stopping. Latent dimension limits flexibility and may reduce overfitting, but it can also prevent representing novel algorithms. Whether continuous task vectors support systematic longer execution or stable numerical invariants remains unresolved. **H5** should preserve a continuous-latent baseline even if a discrete model appears more promising.

## 6. Neural Programmer

### Architecture in plain language

Neural Programmer augments a recurrent controller with explicit arithmetic, comparison and logic operations. A question encoder represents a request. At each step the controller selects an operation and a table column. Working variables store a row-selection mask and scalar or table-lookup answers. During training, soft choices blend candidate outputs so final-answer losses can train routing without annotated programs. At inference, operation, column and pivot selections become hard choices. [Neural Programmer §§2.1-2.5](https://arxiv.org/pdf/1511.04834v3).

The **operations are supplied**, not learned approximations. Their interfaces are strongly structured: for example, Difference reads specified previous time offsets, and And/Or combine earlier row-selection masks. The number of controller steps is selected in advance; the reported experiments use four. Reset allows fewer useful operations within that budget. It does not learn arbitrary halting or general register allocation. Numbers are extracted from the question by preprocessing, then a learned selector chooses comparison pivots.

### Findings and qualifications

With 50,000 synthetic question/table/answer triples, Table 2 reports 100% for the single-column task and about 99% for several numeric multi-column cases. Five-column word variability is lower at 88.99%; five-column text matching is 98.03%. Test tables have more rows and a wider numerical range than training. This is evidence that learned routing can use exact operations beyond the numerical range seen in training. It is not evidence that learned arithmetic itself extrapolates. Accuracy is judged to the first decimal place, not by bitwise equality. [Neural Programmer §3 and Table 2](https://arxiv.org/pdf/1511.04834v3).

Gradient noise markedly helps the shown optimization comparison; Huber loss also stabilizes scalar training relative to squared loss. However, the authors tune some loss-related hyperparameters across random restarts, and the results are on a limited synthetic grammar with considerable template overlap in several settings. Most errors involve Difference. The softened training program can behave differently from the hardened test program, an issue directly echoed by our MoE result. [Neural Programmer §§2.5,3.2 and Figure 8](https://arxiv.org/pdf/1511.04834v3).

### Relevance, reproduction and open questions

This paper supports keeping an exact native operation bank as a serious baseline. Our fixed native bank with a learned hard gate already demonstrates a narrower version of the precision benefit. The research question is whether state-dependent selection and arguments generalize, not whether thousands of weights should relearn known multiplication.

Reproduce soft-trained/hard-tested routing with an explicit discrepancy measurement. Compare answer-only training with trace-supervised routing while holding the native executor and task distribution fixed. Test gradient noise only against independently tuned non-noisy training, reporting all seeds; do not assume its benefit transfers from this older architecture. Our restricted request classifier is much smaller and has software numeric parsing; it should not be described as having acquired Neural Programmer's table reasoning. Unresolved issues are scalable weak supervision, spurious support-consistent programs, adaptive length and operand memory. **H1/H5** include native-executor and soft/hard controls.

## 7. Neural Programmer-Interpreters (NPI)

### Architecture in plain language

NPI separates a shared recurrent “manager” from a persistent memory of program embeddings. Given the current program, arguments and an encoding of the environment, the manager predicts the next program to call, its arguments and a return probability. Calling a subprogram starts its recurrent state afresh; the caller's state is restored on return. A supplied call stack makes hierarchical execution possible. Domain-specific encoders turn a scratchpad or camera image into the shared state interface. Low-level ACT actions change the environment. [NPI §3 and Algorithm 1](https://arxiv.org/pdf/1511.06279v4).

The same recurrent weights serve all programs. But the program identities, available actions, environment dynamics, hierarchy and example execution traces are provided. Training directly supervises calls, arguments and returns, with a curriculum emphasizing programs where the model makes more errors. This is a powerful supervised interpreter, not discovery of a new instruction set from I/O alone.

### Findings and qualifications

NPI learns addition, bubble sort and visual camera canonicalization in a single model. Table 1 reports multi-task addition at 97% versus 100% for the single-task model, sorting at 100% in both, and modestly better camera accuracy in the multi-task condition. That demonstrates shared-core feasibility, not uniform positive cross-task transfer. Adding MAX by learning new program embeddings while freezing the core preserves the reported prior-task performance. The paper notes that new memory entries can still attract old calls; replay or call restrictions address that risk. [NPI §§4.3-4.4 and Table 1](https://arxiv.org/pdf/1511.06279v4).

The main sorting experiment trains through length 20 and generalizes to approximately 60 before counting failures appear. Appendix §6.3 is especially important: local scratchpad NPI addition reaches the tested length 3,000, but a carefully reorganized local sequence baseline also generalizes beyond 2,000 with more examples. The locality and supervision advantage must not be attributed solely to an NPI label or recurrent capacity. Rich traces contain far more information than one end-to-end label, and boundary indicators plus pointer actions are architectural assistance. [NPI §4.2 and Appendix §§6.1-6.3](https://arxiv.org/pdf/1511.06279v4).

### Relevance, reproduction and open questions

Our running-sum result similarly suggests that computational structure can dominate parameter count. NPI offers a way to test shared control without forcing the recurrent state to store all numerical data: keep values in explicit registers, use a shared controller, and supervise arguments and STOP/RETURN. Compare a flat controller against a hierarchical one with **the same trace information**, native operations and model budget. Count all primitive actions, not just high-level calls.

For incremental learning, freeze the controller and existing embeddings, add a new routine, then compare new embedding adaptation with full fine-tuning, fresh training and replay controls. Measure mistaken calls to new routines on old tasks. Unresolved questions include discovering the hierarchy instead of receiving it, robust learned returns on unfamiliar lengths, and whether a shared interface yields positive transfer rather than merely avoiding catastrophic interference. **H1 and H6** address these distinctions.

## 8. DreamCoder

### Architecture in plain language

DreamCoder learns both a library of reusable code and a neural guide for finding programs. During **wake**, it searches for programs that explain tasks using the current library. During **abstraction sleep**, it refactors solutions, finds common structures and adds useful parameterized routines. During **dreaming sleep**, it generates imagined tasks and replays solved tasks to train a recognition network that guides future search. Library routines can call earlier routines, creating a hierarchy. [DreamCoder arXiv v1, Wake/Sleep Program Learning and Figures 2-3](https://arxiv.org/pdf/2006.08381v1).

The abstraction criterion rewards compression of the task solutions while charging for the library itself. This differs from saving every solution as a new function. Its version-space machinery compactly represents many equivalent refactorings, exposing reuse that is not visible as an identical surface subtree. Native typed lambda-calculus execution and a supplied starting basis remain fundamental. The recognition model predicts a task-conditioned program prior; it does not execute the program numerically through neural weights.

The supplementary draft explains bounded refactoring, type-directed enumeration, beam approximations to library scoring, and a parent/argument-conditioned recognition grammar. MAP-style dreaming selects concise canonical solutions rather than treating every syntactically different program as an equally desirable target. The symmetry-breaking analysis does not guarantee the same canonicalization across all tasks. [Author-hosted supplement S4.1-S4.7](https://www.cs.cornell.edu/~ellisk/documents/dreamcoder_with_supplement).

### Findings and qualifications

The requested arXiv manuscript reports text-editing success increasing from 3.7% before learning to 79.6% under its ten-minute search setting; with the more generous competition budget it reports 84.3%. Across its tested domains, removing library learning or the recognition model harms performance. Memorizing whole solutions is weaker than learning compressive abstractions. The learned libraries include graphical motifs and functional-programming routines. These are examples of growing a vocabulary with reusable structure, rather than only changing embeddings for a fixed vocabulary. [DreamCoder arXiv v1, Results, Quantitative analyses and Figure 6](https://arxiv.org/pdf/2006.08381v1).

The costs are substantial: typical runs use tens of CPU cores, and the minimal-basis recursive-function experiment consumes roughly a year of aggregate CPU time. Small numbers of observed tasks do not mean small total computation; dreaming supplies many extra examples and search consumes additional work. Domains use supplied primitives and domain-specific encoders/likelihoods, generally trained as separate domain systems. The physics experiment fits numerical examples from selected laws; it is not independent discovery of physical reality through experimentation. Noise, richer uncertain data and broad cross-domain expertise remain open. [DreamCoder arXiv v1, Discussion and What to build in](https://arxiv.org/pdf/2006.08381v1).

### Relevance, reproduction and open questions

Our operation library is manually chosen and trained; it does not grow by abstraction. Test a small library-learning step only after the basic controller/search benchmark is reliable. Extract parameterized motifs from **training solutions only** and compare against a fixed library, random motifs and cached whole programs. Charge for library storage, abstraction search and dreamed examples. Require held-out gains in primitive execution cost or solve rate, not just shorter displayed programs.

The first reproduction should use a bounded tree grammar and exact, inexpensive native operations. Do not port the full OCaml/Python system onto the Mac merely to test whether reusable macros help. Decide separately whether new abstractions are explicit code, learned token semantics, or both. Compiler IR could provide candidate subgraphs, but that is our hypothesis, not a DreamCoder result. **H6** makes abstraction testable without replacing the existing baseline library.

## 9. Deep Symbolic Regression (DSR)

### Architecture in plain language

DSR trains a recurrent generator to propose mathematical expression trees. It emits a depth-first token sequence, using the next node's parent and sibling as context. Known arities determine when the tree is complete. Software masks choices that violate expression constraints. Each finished expression is executed natively on data; its fit becomes a reward. Placeholder constants can be fitted by an inner numerical optimizer. [DSR §3.1 and Appendix A](https://arxiv.org/pdf/1912.04871v4).

Its distinctive objective favors the **best fraction** of sampled expressions. An ordinary policy gradient improves average reward, which can produce many moderately good expressions without finding the right formula. Risk-seeking training updates from samples above an empirical reward quantile, with an entropy bonus maintaining exploration. This is task-specific search through a learned proposal distribution; it is not a pretrained general interpreter. The operator vocabulary and mathematical execution are given. Completion follows supplied tree arities, not a learned STOP decision. [DSR §3.2 and Appendix B](https://arxiv.org/pdf/1912.04871v4).

### Findings and qualifications

Across the twelve original Nguyen benchmarks, DSR reports 83.6% average exact symbolic recovery versus 75.2% for priority-queue training, 46.7% for ordinary policy gradient, 60.1% for the tested genetic programming baseline and 73.9% for Eureqa. Runs use 100 seeds and generally two million expression evaluations. It does not win every problem: Nguyen-7 recovery is 35% versus Eureqa's 85%, and Nguyen-12 is 0% for all compared methods in that table. The restricted operator/length choices influence those outcomes. [DSR Table 1 and §4](https://arxiv.org/pdf/1912.04871v4).

Risk seeking, entropy and constraints interact: removing several together hurts more than individual removals. GP's post-hoc constraint rejection reduces diversity and performance in the tested setup, so blindly imposing the neural model's constraints on it is not a fair improvement. Noisy-data recovery is measured against **any expression on the final error/complexity Pareto front**, which is more permissive than judging a single selected expression. Constant-containing tasks use fewer evaluations, a three-constant limit and manual functional-form checks because constants are approximate. Commercial baselines do not expose identical compute controls. GP is faster when forced to evaluate the complete fixed budget; DSR benefits when successful recovery permits early stopping. [DSR Appendices C-G](https://arxiv.org/pdf/1912.04871v4).

### Relevance, reproduction and open questions

DSR suggests a stronger program-search baseline once our grammar exceeds exhaustive enumeration. Compare uniformly sampled expressions, learned proposals, a priority queue, ordinary policy gradient and risk-seeking updates at equal **native evaluations and constant-fitting cost**. The current grammar is tiny enough that exhaustive search remains indispensable. There is no reason yet to introduce expensive reinforcement learning merely because DSR uses it successfully at a larger search scale.

Use parent/sibling context as a targeted representation ablation, preserve all failed expression families, and separate exact symbolic equivalence from numerical query accuracy. Do not adopt DSR's prohibition on nested trigonometric expressions: that would remove tasks central to our held-out composition benchmark. Its continuous-reward quantile derivation also needs care for finite batches with tied rewards; implement and document the practical estimator rather than claim an exactly unbiased discrete estimator. Open questions include amortization across tasks, scaling constants, noise-based selection bias and reuse across modalities. **H7** places DSR-style search behind simpler controls.

## 10. DDSP

### Architecture in plain language

DDSP lets a neural network control a differentiable synthesizer. The network predicts quantities such as overall amplitude, harmonic amplitudes and a changing filter for noise. Explicit oscillators generate the periodic signal; a filtered random source supplies nonperiodic sound; convolution can add room reverberation. Gradients flow through those signal-processing operations to train the controller from audio losses. The signal processors' mathematics remains explicit. [DDSP §§3-4](https://arxiv.org/pdf/2001.04643v1).

The demonstrated harmonic-plus-noise model uses sinusoids at integer multiples of fundamental frequency, separates overall amplitude from a normalized harmonic distribution, smooths frame-level controls, and synthesizes noise through time-varying FIR filters. The supervised autoencoder uses an external pretrained pitch extractor and explicit loudness features. The unsupervised-pitch variant learns a pitch encoder but also uses a pretrained perceptual network during training. A multiresolution magnitude/log-magnitude spectral loss avoids treating every waveform phase difference as perceptually important. [DDSP §§3.2-4.2 and Appendices B-C](https://arxiv.org/pdf/2001.04643v1).

### Findings and qualifications

The supervised NSynth comparison reports loudness L1 .07 and pitch L1 .02 versus .10 and 1.00 for the conditioned WaveRNN baseline; pitch error is measured in MIDI semitones. Pitch fidelity benefits directly from passing the conditioning frequency to the oscillator. It is not evidence that a neural network discovered exact oscillation. The solo-violin model uses thirteen minutes from one performer/acoustic setting; the appendix reports a 6M-parameter full model and a .24M tiny variant with lower perceived realism. These are not size-matched ablations of every modeling choice. [DDSP Table 1, §4.2 and Appendix B.6](https://arxiv.org/pdf/2001.04643v1).

Explicit controls enable pitch/loudness manipulation, reverb separation and timbre transfer. But the decoder can produce unrealistic harmonic content when conditioned far beyond training pitches: the successful octave-shift example changes the synthesizer frequency while keeping the decoder near its familiar conditioning. Unvoiced singing produces breathing artifacts. Experiments are monophonic and the chosen harmonic model excludes inharmonic sources, although the library could support other processors. The paper does not demonstrate connected text-to-speech or independently identified vocal-tract formants. [DDSP §§5.2-5.4 and Appendix D](https://arxiv.org/pdf/2001.04643v1).

### Relevance, reproduction and open questions

Our periodic vowel representation shifts harmonic locations and resonances together when pitch changes. A source-filter experiment should explicitly separate excitation pitch from an envelope or tract filter whose resonances can remain stable. DDSP's tested additive harmonic-plus-noise model is useful inspiration, but it is **not identical to that proposed source-filter architecture**.

First use synthetic signals with known formant parameters to test identifiability, then held-out stock-voice teacher clips. Compare a native DSP source/filter, learned controls over that DSP, the existing harmonic-cycle model and, separately, our learned numerical primitives. Use spectral reconstruction, pitch and resonance errors, voiced/unvoiced behavior and transition continuity. Waveform RMSE alone is inadequate; add controlled listening before perceptual claims. Random excitation, analysis tools, filtering, upsampling and file encoding belong in the external-computation inventory. Noise synthesis has no uniquely correct samplewise waveform without a fixed random seed. **H8** is an output-interface experiment after control studies, not evidence of unified computation by itself.

## 11. SIREN

### Architecture in plain language

SIREN is a coordinate-to-signal network whose hidden layers use sine activations. Given time, it can return an audio amplitude; given spatial coordinates, a pixel or distance; given space and time, a video or wavefield. Its contribution is the periodic network and initialization scheme, especially their ability to fit fine detail and useful derivatives. It does not infer a program or decide which operation to execute next. Native sine is inside the architecture. [SIREN §§1-3](https://arxiv.org/pdf/2006.09661v1).

The initialization controls activation distributions through depth, with a first-layer frequency scale and compensating hidden-weight scaling. These details matter; replacing Tanh with Sin under an arbitrary initializer is not a faithful SIREN experiment. The supplementary derivation uses approximations and asymptotic distribution arguments, followed by empirical activation/gradient checks. Losses can constrain values, derivatives, PDE residuals and boundaries. A separate encoder/hypernetwork experiment predicts SIREN weights from partial observations, learning a prior over a family of signals. [SIREN §3.2 and supplementary §§1-2,9](https://arxiv.org/pdf/2006.09661v1).

### Findings and qualifications

SIREN represents images, videos, audio and several physical fields more accurately than the tested same-depth baselines. Supplementary audio Table 3 reports Bach waveform MSE about 1.10e-5 versus 2.50e-2 for ReLU and 2.38e-2 for the tested positional-encoding ReLU; there are ten independent fits. These are reconstruction results on observed waveforms, not speech generation from novel requests. The media examples usually fit separate networks, so they do not establish shared weights or cross-modal transfer. [SIREN Figures 1-5 and supplementary §§7-8](https://arxiv.org/pdf/2006.09661v1).

Representation quality also does not solve every inverse problem. Poisson reconstruction can remain ambiguous without sufficient boundary/value information. Supplementary image-inpainting results depend strongly on the prior: a Hessian prior helps one texture and damages another, and Deep Image Prior can outperform SIREN on the shown cases. A partial-convolution encoder performs worse than the ordinary CNN encoder in the learned-prior experiment. The appendix describes expensive PDE and video fits, including long GPU runs; these are not evidence of beating specialized solvers generally. A continuous coordinate interface also does not remove sampling/aliasing constraints; downsampling must still be modeled. [SIREN §4 and supplementary §§3,5-6,9](https://arxiv.org/pdf/2006.09661v1).

### Relevance, reproduction and open questions

Our original Tanh network approximates a sine function from data; SIREN builds sine into the network. Comparing them on a sine target alone heavily favors the supplied periodic prior and says little about discovered computation. Use a broader controlled signal set and compare Tanh, Fourier features, SIREN with correct initialization and exact analytic baselines. Evaluate values and first/second derivatives on independent points, followed by depth/error amplification and out-of-range tests.

Our phase wrapping and media coordinate transforms are still software, and rendering the same learned sine in audio and an image establishes reuse rather than transfer. SIREN's hypernetwork suggests a possible task-conditioned signal family baseline, but should not replace the operation/controller experiments. Open questions include numerical invariants across long compositions, meaningful continuous extrapolation and whether shared periodic representations improve another domain under matched budgets. **H8-H9** retain SIREN as a representation control.

## Architectural comparison with the intended unified core

“Learned” below describes the part actually optimized, not every operation inside the system. “External” includes ordinary deterministic software; those components can be differentiable without having learned their semantics.

| System | Vocabulary/semantics | Learned control and memory | Adaptation, revision and stopping | Relation to the intended architecture |
| --- | --- | --- | --- | --- |
| NLI | Learned token embeddings and neural transformations; supplied skip | Shared recurrent executor; sequence of tokens, no general register interface | Gradient search over relaxed programs; chosen token budget with skips | Closest vocabulary-learning mechanism; continuous precision, registers, branches and autonomous halting remain open |
| ExeDec | Fixed DSL and native interpreter | Subgoal prediction plus subprogram synthesis over updated execution state | Beam over decompositions; software goal check | Strong subgoal/control baseline; vocabulary and arithmetic not learned |
| SED | Fixed Karel language/native execution | Learned editor reads code and aligned traces; external candidate frontier | Iterative repair, best-first search, software success check/budget | Direct repair baseline; separate synthesizer/debugger, not one universal executor |
| CrossBeam | Fixed DSL/native operations | Learned argument pointers over growing value store; supplied operation loop | Bottom-up search, observational dedup, external solution check | Strong register/workbench model; operation scheduling, storage and execution remain explicit |
| LPN | Continuous task latent and learned output decoder | Shared latent-conditioned decoder, no explicit register/call structure | Task-vector gradient search; external search budget | Clean continuous-latent baseline; weak systematic composition in some cases |
| Neural Programmer | Supplied arithmetic/logic | Learned operation, column and pivot choices; structured answer/mask memory | Four-step budget, soft training/hard inference | Close native-bank controller baseline; no learned vocabulary or general halting |
| NPI | Given program identities/actions; learned program embeddings/control | Shared recurrent core, argument prediction, external scratchpad and call stack | State-dependent calls and learned return; rich trace supervision | Closest hierarchical shared-controller template; hierarchy discovery not established |
| DreamCoder | Learned explicit library from a supplied typed basis | Learned search prior plus symbolic hierarchical programs | Wake search, library refactoring and dreaming; software likelihood/budgets | Strong abstraction model; knowledge is partly code outside neural weights |
| DSR | Fixed mathematical operators/native execution | Task-specific learned expression proposal policy; supplied tree structure rules | Risk-seeking sampling, inner constant fitting, external tree completion | Search control; not an amortized, recurrent multi-domain executor |
| DDSP | Supplied signal processors | Learned controls/encodings; recurrent decoder in demonstrated models | Fixed synthesis graph; no program repair/search | Efficient output interface and numerical prior; not general computational planning |
| SIREN | Native periodic activation, learned signal mapping | Coordinate-conditioned network; optional encoder/hypernetwork | Per-signal optimization or predicted weights | Signal representation; no instruction selection or adaptive execution |
| Current neural-compute | Manual operations, learned approximators and structured/native controls | Limited routing and supplied-length composition; preliminary shared-core studies | Latent gate search/beam; no validated adaptive STOP/register controller | Useful baseline suite; unified autonomous computation remains a research objective |
| Intended system | Test learned reusable abstractions alongside native mathematical layers | Shared controller, explicit numerical state, learned arguments and optional hierarchy | Adaptive compute, revision, learned stopping and auditable search | Target to evaluate in controlled increments, not a demonstrated result |

Three vocabulary ideas should remain distinct. NLI learns token **semantics** in a neural executor. NPI learns embeddings for **provided program identities and trace structure**. DreamCoder invents **explicit compositional definitions** over an existing basis. Our current fixed operation labels and MoE gates are none of these by themselves.

Likewise, four kinds of “adaptive execution” have different evidence: choosing a task vector (LPN), changing relaxed instruction sequences (NLI), exploring or editing explicit candidate programs (CrossBeam/SED/ExeDec), and executing state-dependent calls with learned returns (NPI). Comparing them requires explicit compute and supervision accounting.

## Benchmarking and training practices to adopt

### Separate the questions and the test sets

1. **Execution:** Give the correct operation and arguments. Measure numerical error, derivative error, long-chain drift and runtime. Native functions are a valid winner.
2. **Routing:** Give the vocabulary and graph constraints but require operation/operand choice. Score both selected programs and outputs.
3. **Composition:** Hold out expression structures, operation edges and concept order, with task identities separated semantically as well as syntactically.
4. **Adaptation:** Vary support size and inference budget; keep query labels inaccessible throughout search and stopping.
5. **Abstraction:** Hold out task families requiring reusable motifs, then test benefit after charging for library construction.
6. **Transfer:** Compare source pretraining with fresh initialization, total-budget target-only training and unrelated-source controls. Shared inference weights or two rendered files do not establish positive transfer.

This ordering follows the distinctions in ExeDec's benchmark, LPN's support/query design, SED's exact-match versus behavior metrics, and our local arithmetic/control separation. [ExeDec §§2-3, Appendix B](https://arxiv.org/pdf/2307.13883v2), [LPN §4.3](https://arxiv.org/pdf/2411.08706v3), [SED §4.1](https://arxiv.org/pdf/2007.08095v2).

For numerical tasks, distinguish new coordinates in the familiar domain, an unseen numerical range, new expression structures, new combinations and longer execution. Audit **intermediate states**, not only initial inputs: a familiar input can leave the trained numerical domain after one operation. Do not clip, wrap or normalize away extrapolation unless that transformation is explicitly part of the task and identical in every control.

Split by semantic source identity before producing compiler optimization variants or media renderings. Keep equivalent source functions across ARM64 bytes, disassembly, normalized operands, IR and data-flow in the same partition. Hold out compiler/optimization configurations separately. A different byte string for the same training function is a representation-invariance test, not an unseen-function test. None of these eleven papers directly establishes the best ARM64 representation.

Finite-probe fingerprints are useful deduplication heuristics but not proofs of equivalence. On tiny grammars, enumerate support-consistent solutions and identify whether a test task has a train-distribution solution. For continuous functions, combine canonicalization where valid, independent random probes, adversarial/extreme points and dense query grids. Report an ambiguity category when the support cannot distinguish candidate programs. Do not penalize a different but correct program as the only primary failure metric.

### Measure cost and stopping honestly

Report solve rate and query error versus **candidate executions, primitive applications, gradient steps, restarts, wall-clock latency and memory**. Include rejected duplicates, invalid proposals, virtual lookahead probes, subgoal model calls, repaired candidates and constant fitting. A high-level macro still incurs its constituent primitive work. Report cold and warmed inference separately where relevant; isolate benchmarks from concurrent training.

Use paired tasks and identical support examples across conditions, then at least three independent model-training seeds for a pilot. Show per-seed results and paired differences; obtain confidence intervals over tasks without pretending tasks from one trained model are independent model seeds. Cheap stochastic search can use more search seeds, identified separately. Failed runs remain in the ledger with causes. ExeDec's parameter-matched small variant, CrossBeam's runtime negative result, and DSR's evaluation/runtime distinction are useful precedents. [ExeDec Appendix E](https://arxiv.org/pdf/2307.13883v2), [CrossBeam Appendix D](https://arxiv.org/pdf/2203.10452v1), [DSR Appendix G](https://arxiv.org/pdf/1912.04871v4).

A learned stopping test must let the policy's STOP/RETURN decide the output. Software may impose a maximum budget and reject invalid actions, but an external exact goal check must not silently stop a supposedly learned-stop rollout. Report false stops, late stops, budget exhaustion, success at stopping and earliest independently verified success. An oracle-stop control is useful if labeled separately. Skip padding, expression-arity completion and support-equality termination are different controls, not learned halting results.

### Control training information

Maintain distinct I/O-only, action-trace, subgoal-trace and program-supervised conditions. Count trace events and imagined examples in addition to task counts. Use leave-one-out or disjoint support/query supervision to prevent copying the desired output into its latent program. Compare adaptation-aware and ordinary training before increasing inference-time optimization budgets.

Teacher-forced trajectories miss the model's own mistakes. Compare them with syntax-valid corruption and on-policy replay. Preserve held-out semantic restrictions in training contexts; if off-path probes necessarily expose a withheld combination, designate that as a separate permissive regime. Do not claim strict held-out composition in that regime. Freeze data generators and held-out splits before selecting learning rates and checkpoint criteria.

Use validation tasks for search hyperparameters, temperatures, risk quantiles, loss coefficients and stopping thresholds. A nominally negative baseline needs reasonable independent tuning, not merely the winning model's settings. For soft routing/token systems, measure both relaxed and hard execution, log entropy and semantic probe behavior, and retain failures caused by hardening. A soft mixture that solves support may fail as any one discrete program.

## Prioritized experimental roadmap

These are proposed, falsifiable experiments, not architectural commitments or completed studies. The priority reflects information gain on this Mac. Each pilot should produce a configuration, source hash, split manifest, all seed-level metrics, failures, peak CPU/MLX memory and a learned/constrained/external inventory before advancing. Preserve the current checkpoints, including their negative results.

### P0 / H0: Verify the benchmark and execution floor

**Hypothesis:** Some apparent planning failures are arithmetic drift or support ambiguity rather than failed composition.

Run the current fixed-grammar tasks with native execution, the accurate structured profile and the original approximators. Keep the same candidate programs and support/query coordinates. Include an exhaustive oracle only where enumeration is tractable. Audit train/test semantic overlap and all intermediate numerical ranges. Report support-equivalent alternatives, exact/canonical recovery, query RMSE, maximum error, and success under a predeclared tolerance. Include derivative checks if gradients drive search.

**Decision:** Retain all three execution profiles. Use the native profile to isolate control; use approximate profiles to measure sensitivity. If exhaustive support-selected search still fails independent queries, improve task identifiability before training a more complex controller. This is a diagnostic change to evaluation, not permission to change targets until a preferred method wins.

### P1 / H1: Learn operand pointers and stopping with exact execution

**Hypothesis:** An explicit value store plus content-based operand selection generalizes beyond chain-only routing; learned STOP may be a distinct bottleneck.

Use a four-operation native bank and a bounded register store. Compare supplied chain operands, learned register pointers, and an oracle-pointer diagnostic. Cross these with supplied length, learned STOP and a separately labeled oracle goal-check stop. Compare a recurrent controller with a capacity-matched feed-forward state policy; the full visible register state may make recurrence unnecessary. Randomize register layout. Do not supply target length or reference graph at inference.

Train on short valid programs; test new binary-tree shapes, independent branch joins, reused subexpressions, held-out producer/consumer edges, longer programs and new numerical ranges separately. Report operand errors, operation errors, false STOP, budget exhaustion, query correctness and primitive work. Test reordering invariance by permuting register storage while preserving semantics.

**Decision:** A recurrent win requires a paired advantage under equal training information and comparable compute, not just a larger model. A topology win requires success on structures excluded from training. If learned STOP alone fails, retain that negative result rather than reintroduce a hidden equality-based stopper. NPI and CrossBeam motivate this test; neither guarantees the result. The current draft controller must pass this protocol before being called validated.

### P2 / H2: Reduce exposure bias without contaminating holdouts

**Hypothesis:** Training on the policy's actual erroneous states improves long-horizon control more than additional clean teacher-forced examples.

Compare clean teacher forcing, legal random corruptions, and on-policy contexts with supervised continuations. Match total controller updates and count all native executions used to collect contexts. Keep an independent-expert or no-shared-state negative control where appropriate. Preserve reference actions, model proposals and oracle corrections in separate logs. Audit the semantics of committed erroneous states against withheld families; additionally report any candidate probes that touch those families.

**Decision:** Adopt on-policy data only if it improves held-out rollout success at a fixed total collection/training budget. Distinguish recovery from a mistake from access to richer training coverage. CrossBeam's oracle-insertion scheme and SED's synthetic-to-real mistake curriculum are useful mechanisms to test separately.

### P3 / H3: Predict intermediate subgoals

**Hypothesis:** Predicting reachable intermediate numerical states reduces sensitivity to unseen operation ordering compared with direct action prediction.

Compare no subgoals, oracle intermediate outputs, learned subgoals, shuffled subgoals and a matched auxiliary head that never conditions action selection. Match total parameter count and trace information; also report a fixed action-model-capacity comparison. Use exactly the same native executor, register choices and search budget. Replace imagined subgoals with actual execution results after each committed action.

Measure end-to-end query success, subgoal error, subgoal reachability, recovery from perturbed subgoals, and gains by split category. Do not equate exact agreement with one annotated subgoal to correctness when alternate decompositions are possible.

**Decision:** Prefer the simpler direct policy unless predicted subgoals beat it at matched information/cost. Oracle subgoals help diagnose headroom but do not justify the learned mechanism. Hierarchical subgoal prediction is deferred until the flat comparison is conclusive.

### P4 / H4: Repair versus restarting

**Hypothesis:** A learned editor reuses near-correct partial solutions more effectively than spending the same executions on fresh candidates.

Start with bounded operation replacement and operand-pointer replacement; add UNDO and insertion/deletion as separate extensions. Compare learned edits, random legal edits, beam/restart search and no repair. Use identical starting candidates. Pretrain from one-to-three legal mutations, then compare fine-tuning on actual training-policy mistakes. Ablate final residual versus aligned full traces; include shuffled-trace and parameter-matched no-trace controls.

Test unseen error locations/counts, longer programs, wrong dependencies and naturally occurring controller mistakes. Measure repaired query correctness, regression rate, edits and total native work. Keep a frontier-size-matched best-first/greedy comparison.

**Decision:** Add repair only if it beats restarting at matched execution budgets. A policy that merely learns to regenerate programs or exploits oracle mutation labels has not demonstrated local debugging. SED's stronger trace model sometimes losing is a reason to retain the no-trace editor.

### P5 / H5: Compare learned computational vocabularies with fixed ones

**Hypothesis:** A discrete sequential latent with a shared executor generalizes to novel compositions better than a whole-task continuous latent or a nonrecurrent discrete bottleneck, after inference cost is matched.

Use a miniature sequence-transformation domain first, keeping continuous arithmetic as a separate extension. Compare fixed native vocabulary/control, current fixed learned primitives, continuous LPN-style latent, discrete nonrecurrent latent and NLI-style recurrent tokens. Train with I/O only in the main condition; add trace/program supervision only as explicitly separate conditions. Cross zero-step and one-step adaptation-aware training where feasible.

For inference, compare encoder only, prior/encoder sampling, local perturbations, gradient search and exhaustive search where possible. Sweep small budgets such as 1/4/8 starts and 0/10/50 update steps; match measured cost rather than assuming those counts are equivalent. Increase budgets only after a feasible pilot. Do not copy NLI's thousands of starts onto the laptop.

Ablate recurrence, skip, token-reuse penalty, temperature schedule and intermediate-state relaxation one at a time. Evaluate both soft and hard programs. Probe individual token transformations on new states, vocabulary collapse, effective token count, stability across seeds and withheld primitive compositions/lengths. Preserve single-token memorization as a baseline, charging for its vocabulary.

**Decision:** Require independent-query generalization and reusable token behavior; low support loss or interpretable-looking token examples alone are insufficient. If only soft execution succeeds, report a soft latent computational model, not recovered discrete programs. Cross-modal vocabulary learning remains a further hypothesis.

### P6 / H6: Grow a reusable hierarchy

**Hypothesis:** Parameterized abstractions extracted from training solutions improve held-out search beyond memorizing whole solutions or enlarging the primitive bank.

Compare a fixed library, cached complete programs, random size-matched motifs, mined repeated fragments and a bounded refactoring/compression method. A second axis compares explicit macros with learned program embeddings under a frozen shared controller. Use an MDL-style charge for both library definitions and task programs. Split motif families before discovery; test parameter changes, novel motif combinations and longer call structures.

Report library bytes, expanded primitive program size, actual primitive work, abstraction-building CPU time, dreamed examples, old-task retention and new-task sample efficiency. Test macro removal and expansion: a genuine execution gain should remain understandable when macros are expanded and their work is charged. Evaluate learned RETURN separately from a supplied call stack.

**Decision:** Adopt a new library routine only when held-out benefit survives the whole-program-cache and total-cost controls. DreamCoder suggests the mechanism; NPI suggests a frozen-core embedding comparison. Neither warrants unbounded library growth or discarding native math.

### P7 / H7: Scale inference-time search only when needed

**Hypothesis:** Beyond the exhaustive-search regime, learned proposal distributions and risk-seeking updates improve best-of-budget query success over random search and ordinary policy gradients.

Scale grammar size gradually while preserving a small exhaustive subset. Compare uniform sampling, beam, local repair, a priority queue, ordinary policy gradient and risk-seeking training with independently tuned hyperparameters. Match candidate evaluations and include constant-fitting iterations, duplicated expressions and training/search overhead. Record one predeclared selected answer as well as best support fit; use Pareto-front recovery only as a separately labeled diagnostic.

**Decision:** Use risk-seeking updates only after they beat simpler alternatives. Preserve nested periodic compositions and all held-out expression families; do not import DSR's scientific-expression constraints if they remove our target behaviors.

### P8 / H8: Separate output physics from computational control

**Hypothesis:** Explicit excitation/resonance separation improves controllable vowel resynthesis over a pitch-scaled learned cycle, while learned control offers a measurable benefit over fitting native DSP parameters directly.

Begin with synthetic, known formants and pitch trajectories; compare native parameter fitting, a learned parameter predictor, the existing harmonic-cycle model, and a DDSP-inspired harmonic/noise alternative. Change pitch while holding formants fixed, then vary formants with pitch fixed. Test unvoiced intervals and held-out transitions before consonant/word claims. Use multiresolution spectra, pitch/formant errors and continuity, followed by controlled listening. Keep teacher speech software out of inference.

In a separate representation comparison, test correctly initialized SIREN, Tanh, Fourier features and native analytical signals under matched label budgets and measured training time. Evaluate derivatives and aliasing as well as reconstruction. These tests concern signal representations; they do not substitute for H1-H6.

**Decision:** Retain output modules as interchangeable interfaces to the core until a control/transfer benefit is shown. Do not interpret better audio as an architectural generalization result.

### P9 / H9: Test cross-modal and compiler transfer

**Hypothesis:** Training on a source modality or program representation improves a different target task beyond both fresh and total-budget target-only controls.

For cross-modal transfer, use related mathematical tasks rendered with different coordinate/observation interfaces. Keep exact latent task identities disjoint across source and target test sets. Compare shared and separate cores, related/unrelated source training, target-only equal-label/equal-total-budget training, and frozen-core/adapter/full-tuning conditions. Measure target learning curves, retention and total compute. Reusing exactly the same task with a new renderer is an interface-transfer diagnostic, not unseen-algorithm transfer.

For compiler representations, compare I/O only, raw ARM64 bytes, decoded instructions, normalized operands, LLVM IR and data-flow graphs on the same semantic program corpus. Keep source identity grouped across optimization levels. Add representations separately before combining them. Use trace-aligned subgoals/repair as a distinct objective from auxiliary trace prediction. Match model capacity and training budgets, include shuffled/incorrect representation controls, and retain native-emulation cross-checks.

**Decision:** Report negative transfer by operation/modality and held-out compiler configuration. Numerical examples alone may remain optimal for identifiable polynomial tasks. This paper set motivates representation and execution controls; it does not establish that machine-code supervision adds value.

### Resource and preservation protocol

Use the existing Apple Silicon environment and sequential pilot runs. Start with bounded stores, small models and batched support sets. Target active MLX allocation below the existing 2 GiB study limit, record CPU RSS separately, and stop/reduce the workload before unified-memory pressure compromises the 16 GB system. Estimate runtime from a short pilot before committing all seeds. Training budget, search budget and memory budget are separate constraints.

Every new run gets its own artifact directory. No archived checkpoint is overwritten. The baseline archive and its 703-file manifest remain unchanged. Preserve unfavorable seeds, failed hardening, stalled search and negative transfer with the same reporting prominence as positive outcomes. Update the learned/constrained/external inventory for every tested component, including register storage, action masks, random-number generation, numeric parsing, renderers and native goal checking.

## Source-code license inspection

No existing implementation was incorporated, installed or executed for this review. The table records repository-level evidence checked on 24 November 2026, pinned to the inspected commit. This is a reuse triage, not a claim that every dependency, data file or checkpoint shares the root license. Before copying files, inspect their own headers, bundled dependencies, NOTICE files, data/weight terms and the exact target commit. A paper's publication license does not grant a license to its implementation or dataset.

| Paper/system | Inspected source evidence | Observed license / disposition |
| --- | --- | --- |
| ExeDec | [google-deepmind/exedec LICENSE](https://github.com/google-deepmind/exedec/blob/ef046ce2cc3fcd024e32f5dfe00e69700dac82ed/LICENSE) | Apache-2.0; retain applicable notices, license and modification attribution if later reused |
| CrossBeam | [google-research/crossbeam LICENSE](https://github.com/google-research/crossbeam/blob/c43cb523fa9887513fb18bf088eb588f3fec5835/LICENSE) | Apache-2.0; same file/dependency-level follow-up required |
| LPN | [clement-bonnet/lpn LICENSE](https://github.com/clement-bonnet/lpn/blob/0adfe56b86d2cba5ae5794edb02da6399a96d98a/LICENSE) | Apache-2.0; linked by the paper's arXiv page |
| SED | [sunblaze-ucb/SED LICENSE](https://github.com/sunblaze-ucb/SED/blob/ab7772927aae81e4ea8bd92980d7b64281467bd8/LICENSE) and [paper-identifying README](https://github.com/sunblaze-ucb/SED) | MIT at repository root; README says based on nearai program-synthesis code. Inspect inherited file notices before reuse; a permissive root is not a complete provenance audit |
| DreamCoder | [ellisk42/ec LICENSE](https://github.com/ellisk42/ec/blob/cb0e63f5c33cd2de360b791038b0f5272750270e/LICENSE) | Root text is MIT, but its copyright line names Google/AngularJS. This anomalous attribution is recorded, not silently replaced. Resolve relevant-file provenance before incorporating research code |
| DSR | [brendenpetersen/deep-symbolic-regression LICENSE](https://github.com/brendenpetersen/deep-symbolic-regression/blob/8348d5b08d1eef6170fdbfd222a492ded990ea12/LICENSE) | BSD-3-Clause; preserve notices/conditions and observe nonendorsement clause if reused |
| DDSP | [magenta/ddsp LICENSE](https://github.com/magenta/ddsp/blob/676aa9d8016e9b0e962d02cb9133081439e4a435/LICENSE) | Apache-2.0; pretrained CREPE, source audio and other assets need separate terms checks |
| SIREN | [vsitzmann/siren LICENSE](https://github.com/vsitzmann/siren/blob/4df34baee3f0f9c8f351630992c1fe1f69114b5f/LICENSE) | MIT; image/audio/geometry assets are not automatically covered by this code license |
| Neural Programmer | [tensorflow/models root LICENSE](https://github.com/tensorflow/models/blob/8f3b2e48fff92a7fa8d504908b51a6eb51e868a0/LICENSE) inspected as a historical lead | Root text specifies Apache licensing for listed directories, but the queried research/neural_programmer path returns 404 at the inspected version. No exact implementation/license provenance verified; no code reuse approved by this review |
| NPI | Paper and author-attributed sources searched; third-party reproductions exist | No verified author implementation/license identified in this review. Reproduce from the paper or inspect a specific implementation separately before incorporating it |
| NLI | Paper/arXiv and publication search inspected | No verified implementation repository/license identified. Do not infer permissive code terms from the paper or from LPN's repository license |

Saved root-license texts and GitHub response metadata are in the source ledger directory. License observations do not imply that copying is needed: the first experiments can be implemented independently from the described mathematical methods in the existing MLX framework.

## Outstanding research questions

- Can a learned vocabulary yield stable operations on unseen states, rather than tokens that only work inside one trained mixture or task distribution?
- Does adaptive recurrent execution improve generalization once a feed-forward controller sees the complete register state and receives equal supervision?
- Can support-only evidence distinguish a correct algorithm from a short spurious program, especially with approximate arithmetic and noise?
- Can a model learn when to stop, return, revise or allocate another register without software goal checking performing the decision?
- Do predicted subgoals and aligned traces add information beyond extra labels, capacity and candidate evaluations?
- Can explicit abstractions and learned token semantics coexist without collapsing precision or losing the ability to audit executed work?
- Does source training improve another modality at equal total cost, rather than merely making a shared interface possible?
- When does code, IR or data-flow add information beyond numerical demonstrations, and which compiler invariances are actually learned?

A convincing next result is a reproducible improvement on one of these questions with a surviving matched baseline. A unified computational architecture should be assembled from those findings, including negative ones.
