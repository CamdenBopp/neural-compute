# Research following the speech probe release

## Learning a fresh time warp from a speech demonstration

Two fresh continuous one-bend warps per recording gave 74 tasks from 37 speech recordings and two speakers. The learner saw a full 4,093-sample source crop and sparse transformed amplitudes at known times. Gain was fixed at one. The scalar arm kept only amplitudes identifying a unique source position within the noise tolerance. The chain arm additionally discarded source positions that could not be reached from adjacent probes under a supplied bound of five source samples per output sample, allowing one extra index for rounding. Both fitted the same trainable one-hinge model, initialized from the same visual bank. The oracle supplied the exact positions. Agreement measures exact source indices at three new lengths, with abstentions scored zero. [Protocol](speech-warp-7qwli26e/protocol.json) · [Per-task decisions](speech-warp-7qwli26e/results.json)

| Queries | Bounded noise in PCM units | Scalar | Chain | Exact positions supplied |
|---:|---:|---:|---:|---:|
| 16 | 0 | 55.97% | 59.98% | 96.75% |
| 16 | ±2 | 14.80% | 26.91% | 96.75% |
| 40 | 0 | 65.50% | 77.61% | 98.04% |
| 40 | ±2 | 43.70% | 55.64% | 98.04% |

In the primary 40-query noisy condition, the constraint increased certain labels from 5.19 to 12.23 per task and fit coverage from 40/74 to 46/74. Averaged across the two tasks per recording, 27 clips improved, two worsened and eight tied. The chain achieved 26.28% on Speech Commands and 66.51% on LJ Speech. Each collection contains a single speaker in this experiment, so speaker and corpus effects are confounded. All retained singleton indices were checked against the hidden generator after matching. This tests sparse correspondence recovery with known gain, bounded error and known time-warp family. It gives no estimate of a visual initialization advantage or perceived audio quality.

## Spending the same 40 queries on neighboring speech samples

Three new warps per recording tested five query layouts with one randomly located consecutive packet per equal time stratum. Each layout saw the same crop, warp and bounded noise field. The same slope constraint and tuned one-hinge learner were used throughout. The planned primary comparison (pairs versus singles) increased exact held-out source-index agreement from 69.21% to 82.05% over 111 tasks, counting abstentions as zero. Fitted tasks rose from 82 to 98. [Protocol](speech-packets-k5zu99nq/protocol.json) · [Decisions](speech-packets-k5zu99nq/results.json)

| Samples per packet | Certain positions out of 40, mean | Accuracy with slope constraint | Accuracy with exact positions |
|---:|---:|---:|---:|
| 1 | 14.52 | 69.21% | 98.09% |
| 2 | 24.68 | 82.05% | 98.05% |
| 4 | 30.20 | 85.40% | 98.03% |
| 5 | 30.66 | 84.23% | 97.10% |
| 8 | 31.30 | 80.22% | 93.39% |

A separate seed tested singles and the exploratory winner (groups of four) on 111 fresh warps of the same recordings. Groups of four improved exact agreement from 63.60% to 81.95% and fit coverage from 77/111 to 99/111. A bank of 48 equally spaced native hinges with identical tuning achieved 63.64% and 81.20%. At width four the image-trained initialization gain was 0.75 percentage points. Post-hoc 95% paired bootstrap intervals resampling the 37 recordings (10,000 draws, seed 44) were +11.30 to +26.17 points for layout and 0.00 to +2.16 points for initialization. These intervals describe variation between these recordings, which represent only two speakers. The results support a local sampling advantage under known gain and a supplied slope bound. [Confirmation protocol](packet-transfer-yggl6y7b/protocol.json) · [Paired results](packet-transfer-yggl6y7b/results.json)

## Reusing a speech-trained time bend in an image

The learner fitted one-bend time warps on noisy human speech crops starting from a numerical hinge grid. It recovered enough correspondences to store a hidden feature on 64 of 74 tasks. Each target image used uniquely colored columns and independently drawn endpoint and bend heights. The shared condition reused the location of the bend. An unrelated condition drew a new location. Axis binding, the one-bend family, unity audio gain, the speech slope bound and the image color lookup were supplied. Each result averages exact source-column agreement at widths 127, 257 and 641. The ten missing speech features remained in the denominator, with identical tuned-grid fallback for the keyed arms. [Protocol](speech-to-columns-zpaa85g8/protocol.json) · [Primary results](speech-to-columns-zpaa85g8/results.json) · [Saved audio features](speech-to-columns-zpaa85g8/speech-features.npz)

| Eight observed columns | Shared bend | Unrelated bend |
|---|---:|---:|
| Supplied speech feature key | 79.95% | 16.70% |
| Shuffled feature key | 20.75% | 16.20% |
| Blind search, frozen speech bank | 77.94% | 57.06% |
| Blind search, frozen numerical grid | 64.26% | 66.66% |
| Blind search, tuned speech bank | 82.24% | 78.97% |
| Blind search, tuned numerical grid | 81.99% | 80.01% |

The final speech-tuning arm and a removal control were added in a same-seed diagnostic replay. All 2,220 original records reproduced exactly. Replacing the matched speech feature with a duplicate of another reduced frozen blind accuracy from 77.94% to 58.78% on shared bends. This supports lookup of a specific learned geometry. With target-side tuning, both initializations reached about 82% on shared bends. This tests coordinate reuse in synthetic image distortions. Shared structure was assigned by the experiment, and there is no semantic image-generation or autonomous modality-binding test. [Diagnostic results](speech-to-columns-jr44ruky/results.json)

## Inferring the spatial binding of a stored time feature

Sixteen supplied pixel correspondences on a 509×509 grid identified the output coordinate to change and constrained the relative contributions of horizontal and vertical position to the input of a hinge. Each of 74 audio-task bend locations had fresh image readouts, one cardinal and one off-grid interior projection. Search enumerated five convex projections and two output channels. Continuous refinement adjusted projection and bend by minimizing the same training error. Evaluation counted exact source pixel pairs on 83×127 and 179×103 grids. [Protocol](image-binding-n6i3thig/protocol.json) · [Task results](image-binding-n6i3thig/results.json)

| Model | Cardinal accuracy | Off-grid interior accuracy |
|---|---:|---:|
| Fixed horizontal input and output, speech features | 28.12% | 2.08% |
| Search over five directions, speech features | 91.02% | 9.57% |
| Continuous refinement, speech initialization | 95.89% | 92.56% |
| Continuous refinement, native initialization | 95.47% | 92.03% |

Search chose the correct output channel on all 148 tasks. Continuous refinement from the speech bank had median absolute projection-coefficient error 0.00031 on interior directions. Input and output coordinates, a single convex projection, the single-hinge family, and a copied second coordinate were supplied. These trials measure binding inside that family with exact correspondences.

A fresh paired study tested the tuned native model on 96 one-bend warps and the same warps with an extra localized tent-shaped displacement. After fitting on 16 observations, a gate allowed at most one source-pixel error on each axis at every independent verification point. With 4, 16 and 64 verification points it accepted respectively 18, 4 and 0 of the 96 local perturbations. For the supported family it accepted 87, 78 and 73. Only one of the 73 supported cases accepted at 64 points reached 99% exact pixel agreement across the unseen rectangular grid. Sparse, one-pixel-tolerant verification detected this specific misspecification with enough samples but was a poor certificate of exact rendering. [Gate protocol](binding-gate-z4tm60s3/protocol.json) · [Decisions](binding-gate-z4tm60s3/results.json)

## Growing and routing a local correction

Each task supplied 64 exact source-pixel correspondences to fit a one-bend warp and an expanded candidate. Another 32 decided whether to keep the expansion, requiring an improvement of at least one squared reference pixel in mean validation error on the predicted channel. Final agreement used all 18,437 pixels of a separate rectangular resolution. The learner fitted a triangular basis with adjustable location, width and signed amplitude. It could also revise the base when expanded. Every arm received the same labels. This is numerical model selection over a supplied correction family.

In the first 96 paired task specifications, with the correction direction tied to the main warp, selected accuracy improved from 54.11% to 95.35% for triangular displacements and from 53.86% to 91.69% for smooth displacements. Only one plain task grew a correction. For triangles running along a different direction the result was 52.55%, versus 51.83% with the base alone. [Protocol](local-image-repair-l9ll0zym/protocol.json) · [Fitted models and results](local-image-repair-l9ll0zym/results.json)

A fresh 96-task paired comparison allowed the correction to search nine uniformly spaced directions plus the fitted base direction, then refine its projection continuously. Same base models, data and selection threshold.

| Distortion | Base | Tied direction, selected | Independent direction, selected | Independent corrections kept |
|---|---:|---:|---:|---:|
| Plain one-bend warp | 98.20% | 98.20% | 98.20% | 0/96 |
| Triangle on same direction | 52.25% | 95.74% | 94.69% | 94/96 |
| Smooth bump on same direction | 51.97% | 92.73% | 90.95% | 94/96 |
| Triangle on different direction | 48.98% | 49.82% | 92.04% | 87/96 |

More freedom helped when the defect truly had a separate direction and modestly reduced accuracy on same-direction defects. The experiments include a single local deformation and known correspondences. They leave discovery of correction types and skill persistence across tasks open. [Tied results](local-image-repair-hp5iygxe/results.json) · [Independent routing results](local-image-repair-_d7alxp1/results.json)

## Blind reuse of a saved localized repair

Loaded all 87 validation-selected corrections from the prior 96 cross-axis image tasks. Each new task had a known affine background and a fresh signed correction strength. Given 24 quantized output coordinates, the learner fitted one amplitude per frozen candidate and selected the smallest training error, with the unmodified background also available. The primary metric counts exact source columns on pixels where the true warp changes the rounded background lookup. Scoring averaged within each task and then across all 96, including nine for which the original acquisition did not retain a feature. A separate full-grid score includes unchanged pixels. The test resolution was 137×193. [Protocol](repair-library-cgkyr8dt/protocol.json) · [Results](repair-library-cgkyr8dt/results.json)

| 24 probes | Recurring geometry, changed pixels | Recurring geometry, full grid | Novel geometry, full grid |
|---|---:|---:|---:|
| Background alone | 0% | 87.35% | 87.07% |
| Learned library | 63.78% | 94.63% | 84.12% |
| Matching entry removed | 10.64% | 83.99% | 84.11% |
| Equal-size random dictionary | 11.08% | 84.30% | 83.91% |
| Supplied exact shape | 90.92% | 99.10% | 98.54% |

Blind retrieval selected the original matching entry on 72/96 recurring tasks. New strengths, backgrounds and observations changed while geometry recurred by construction. The archive carried specific reusable shapes. Retrieval could damage the rest of an image when the needed shape was absent.

A new seed tested a rejection rule on the same budget: use the fitted correction only if the background contradicts a measured quantization interval and the candidate explains every probe to within one reference pixel. On plain tasks full agreement improved from 98.33% to 100%. On novel shapes it improved from 84.22% to 87.27%, slightly below the background-only 87.79%. On recurring shapes full agreement moved from 94.45% to 94.63% but changed-region agreement fell from 58.82% to 52.98%. The rejection rule uses the retrieval observations, not independent verification. [Follow-up protocol](repair-library-er0_wqwx/protocol.json) · [Decisions](repair-library-er0_wqwx/results.json)

## Asking which pixel would distinguish the remaining repairs

An explicit query policy tracked feasible signed-amplitude intervals for 87 frozen shapes. Each task started with the same four random labels for both policies. Later queries maximized the predicted variance of the remaining shapes and their amplitude interval endpoints over a 512-pixel candidate pool. Random sampling used the identical pool, candidate updates and fit. New backgrounds and strengths were sampled for all 96 archive task identities, alongside paired novel shapes and unchanged backgrounds. The primary 16-query comparison yielded 61.16% versus 48.79% exact source columns among changed pixels for recurring shapes (adaptive versus random). Whole-grid scores were 96.00% versus 93.19%. At 24 targeted queries no novel or plain task received a repair. [Protocol](active-repair-hwv2pkcc/protocol.json) · [Queries and decisions](active-repair-hwv2pkcc/results.json)

Stopping at a single plausible repair with a narrow amplitude interval took 8.58 queries on average for recurring shapes and 8.81 for novel shapes (empty hypothesis sets also stopped). It applied a library correction to 39/96 novel shapes. A surviving hypothesis can appear certain because the true geometry is absent. On unchanged backgrounds all repairs could still have zero strength, and both policies spent their full 24 queries.

A fresh seed compared immediate stopping with up to four extra targeted or random queries after a provisional singleton. All variants stopped upon eliminating every repair and shared a total cap of 24. The recurring geometries are the same archived families across both experiments. [Confirmation protocol](active-repair-2_jktx3n/protocol.json) · [Decisions](active-repair-2_jktx3n/results.json)

| Stopping policy | Novel tasks assigned a repair / 96 | Mean novel queries | Recurring changed-pixel accuracy | Mean recurring queries |
|---|---:|---:|---:|---:|
| Immediate | 32 | 8.04 | 64.80% | 8.14 |
| Targeted confirmation | 1 | 8.46 | 63.07% | 11.07 |
| Random confirmation | 12 | 8.95 | 64.85% | 11.30 |

The confirmation evidence supports targeted challenges under this known-background, bounded-amplitude simulator. Confidence and stopping are externally specified. The experiment does not establish learned query selection, unrestricted novelty detection or a guarantee for unseen image families.

## Learning when to stop requesting evidence

Three ridge regressions learned the estimated value of continuing at 4, 8 and 16 probes, with a maximum of 24. Training worked backward from recorded trajectories. Features included the number of feasible shapes, the fitted strength and changes since the previous decision. The controller had no access to case identity, true shape, cohort or test accuracy at decision time. The four folds withheld repair identities from controller training. The retrieval library still contained all previously archived repairs. Two archived trace seeds supplied training outcomes and three new seeds supplied 864 test episodes from 96 identities. The query policy and hypothesis update remained hand-designed.

At a cost of .001 full-grid agreement per query, the learned controller averaged 9.26 queries and 94.26% exact agreement versus 16 and 94.52% for the training-selected fixed budget. Mean net reward rose from .92918 to .93332. Novel cases assigned an archive repair rose from 3/288 to 19/288. [Protocol](learned-stopping-zmg8rov3/protocol.json) · [Controller weights](learned-stopping-zmg8rov3/controllers.json) · [Decisions](learned-stopping-zmg8rov3/results.json)

A follow-up charged an extra .25 reward units for applying an archived shape in a novel training case. It compared both controllers on three further fresh observation seeds, retaining the same grouped folds and source training traces. The higher-penalty rule used 11.42 queries with 94.22% exact agreement and 0/288 novel accepts. On the identical episodes, the original rule used 9.18 queries with 94.13% agreement and 13/288 novel accepts. Fixed 16 achieved 94.34% and 1/288. Plain inputs used eight probes with the risk-trained rule, recurring inputs 14.35 and novel inputs 11.92. The penalty and cohort mixture were chosen experimentally. The absence of observed novel accepts on these generated cases does not certify safety on other distributions. [Follow-up protocol](learned-stopping-de83e4ds/protocol.json) · [Decisions](learned-stopping-de83e4ds/results.json)

## Retrieving repairs with an unknown background

Each episode used a new continuous affine background (intercept and two slopes), optionally with a bilinear interaction, plus a recurring repair, a novel repair or no repair. The measurements were quantized source columns at width 509. At the primary 24-query budget, 16 observations fitted the background and candidate strength, and 8 independent observations selected whether to use the repair. Evaluation used a separate 137×193 grid. The archive, signed amplitude bounds and functional forms were supplied. [Protocol](unknown-background-kvu1d_4e/protocol.json) · [All budgets and decisions](unknown-background-kvu1d_4e/results.json)

| Recurring shape on affine background, 24 queries | Exact changed pixels | Exact whole grid |
|---|---:|---:|
| Supplied exact background | 31.96% | 91.88% |
| Estimate background first by ordinary least squares | 14.76% | 46.25% |
| Estimate background first by robust regression | 29.57% | 80.75% |
| Jointly fit plane and repair | 45.81% | 82.13% |

Validation compared the combined fit with a separately fitted background-only model. This can credit a correction for improving the background fit. Joint fitting accepted 73/96 recurring and 56/96 novel cases, versus 42 and 31 with the supplied background. The changed-region score alone therefore overstates the benefit versus knowing the background. On bilinear backgrounds, forcing a plane achieved only 18.95% whole-grid agreement on recurring repairs and applied a repair to 31/96 unchanged backgrounds. Adding the bilinear term raised whole-grid agreement to 82.61% and reduced unchanged-background repair applications to zero.

A fresh paired diagnostic required that removing the correction while holding its fitted background fixed also worsen validation SSE by more than one squared reference pixel. For planar models on planar backgrounds, novel repair assignments fell from 55/96 to 30/96, but recurring whole-grid agreement fell from 84.96% to 68.67%. For bilinear models on bilinear backgrounds novel assignments fell from 53 to 28, and recurring agreement fell from 83.41% to 67.76%. On rejection both policies reverted to the original separately fitted background. Independent validation on eight points cannot resolve every localized effect. Training and evaluating the background estimate independently of the repair decision remains open. [Diagnostic protocol](unknown-background-888m88cd/protocol.json) · [Matched decisions](unknown-background-888m88cd/results.json)

## Keeping a background update after rejecting a repair

Three fresh observation seeds tested the same 96 recurring geometries, novel shapes and plain controls per seed. On each fit the component gate made exactly the same repair decision across four fallback policies. A rejected repair could restore the original least-squares background, keep the jointly fitted background, select between those two by validation error, or additionally consider a robust fit. All methods saw the same 16 fitting and eight validation correspondences at the primary budget. Agreement measures exact source columns over a separate 137×193 grid. [First seed](unknown-background-0wemog_j/results.json) · [Second seed](unknown-background-yp_2jfws/results.json) · [Third seed](unknown-background-vt1774q9/results.json)

Across the 156 rejected familiar plane episodes, reverting scored 52.21%, retaining scored 82.81%, and validation selection between the two scored 80.88%. Across all 288 familiar plane episodes, reverting versus retaining gave 70.17% versus 86.74%. Novel full-grid agreement rose from 51.94% to 69.25%, while plain agreement fell from 95.80% to 94.07%. The same 80/288 novel shapes were assigned an archive entry in all four arms. Retention changed rendering independently of the reuse decision.

A fourth fresh seed tested retaining after rejection only when the original background fit had a maximum training error greater than one reference pixel. This is an empirical threshold, with known quantization and no added noise. Full-grid agreement on planar tasks was:

| Cohort (96 each) | Revert | Always retain | Retain above threshold |
|---|---:|---:|---:|
| Familiar repair | 69.96% | 86.69% | 86.85% |
| Novel repair | 54.93% | 70.88% | 71.21% |
| Plain | 95.62% | 93.57% | 95.62% |

The threshold kept revised backgrounds on 39 of 46 rejected familiar tasks, 53 of 67 rejected novel tasks and zero plain tasks. It left 29/96 mistaken library applications on novel shapes. For bilinear backgrounds forced into planar fits, agreement on recurring cases was only 20.25% with the threshold. These experiments isolate parameter retention in a supplied background family. [Threshold protocol](unknown-background-kmoizwhn/protocol.json) · [Decisions](unknown-background-kmoizwhn/results.json)

## From an empty repair library to reuse on a second task

Three independent runs each introduced 48 fresh local triangular distortions and 16 undistorted controls in anonymous shuffled order. Each lesson supplied 80 fitting and 32 separate admission measurements. The learner searched a numerical grid and refined center, width and direction, fitting an unknown affine background and signed strength jointly. Only the shape weights survived admission and were reloaded from disk. Across libraries, 137/144 distorted lessons and 0/48 plain lessons were retained. Task IDs were used only for diagnostics and the removal control. All repeat tasks, including failed acquisitions, remained in the denominator.

At 24 fresh fitting examples, new strengths and new backgrounds, blind lookup reached 74.31% exact changed-pixel agreement on recurring shapes, versus 33.45% for fresh grid search and refinement, 10.03% after replacing the specific archived entry with a duplicate, and 10.19% for a random equal-sized bank. Whole-grid agreement was 91.61% versus 83.38% for fresh fitting. On novel shapes full-grid agreement reversed to 56.74% versus 84.88%. These are synthetic source-coordinate distortions of a supplied family; scores refer to a separate 137×193 resolution. [First run](empty-library-wewyertr/results.json) · [Second](empty-library-12909p0y/results.json) · [Third](empty-library-92n1vlk_/results.json)

Three additional independently grown archives tested selection between background alone, retrieval, and fresh discovery using 16 examples for fitting and eight for validation, then refitting the chosen method with all 24. On 432 equally weighted familiar, novel and plain episodes the selected method achieved 88.72% full-grid agreement, versus 87.05% for always fitting fresh, 81.88% for always retrieving and 81.35% for background alone. The selector chose the library on 101/144 recurring tasks, but also on 29/144 novel tasks and 27/144 plain tasks. It achieved 90.97%, 79.22% and 95.98% on those three cohorts respectively. Selection and admission remain explicit algorithms. These experiments demonstrate learning reusable shape parameters in external memory; neural weight internalization, autonomous operation invention and cross-modal reuse of these particular repairs remain open. [Routing protocol](empty-library-ewejixms/protocol.json) · [First routing run](empty-library-ewejixms/results.json) · [Second](empty-library-m8fvf2do/results.json) · [Third](empty-library-mloku58f/results.json)

## Distilling acquired repair functions into weights

Three independently acquired libraries supplied one numerical target channel per retained repair, 137 channels in total. A shared network of 96 sine/cosine frequency pairs learned all channels from randomly sampled coordinates, with a learned linear output per channel. Matched training used 1,500 batches of 256 coordinates per library. Frozen random frequencies with trained readout controlled for the contribution of learning the shared features. Evaluation loaded saved weights and selected a response channel by fitting the existing numerical router to 24 image correspondences. It included all 144 original tasks, including failed acquisitions, with fresh strengths, planes and query points. [Protocol](repair-distill-br5ivn2e/protocol.json) · [Downstream scores](repair-distill-br5ivn2e/results.json)

| Function representation | Recurring changed-pixel agreement | Whole-grid agreement |
|---|---:|---:|
| Explicit acquired archive | 74.91% | 90.96% |
| Trained readout on fixed random frequencies | 17.63% | 43.86% |
| Learned frequencies and readout | 31.04% | 59.79% |

A subsequent specialist student represented each repair with three weights and a supplied unit-height triangular activation. A numerical solver recovered a squared affine form from positive outputs and factored it to estimate weights. It received the same stable channel convention and no teacher parameters. Of 137 retained functions, 120 were reproduced within maximum error 1e-7 on a 4,096-point audit after 64 shared teaching coordinates. All 137 passed after 256. On a separate 8,192-point check the maximum discrepancy was 1.38e-13 or less across all three libraries. At 256 teaching points downstream changed-pixel agreement was 75.76%, versus 74.91% for the original library. Four of 144 sparse retrieval episodes changed selected channel, all tied within 1e-14 in training SSE. Treat downstream differences at this level as tie sensitivity. [Specialist protocol](structured-repair-8h6e_4um/protocol.json) · [Results](structured-repair-8h6e_4um/results.json)

The specialist is an equivalent three-parameter encoding per repair and has no storage advantage over the original three-value entry. It uses a predetermined activation and one head per admitted skill. The generic student's runtime forward pass needs only its checkpoint and coordinates, while evaluation uses the archived teacher as a benchmark. Neither architecture learns routing or invents a new activation. This establishes numerical distillation under explicit assumptions and leaves independent, unkeyed internalization open.

## Selecting a repair activation from unnamed examples

Fresh spatial geometries generated a unit-height linear tent, squared tent, raised cosine, continuously powered tent or asymmetric tent. Candidate models fitted weights to numerical outputs with no family label. A distinct 32-coordinate set selected the family, a further 32 decided admission (at least three nonzero outputs and maximum error at most .025), and 2,048 unseen coordinates audited the same tolerance against unquantized truth. With 192 8-bit fitting labels, selection identified 174/180 in-menu lessons. Of those 180 lessons, 155 passed admission and all 155 met the audit tolerance. Of 60 continuously powered lessons, 18 passed and 13 met tolerance. None of 60 asymmetric lessons passed. [Protocol](anonymous-forms-g4prly3v/protocol.json) · [Results](anonymous-forms-g4prly3v/results.json)

On a new seed, expanding the menu with symmetric exponents from .7 to 2.8 raised audited admissions on 60 continuously powered lessons from 16 to 51. It admitted four asymmetric examples, all failing the independent audit, versus zero asymmetric admissions with the original menu. These thresholds establish finite-sample accuracy on normalized numerical functions. [Expanded comparison](anonymous-forms-7e5s7zjz/results.json)

A third cohort compared equal versus independently selected flank exponents from four supplied powers, with the same signed-coordinate fitter, data, validation and gate. Among 72 mixed in-menu lessons, allowing separate powers recovered the true ordered pair on 71 and admitted 61, all meeting audit tolerance. The symmetric restriction admitted 12, all failing audit. On 72 off-grid exponent pairs, separate powers admitted 44, of which 27 met tolerance; on 72 two-peak profiles neither arm admitted any. On equal-power controls the separate arm admitted 61 with one audit failure, versus 61 with none for the constrained arm. Input projection slopes were positive, peak height one, and the split at the peak and possible transformations were supplied. This is selection and recombination of operations in a defined vocabulary. [Two-sided protocol](two-sided-forms-j33e9bh7/protocol.json) · [Results](two-sided-forms-j33e9bh7/results.json)

## Learning a spatial profile without a supplied peak or flank grammar

An unknown convex mixture of x and y produces one coordinate. The learner estimated its direction by leave-one-out interpolation error, then inserted a knot at the largest observed interpolation residual until training error was within 2/255 or 24 knots were used. The same-direction control used the same count of uniformly spaced knots and fitted their heights by least squares. The learner saw quantized numerical outputs. Peak count, peak location, exponent and left/right split were withheld.

On 64 new two-peak tasks with 192 fitting samples, mean worst-point error on 4,096 unseen coordinates was .0997 for adaptive knot placement and .3676 for uniform knots. Six versus zero met the .025 maximum-error tolerance. Supplying the true direction yielded .0996 with adaptive knots. With 768 fitting samples the learned-direction result improved to .0239 with 44/64 meeting tolerance. The 32-probe gate accepted 61/64 at that budget, so acceptance overstates audited fidelity. For crossed peaks running along two different directions, no model met tolerance. [Protocol](free-knots-l8i0vpmn/protocol.json) · [Fitted knots and audits](free-knots-l8i0vpmn/results.json)

A fresh cohort held total acquisition cost at 192 probes. All policies estimated the same direction from the first 96 scattered examples and froze it. Additional probes were scattered, stratified uniformly along the spatial diagonal, or dynamically placed on the diagonal in wide intervals adjacent to changes in estimated slope. The diagonal is supplied as a measurement strategy because the convex projection of (t,t) equals t at every candidate direction. On two-peak tasks the adaptive policy achieved .0419 mean worst-point error and 41/64 passed audit; scattered probes gave .1007 and 4/64, uniform diagonal .0858 and 1/64. For single asymmetric off-grid powers the respective pass counts were 41, 8 and 11. None passed the crossed-direction control. This is learned knot placement and function fitting inside a supplied one-dimensional projection model. The query and fitting procedures are explicit. [Acquisition protocol](active-profile-utslt6xm/protocol.json) · [Per-task comparisons](active-profile-utslt6xm/results.json)

## Growing a second direction and choosing how profiles overlap

Each image contained one or two spatial ridges. The learner saw 192 quantized values of the combined response, fitted up to two candidate directions and profiles, and used 32 additional examples to choose whether to grow. Each component was a bounded triangular profile with optionally adjustable left and right powers. A greedy grid initialization plus joint numerical refinement fitted directions, centers, widths, heights and powers. Components initially combined by maximum. Independently observing both component targets at the training positions provided a diagnostic with extra supervision. Every strict pass required maximum absolute error at most .025 over 4,096 fresh points.

| Family, 48 cases each | One flexible ridge | Two symmetric ridges | Two flexible ridges | Validation-selected size | Separate-target flexible fit |
|---|---:|---:|---:|---:|---:|
| Single asymmetric | 46 | 0 | 36 | 46 | 46 |
| Crossed symmetric | 0 | 47 | 38 | 37 | 39 |
| Crossed asymmetric | 0 | 0 | 37 | 37 | 39 |
| Clipped addition | 0 | 0 | 0 | 0 | 0 |

The size selector grew on 45/48 crossed asymmetric and 1/48 single cases. The two-direction representation solved a task that broke the single-projection learner, using stronger priors on component shape. Extra exponent freedom reduced recovery on symmetric cases. [Protocol](crossed-growth-ldm3a_ri/protocol.json) · [Per-task fits](crossed-growth-ldm3a_ri/results.json)

A fresh comparison fitted two flexible profiles under either maximum or clipped addition, starting both from the same maximum fit. Both candidates received numerical refinement, then 16 new observations selected the operator. From 64 max and 64 additive episodes (paired geometries), uniform validation selected the generating operator on 109/128, versus 121/128 when choosing points with largest candidate disagreement from a pool of 512. Strict audit passes increased from 81 to 83, matching the 83 passes with supplied operator identity. Most residual audit failures thus persisted with the correct operator. The experiment supplied a two-operation vocabulary and search procedure. It tests operation selection and component fitting from combined examples rather than invention of a combiner. [Combiner protocol](profile-combiner-ysx6qdue/protocol.json) · [Results](profile-combiner-ysx6qdue/results.json)

## Locating components before fitting their shapes

A fresh 64 paired geometries (128 episodes) supplied the generating maximum or clipped-sum operator and 192 8-bit fitting measurements. Direct initialization released left and right exponents at the first one-ridge fit. Staged initialization fitted symmetric triangular ridges first, then released all shape parameters. Both used the same proposal grid and final flexible refinement. The two strategies have different optimization paths and need not cost equal wall-clock time. Each strict pass required maximum absolute error <=.025 on 4,096 unseen points.

| Initial fit | Maximum, passes / 64 | Clipped sum, passes / 64 |
|---|---:|---:|
| Direct flexible | 42 | 47 |
| Staged | 61 | 59 |
| Initialize at teacher parameters then refit (diagnostic) | 63 | 64 |

Selecting the smaller training error between both fits gave 121/128 passes. Adding 24 random measurements left that count at 121; local Jacobian-based experimental design raised it to 123. The larger gain in this cohort came from staging the fit. [Protocol](staged-ridges-glabxsx8/protocol.json) · [Fitted models](staged-ridges-glabxsx8/results.json)

A separate 72-geometry test sampled each component's center, width, direction, amplitude and both flank exponents independently. Maximum and clipped sum were both fitted; 16 pixel queries from a pool of 512 selected a combiner by disagreement. With the operator withheld, staged fitting passed 127/144 audits versus 86/144 for direct fitting and reduced mean RMSE from .02973 to .00773. Supplying the generating operator gave the same aggregate pass counts. Staged fitting selected the generating operator on 116/144. Identity can be difficult to infer when the profiles rarely overlap. These experiments use two supplied component slots, an explicit optimizer and a bounded family of positive ridges. [Independent geometry protocol](independent-ridges-_nxert5e/protocol.json) · [Paired decisions](independent-ridges-_nxert5e/results.json)

## Choosing how many components to retain

One to four independently sampled positive asymmetric ridges generated each image by maximum. A growth path fitted a symmetric backbone, then separately refined flexible flank powers at every candidate size. It saw 192 quantized fitting examples. With 24 random validation pixels, selecting the lowest validation MSE plus .0001 per component recovered the generating count in 114/128 cases (32 per count). The selection procedure fits all four candidate sizes; it is a retrospective width choice, not evidence of runtime savings. Audit success required maximum absolute discrepancy <=.025 at 4,096 independent coordinates.

| True components | Correct count | Selected size, strict passes | Supplied size, strict passes |
|---|---:|---:|---:|
| 1 | 32/32 | 31 | 31 |
| 2 | 28/32 | 26 | 27 |
| 3 | 30/32 | 26 | 26 |
| 4 | 24/32 | 17 | 17 |

Of the fourteen wrong counts, thirteen were underestimates. Fourteen additional episodes recovered the count but failed the rendering audit. Stopping at the first insufficient validation improvement produced 96/128 passes versus 100 for global penalized selection; fixed width two gave 38. Targeting validation queries where adjacent candidate widths disagreed raised global selection to 101 passes. [Protocol](variable-ridges-hb0b_9jc/protocol.json) · [Per-task decisions](variable-ridges-hb0b_9jc/results.json)

A fresh 32 four-component geometries tested nested evidence budgets. At 192 observations the original staged fit passed 18/32. Trying four component replacements, refitting all parameters and selecting by training error passed 21/32. With 384 observations the corresponding counts were 21 and 22. A diagnostic initialized at the generating parameters and then fitted to the same rounded labels passed 31 and 32 respectively. Repair used additional computation. These comparisons support an optimization limitation within the supplied family, including cases where doubling the evidence was insufficient. They do not establish general component discovery or uniqueness of a latent decomposition. [Repair protocol](ridge-rebuild-xy_gbg2d/protocol.json) · [Paired results](ridge-rebuild-xy_gbg2d/results.json)

## Multiple starting fits versus asking for new evidence

Forty-eight fresh four-component images supplied 192 observations each. Four restarts initialized from random 75% subsets and then refitted on all 192. Selecting by training MSE raised strict held-out passes from 20/48 to 22/48. Even retrospectively picking the best audit candidate from all five starts gave only 22 passes. Rebuilding one component also gave 22. Triggering restarts only above one 8-bit level of training RMSE used them on 20/48 tasks, retained 22 passes, and averaged .047 seconds of measured solver time per task versus .087 for unconditional restarts and .016 for one start. These times describe one local run. The trigger result concerns aggregate passes. [Protocol](ridge-restarts-h4otmxgn/protocol.json) · [Results](ridge-restarts-h4otmxgn/results.json)

On a different seed with 48 four-component geometries, three initial candidates shared 192 measurements. Adding 24 observations and applying the same full-data refit to each candidate gave:

| Probe policy | Strict passes / 48 | Median worst error on 4,096 points | Mean RMSE |
|---|---:|---:|---:|
| Initial 192 only | 27 | .0111 | .02555 |
| Random additional queries | 30 | .0052 | .02382 |
| Largest disagreement between candidates | 30 | .0038 | .02219 |
| Local sensitivity of fitted parameters (D-optimal design) | 33 | .0019 | .01944 |
| Half disagreement, half local design | 32 | .0023 | .01956 |

Local design retained all 30 random-policy passes and gained three. This modest paired difference needs replication. Fifteen cases failed under both. A candidate pool of 768 and the assumed four-ridge maximum family were supplied. The audit was separate from the probe pool and training observations. [Sampling protocol](resolve-ridges-4kq4u_db/protocol.json) · [Probe choices and errors](resolve-ridges-4kq4u_db/results.json)

## Evidence-guided proposals for missing ridges

Each four-component task supplied 192 quantized numerical observations. For each new component, pairs of unexplained bright samples with similar values and adequate separation voted for a projected direction and center. Width was sampled, amplitude was fitted, and 432 proposals were ranked before the same staged nonlinear fit. A strict pass required maximum discrepancy <=.025 at 4,096 new coordinates. Individual component recovery was audited separately by matching the four estimated response functions to the four true responses using the permutation minimizing total mean absolute error.

On 48 prospective tasks, pair proposals passed 38 versus 29 for the prior fixed grid. Shuffling the pair-derived direction assignments at each growth stage passed 39, and a half-grid half-pair search passed 37. This first comparison did not isolate an advantage to preserving the exact pair. [Protocol](pair-proposals-969rp2qr/protocol.json) · [Results](pair-proposals-969rp2qr/results.json)

| Fresh 96 four-component tasks | Images passing / 96 | Individually recovered components / 384 | Mean image RMSE |
|---|---:|---:|---:|
| Fixed grid | 39 | 222 | .03859 |
| Jittered grid | 50 | 269 | .02318 |
| Continuous uniform proposals | 52 | 274 | .02471 |
| Evidence-derived centers and shuffled directions | 65 | 328 | .00916 |
| Evidence-derived pairs | 66 | 337 | .00863 |

Pair proposals gained 17 passes and lost three compared with uniform proposals on the same images. Compared with shuffled assignments they gained six and lost five. The fixed grid uses discrete widths, while all continuous arms sample widths. Pair-derived centers are filtered to [.1,.9] while uniform centers span [.2,.8]; teacher centers lie within [.25,.75]. [Fresh-seed protocol](pair-proposals-tecq92on/protocol.json) · [Per-task results](pair-proposals-tecq92on/results.json)

On a third independent 64-task cohort, uniform proposals passed 29, evidence-derived centers alone passed 39, and evidence-derived directions alone passed 37. Sampling both derived quantities with shuffled assignments passed 44, as did preserving their pairing. The evidence supports allocating search toward promising parameter ranges; strict pass counts provide little support for the claim that the exact two-pixel association is necessary. Equal proposal counts do not imply equal compute, since the evidence-based method enumerates and weights pairs. [Marginal ablation](pair-proposals-rtpo04it/results.json)

## Learning proposal weights from simulated lessons

Two 24-hidden-unit tanh networks scored eligible pairs of unexplained bright samples. One training target indicated closeness to the center and direction of an unaccounted teacher ridge. The other marked candidates in the best decile for numerical error on independent pixels at a single trial width. Both used 300 simulated training scenes and partial explanations made from perturbed teacher slots. Both received engineered pair features including the log of the heuristic weight. During testing all partial explanations came from the learner's previous fits. All arms sampled from up to 768 eligible pairs and used the same downstream candidate evaluation, amplitude fit and numerical refinement. The unweighted arm still filtered to eligible pairs.

| Cohort and proposals per component | Hand-written | Learned geometry score | Learned numerical score | Unweighted eligible pairs |
|---|---:|---:|---:|---:|
| First 96 scenes, 432 | 73 | 76 | 69 | 67 |
| Fresh 96 scenes, 432 | 64 | 66 | 66 | 63 |
| Same fresh scenes, 32 | 60 | 55 | 53 | 44 |

Entries are images passing maximum error <=.025 on 4,096 unseen pixels after 192 quantized observations. Each scene has four ridges joined by maximum. At 432 candidates, geometry supervision produced small gains over the heuristic on both cohorts. At 32 the hand-written policy beat either frozen learned policy. Numerical supervision supplied a candidate score without consulting component identity, but training states still used teacher slots. These runs do not establish autonomous proposal discovery, a reliable general advantage over the heuristic, or generalization to a different scene distribution. [Training protocol and checkpoints](learned-pairs-5zzph0pt/protocol.json) · [Initial test](learned-pairs-5zzph0pt/results.json) · [Frozen models, 432 candidates](learned-pairs-j76clr2w/results.json) · [Frozen models, 32 candidates](learned-pairs-_h9me37y/results.json)

## Training proposal weights from fitted states and numerical feedback

A 24-hidden-unit network received candidate-pair features from partial fits produced by the existing optimizer using uniform sampling of eligible pairs. The training signal ranked candidates by how much they reduced numerical error on independent observations. It used 300 simulated training scenes. Ground-truth component identity and parameters were excluded from proposal training after generating observations. The behavior policy was uniform over eligible pairs; this is offline training from fitter-generated states. A second network removed the explicit log heuristic feature. Geometry and residual features, the eligibility rule, and the four-slot architecture remained supplied. Each test had 192 quantized fit observations and a separate 4,096-point audit at .025 maximum error.

| Policy | 32 candidates, strict passes / 96 | 432 candidates, strict passes / 96 |
|---|---:|---:|
| Uniform eligible pairs | 48 | 63 |
| Hand-written weighting | 64 | 62 |
| Numerical network trained on perturbed teacher states | 56 | 69 |
| Numerical network trained on fitted states | 59 | 69 |
| Fitted-state network without explicit heuristic score | 58 | 64 |

The networks trained without privileged states retained usable proposal rankings, with limited evidence that changing the training state source improved end-to-end recovery. [Protocol](experience-pairs-t5vu832c/protocol.json) · [Weights without the heuristic feature](experience-pairs-t5vu832c/without-score.npz) · [Results](experience-pairs-t5vu832c/results.json)

A subsequent 32-candidate experiment tuned sampling concentration on 48 development scenes. We independently selected among exponents .5, 1, 2 and 4 by strict passes, using mean RMSE as a tie-break. The learner selected 4 and the heuristic selected 1; both choices were written before running the 96-scene test. On those fresh scenes the frozen learned network passed 53 at default concentration and 56 at the selected concentration. The calibrated heuristic passed 53. Mean image RMSE was .02346, .01449 and .01999 respectively. This small advantage on one test cohort does not establish superiority. Concentration calibration required additional simulated development outcomes, and target fitting still uses explicit search. [Development results](sampling-power-myz7pqip/development.json) · [Locked choices](sampling-power-myz7pqip/selected.json) · [Fresh tests](sampling-power-myz7pqip/results.json)

## Frozen image-trained proposal ranking on acoustic frequency sweeps

Forty-eight one-second 8 kHz waveforms each mixed four independently phased descending sinusoidal sweeps. A known Hann STFT (192-sample window, 32-sample hop, 1,024-point FFT) supplied normalized magnitudes from 500–1,500 Hz. All policies saw the same 192 randomly chosen, 8-bit time-frequency measurements per episode. A matched ideal image encoded the same centerlines with triangular ridges and the trained maximum operator. The frozen visual network used its previously selected sampling exponent of four, with 32 proposals per slot. We inferred track frequencies from fitted ridge centerlines, then assigned tracks one-to-one to minimize total mean absolute error over 101 times. A track counted as recovered at <=25 Hz mean error. [Protocol](acoustic-ridges-usg3m_48/protocol.json) · [Per-track results](acoustic-ridges-usg3m_48/results.json)

| Input | Uniform eligible pairs | Hand-written rule | Frozen visual network |
|---|---:|---:|---:|
| Matched ideal images, tracks recovered / 192 | 135 | 177 | 161 |
| Measured mixed-audio magnitudes, tracks recovered / 192 | 95 | 136 | 129 |

A second 48 mixtures tested interference. With 192 measurements, the frozen network recovered 138/192 tracks from one recording, 133 from RMS magnitudes over eight independently rephased recordings, and 128 from RMS magnitudes of the four individually recorded sources. With 576 measurements the counts were 137, 135 and 134. Single-mixture heuristic counts were 144 and 149 at the two budgets. Reducing phase-dependent interference did not improve recovery on this cohort. Pool eligibility and proposal draws depend on the observed magnitudes, so these counts also include downstream search variability. The experiment uses synthetic sweeps with a known count, explicit spectral preprocessing and a supplied time-frequency binding. No audio retraining occurred. [Phase-control protocol](acoustic-phase-d2qrtfsi/protocol.json) · [Results](acoustic-phase-d2qrtfsi/results.json)

The first predetermined test example recovered two of four tracks within tolerance. The listening reconstruction uses a conventional sinusoidal oscillator with estimated track frequencies and heights and fresh zero phases; timbre and phase were not learned. [Input WAV](acoustic-ridges-usg3m_48/example-input.wav) · [Estimated tracks WAV](acoustic-ridges-usg3m_48/example-estimated-tracks.wav)

## Fitting the observed acoustic window

Each synthetic mixture contained four linear descending sweeps. A stationary sinusoid observed through the supplied 192-sample Hann window predicts a known magnitude lobe centered on its frequency. We tabulated this lobe from the window itself and fitted start frequency, end frequency and amplitude per track on 192 sparse magnitudes. In a fresh 64-mixture test, the frozen visual ranker's original triangular image fit recovered 168/256 tracks within 25 Hz mean error. Starting from its centerlines, further fitting window lobes under a maximum recovered 186, while root-sum-square (RSS) combination recovered 190. Mean held-out normalized magnitude RMSE was .0767, .0731 and .0724 respectively. Median scene pitch MAE was 32.95, 26.83 and 34.13 Hz respectively, so the threshold gain did not extend to every metric. A diagnostic supplied the true endpoints and then optimized them on the same sparse observations under RSS, recovering 241/256. RSS approximates overlapping magnitudes and omits phase interference. The original visual baseline also receives less numerical refinement. [Protocol](window-tracks-xp7p9mop/protocol.json) · [Per-mixture scores](window-tracks-xp7p9mop/results.json)

On a separate 64 mixtures we used the window model throughout proposal scoring and fitting, with four growth stages and 32 candidate tracks per stage. All policies used the same observation indices. Results in order of tracks recovered, mixtures with all four correct, and median scene pitch MAE:

| Method | Tracks / 256 | Complete mixtures / 64 | Median scene MAE |
|---|---:|---:|---:|
| Visual fit followed by window refinement | 189 | 21 | 53.57 Hz |
| Window search with frozen visual ranking | 215 | 37 | 7.72 Hz |
| Window search with hand-written ranking | 224 | 37 | 7.46 Hz |
| Window search with uniform descending-track proposals | 182 | 21 | 28.33 Hz |

This comparison changes the growth-stage response model, number of fitted parameters and refinement path together. It supports matching the fitter to the measurement process while reusing the visual proposal scorer. The hand-written policy remains competitive; the test does not measure benefits on natural speech or discovery of the time-frequency representation. [Search protocol](window-search-n3y1yu1q/protocol.json) · [Saved track fits](window-search-n3y1yu1q/results.json)

## Controlled image-to-audio curriculum

Three independent repeats pretrained the same 24-hidden-unit proposal scorer for 600 Adam updates, then reset the optimizer and trained every learned arm for 200 updates on the same 24 target audio lessons per repeat. Candidate features, target-derived feature normalization, geometry family, fourth-power sampling and window-aware RSS inference were common. The small-audio control recycled its 24 target lessons during pretraining. Other arms saw 96 additional ideal ridge images, the same images with shuffled candidate labels, or 96 acoustic mixtures. Extra audio and image pretraining used paired source geometries; test geometries and target lessons had separate seeds. Numerical instruction labels indicated top-decile candidate fit on separate observations. Image lessons are synthetic coordinate fields sharing the acoustic task's geometry, not natural photographs.

| Prior training before shared target lessons | Tracks recovered per repeat / 160 | Total / 480 | All four recovered / 120 |
|---|---|---:|---:|
| Small audio set repeated | 135, 134, 141 | 410 | 72 |
| Image | 133, 135, 136 | 404 | 69 |
| Shuffled image labels | 137, 134, 138 | 409 | 72 |
| Additional audio | 138, 135, 138 | 411 | 71 |
| Hand-written rule, no training | 142, 140, 138 | 420 | 72 |

The primary image minus small-audio comparison was -1.25 percentage points of track recovery. An exploratory paired percentile bootstrap resampling the 40 mixtures within each of the three fixed repeats gave a 95% interval of -4.38 to +1.88 points (10,000 draws, seed 7432). This interval is conditional on the fitted networks. The experiment found no downstream transfer advantage under these budgets. [Protocol](acoustic-curriculum-ictwifuh/protocol.json) · [Paired tracking results](acoustic-curriculum-ictwifuh/results.json)

A post-hoc diagnostic sampled 80 fresh audio lessons per repeat (seeds 183451 through 183453) and scored all four checkpoints on identical partial fits and candidate pools. The probability mass assigned by the fourth-power sampler to candidates in the best numerical-error decile averaged 69.29% after image pretraining, 67.16% for repeated small audio, 65.70% for shuffled images and 68.08% for extra audio. Uniform sampling put 10.25% there. This measures one draw against a local scoring target; it does not measure final track accuracy or model uncertainty. It offers a concrete mismatch to investigate between single-proposal scoring and recovery after four sequential growth stages. [Candidate-pool audit](acoustic-curriculum-ictwifuh/ranking-audit.json)

## Candidate diversity versus spending computation on refinement

Three frozen image-pretrained and three small-audio checkpoints were evaluated on 96 fresh mixtures (32 per training repeat). Each of four growth stages drew 32 candidate tracks and fitted on the same 192 observed magnitudes. The baseline sampled weighted pairs with replacement. Using weighted draws without replacement increased coverage of 25-Hz start/end cells, while preferring one draw per cell before revisiting a cell increased it further. Neither strategy produced a consistent downstream gain.

| Curriculum | Sampling | Mean occupied cells per growth stage | Tracks recovered / 384 | Complete mixtures / 96 |
|---|---|---:|---:|---:|
| Image then audio | With replacement | 17.37 | 317 | 49 |
| Image then audio | Without replacement | 25.60 | 319 | 49 |
| Image then audio | Spread across cells | 32.00 | 311 | 47 |
| Small audio repeated | With replacement | 17.91 | 319 | 49 |
| Small audio repeated | Without replacement | 25.65 | 309 | 46 |
| Small audio repeated | Spread across cells | 32.00 | 307 | 46 |

For the image curriculum, spreading improved ten mixtures, worsened fourteen and tied on seventy-two by number of recovered tracks. Concentrating several proposals near the same trajectory can be compatible with good performance. This does not establish the optimal sampling distribution. [Protocol](diverse-tracks-ogqdgmfh/protocol.json) · [Results](diverse-tracks-ogqdgmfh/results.json)

A separate 72-mixture test kept the original weighted sampling and compared which candidates reached numerical refinement. With 32 proposals per slot and 192 observed magnitudes, refining the single best initial candidate recovered 248/288 tracks and all four in 42/72 mixtures. Refining up to the best three distinct endpoint pairs and choosing the smallest observed-data error recovered 260/288 and completed 49/72. Selecting three candidates from distinct 25-Hz cells gave 259/288 and 48/72. Mean measured fitter time per mixture increased from .042 s to .110 s for three distinct candidates on this run. All arms used the same frozen image-then-audio checkpoints; this is an inference-time search result, not evidence of an image-training advantage. [Refinement protocol](refine-tracks-6y1ynzg9/protocol.json) · [Choices, errors and timing](refine-tracks-6y1ynzg9/results.json)

## Choosing the number of acoustic tracks

On each recording we fitted a path of zero through six window-response models from 192 spectrogram measurements, refining up to three candidate additions per slot. Another 32 measurements selected the size minimizing validation MSE plus a penalty per track. On 56 development recordings the random and disagreement-directed validation policies selected penalties .0003 and .001 respectively. These were locked before testing on 112 fresh recordings (16 per true count). Disagreement sampling cycled through neighboring count hypotheses. All six nonempty models were fitted, so this measures final capacity selection, not early termination. Track scoring uses maximum-cardinality one-to-one matching within 25 Hz mean error over 101 time points, and permits missing or extra predictions. Empty/empty scores one for episode F1.

| Policy | Exact counts / 112 | Matched / 336 | Unmatched predictions | Mean episode F1 |
|---|---:|---:|---:|---:|
| Random validation | 82 | 287 | 22 | .9242 |
| Targeted validation | 89 | 296 | 15 | .9428 |
| Always four | 16 | 275 | 173 | .6322 |
| Supplied count | 112 | 303 | 33 | .9411 |

Targeted exact counts from zero through six were 16, 16, 15, 13, 12, 10 and 7 of 16. Its slightly higher mean F1 than supplied count is compatible with omitting poorly fitted tracks. These arms used separately calibrated penalties. [Clean protocol](variable-audio-58ngl8sf/protocol.json) · [Locked penalties](variable-audio-58ngl8sf/locked.json) · [Test decisions](variable-audio-58ngl8sf/results.json)

On eight fresh noise-only recordings, independent Gaussian waveform noise followed by per-recording peak normalization induced false tracks in all eight for both policies (47 total with targeted validation). Both correctly returned zero on all eight silent counterparts. Targeted mean episode F1 on 24 paired mixtures containing 1, 4 or 6 sweeps was .8462 clean and .8449 at 10 dB SNR. [Noise stress test](noisy-count-qyf4t0r_/results.json)

A separate 48-recording paired test gave the null hypothesis a second possible prediction: constant spectral magnitude estimated from the 192 training samples. Validation selected the better of zero and this flat floor for the no-track option. The two policies otherwise kept identical fits, measurements and penalties to their own zero-null controls. Targeted correct rejections rose from 1/16 to 16/16 on pure noise. All 32 one- or four-track mixtures retained nonzero estimates, and 72/80 true tracks matched in both targeted arms. A flat background is an explicit model for this stationary noise experiment; broader environmental recordings and colored noise remain untested. [Null-model protocol](noise-null-yeedhqcw/protocol.json) · [Paired decisions](noise-null-yeedhqcw/results.json)

## Background hypotheses on field recordings

Used fifteen distinct ESC-10 source recordings, one rain, sea-waves and crackling-fire clip from each of five folds. Selection was the first matching metadata row; the middle one-second crop was resampled to 8 kHz. Each crop was evaluated alone and with one or four synthetic sweeps at 0 dB waveform SNR. Ground truth counts injected sweeps only: natural background structure was not separately annotated. Eight filtered and eight pulsed synthetic noise examples served as controls. The six-track candidate path, 192 fitting samples, 32 targeted validation samples and clean-data penalty were fixed. The flat null allowed zero or a constant mean; the flexible null additionally allowed smooth eight-bin time or frequency profiles and their separable product. All profiles fitted training data only; their choice used the same validation observations.

| Background | No-injection recordings assigned tracks, flat → flexible | Injected tracks recovered, flat → flexible |
|---|---:|---:|
| Rain (five clips) | 0 → 0 | 21 → 21 / 25 |
| Sea waves (five clips) | 0 → 0 | 20 → 15 / 25 |
| Crackling fire (five clips) | 1 → 0 | 22 → 22 / 25 |
| Filtered noise (eight seeds) | 8 → 3 | 23 → 18 / 40 |
| Pulsed noise (eight seeds) | 0 → 0 | 33 → 33 / 40 |

On the 30 signal-bearing field mixtures two were declared empty by the flexible null versus zero by the flat null. On all 45 recorded cases the respective unmatched prediction counts were 54 and 59, so improvements in blank rejection did not solve over-counting on occupied scenes. A paired low-SNR test retained the same crops, waveforms and coordinates, increasing background amplitude to -15 dB signal-to-background ratio. The flat and flexible nulls recovered 22 and 21 of 75 injected tracks and declared 18 and 19 of 30 occupied scenes empty. This repeat measures signal-level sensitivity, not performance on new recordings. The per-recording spectral peak normalization and exact SNR mixing are supplied. [0 dB protocol](field-noise-5j4eo8ak/protocol.json) · [Decisions](field-noise-5j4eo8ak/results.json) · [Weak-signal repeat](field-noise-d6gn9k3k/results.json) · [File URLs and SHA-256 digests](../acoustic-backgrounds/esc10-test/manifest.json) · [ESC-10 source attribution and license](../acoustic-backgrounds/esc10-test/LICENSE)

## Fitting sweeps and environmental background together

On fifteen previously unused ESC-10 recordings at 0 dB, jointly allowing a smooth background and sweeps reduced unmatched predictions from 45 to 5. It recovered 56 of 75 injected sweeps versus 59 for the exclusive baseline. One of fifteen background-only recordings received a track versus zero for the baseline. Adding one background-subtracted refit produced the same totals. On the same injections at −15 dB, the exclusive, joint and refit arms recovered 12, 14 and 13 of 75, with 8, 5 and 4 unmatched predictions. The weak cohort reused the same sources and had no background-only condition. Each arm used the same observations and track-count penalty. The expanded background choices incurred no extra penalty. Natural structure in these recordings has no track annotations.

[Protocol](joint-field-s7uz7k1o/protocol.json) · [All 360 decisions](joint-field-s7uz7k1o/results.json) · [Held-out sources](../acoustic-backgrounds/esc10-test/manifest-followup.json)
