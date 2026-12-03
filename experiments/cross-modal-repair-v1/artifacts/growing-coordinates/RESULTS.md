# Repair selection research log

## Reusing the sweep proposal model in both frequency orientations

The previous acoustic benchmark used falling linear sweeps. Here each of 24 fresh synthetic scenes supplied three paired recordings containing four falling sweeps, four rising sweeps or two of each. The estimator received the track count, 192 magnitude samples and a fixed budget of two searches per growth step. The direct baseline spent both searches in the original coordinates. The reflection arm ran one search with the frequency axis reversed and mapped its proposals back. The same numerical fitter chose the lower training error. A control sampled eligible pairs uniformly with the same two orientations and numerical refinement.

| Recovered sweeps out of 96 | Direct learned | Learned with reflection | Uniform with reflection |
|---|---:|---:|---:|
| Falling | 89 | 88 | 85 |
| Rising | 71 | 88 | 87 |
| Two in each direction | 79 | 90 | 90 |

On mixed scenes, reflection with the learned scorer recovered all four tracks on 18/24 scenes versus 11/24 with direct search. Uniform sampling with reflection also solved 18/24. The supplied symmetry improved mixed-direction search, while the learned scorer showed no aggregate recovery advantage on that condition. The tracks were linear, the background was silent, and three frozen checkpoints were rotated across scenes. [Protocol](sweep-direction-dwlpqnch/protocol.json) · [Per-scene decisions, estimated tracks and held-out errors](sweep-direction-dwlpqnch/results.json)

## Choosing a sweep-search direction from execution feedback

Trained a 15-weight linear controller on 60 clean synthetic scenes. At each of four fitting steps the training harness tried both orientations. Their error difference on 192 independent magnitude samples supplied a numerical target. The controller read directional energy features from the residual on the 192 fit samples. Training included zero, two and four rising tracks. The test used 60 fresh scenes, twelve per possible count of rising tracks, with four total tracks per scene and three frozen proposal checkpoints. A hand-written vote summed the same features with equal weights. Alternation balanced the starting orientation across scenes of each type.

| Policy | Recovered of 240 | Searches per scene | Recovered by rising-track count (0, 1, 2, 3, 4), each of 48 |
|---|---:|---:|---|
| Alternate | 205 | 4 | 39, 40, 47, 41, 38 |
| Equal-weight vote | 221 | 4 | 45, 47, 45, 44, 40 |
| Learned controller | 219 | 4 | 45, 47, 45, 44, 38 |
| Search both, select by fit loss | 222 | 8 | 45, 45, 47, 46, 39 |

The learned controller recovered 14 more tracks than alternating under the same proposal-search budget. The fixed vote recovered two more tracks than the controller. Both single-search adaptive policies used supplied orientation-sensitive features. Search counts measure calls to the proposal fitter, not wall time. The signal family and total count were supplied; results cover clean linear sweeps. [Protocol](route-sweeps-3nqa0kd9/protocol.json) · [Controller weights](route-sweeps-3nqa0kd9/router.npz) · [Test decisions](route-sweeps-3nqa0kd9/results.json)

## Timing one extra search

A four-step sweep fitter normally follows the residual energy vote. We gave it one additional search in the opposite direction and tested when to spend it. Training tried each possible timing on 75 simulated recordings, using the true final matched track counts to fit three linear stopping rules. The controller could inspect directional disagreement and the fitting error of its first attempt before deciding. The best fixed step on training data was the first. Evaluation used 90 separately seeded recordings with four synthetic linear sweeps each and no background.

| Search policy | Searches per recording | Test tracks recovered of 360 |
|---|---:|---:|
| Follow the vote each time | 4 | 337 |
| Spend extra on the training-selected first step | 5 | 337 |
| Learned timing | 5 | 338 |
| Choose the best timing after seeing test labels | 5 in selected path | 340 |

The learned and fixed policies tied on 89 recordings. The learned policy recovered one more track on the other recording. Only five recordings changed their recovered count across the four possible timings. Even hindsight missed 20 tracks. This bounds the value of timing under the supplied fitter, search seeds and direction options. A separate online replay made exactly 450 proposal calls and reproduced all 90 learned decisions and recovery counts without evaluating the unused alternatives. [Protocol](budget-sweeps-ry_vablq/protocol.json) · [Trained policy](budget-sweeps-ry_vablq/policy.json) · [Per-recording alternatives](budget-sweeps-ry_vablq/test.json)

## Revising a fitted sweep

On 120 fresh clean recordings, first fit four tracks with four proposal searches. For each possible deletion, keep the other three tracks and search once for a replacement, jointly refining all four. Compare those candidates with a full four-search restart. Both main arms used eight proposal calls including the original fit. The replacement calls each refine a four-track model, so equal call counts need not imply equal runtime. We fit on 192 samples, selected using 96 disjoint samples from the same spectrogram and measured magnitude error on another 96. Injected track identities scored outcomes only.

| Policy | Searches | Recovered of 480 | Scenes improved / worsened relative to original |
|---|---:|---:|---:|
| Original fit | 4 | 438 | — |
| Replace the least supported track | 5 | 437 | 2 / 2 |
| Replace a preassigned track | 5 | 439 | 1 / 0 |
| Try all four deletions and select | 8 | 437 | 2 / 2 |
| Independent restart and select | 8 | 435 | 1 / 3 |

With all four replacements available, the validation rule selected a revision on 102 recordings. The number of matched tracks changed on four. One previously complete fit became incomplete. Mean magnitude MSE on the untouched audit points decreased from 0.004085 to 0.004080. Selecting the best candidate by true track labels in hindsight would recover 443 tracks. Thus selection left six obtainable matches on the table, and even perfect selection among these candidates would still miss 37. The experiment supplied the true count and tested linear synthetic signals only. [Protocol](replace-tracks-8rxgijh4/protocol.json) · [Per-recording scores and alternatives](replace-tracks-8rxgijh4/results.json)

## Splitting an estimated track into two nearby tracks

Each of 48 new synthetic scenes contained two parallel sweeps near the center of the band plus two flanking sweeps. Two versions differed only in the separation of the central pair (40 or 140 Hz). Each repair arm tried 24 initializations, enumerating ordered pairs of fitted tracks and both frequency offsets. One-sided initialization kept the anchor frequency and placed a second track 50 Hz away. Symmetric initialization placed both tracks 25 Hz from the anchor in opposite directions. Both divided anchor power between the guesses, optimized all four tracks on 192 samples and chose between the original and the candidates using magnitude error on 96 separate samples.

| Pair separation | Matching tolerance | Original | One-sided | Symmetric |
|---|---:|---:|---:|---:|
| 40 Hz | 25 Hz | 182/192 | 188/192 | 188/192 |
| 40 Hz | 10 Hz | 156/192 | 169/192 | 168/192 |
| 140 Hz | 25 Hz or 10 Hz | 192/192 | 192/192 | 192/192 |

At the primary 25 Hz tolerance both repair arms improved eight narrow-pair recordings, worsened two, and completely recovered 44/48. Each arm contained at least one candidate with all four matches on every narrow-pair scene. The validation rule missed that outcome on four scenes. The tighter audit independently recomputed one-to-one assignments and confirmed every original 25 Hz decision count. The supplied split proposals helped with this controlled ambiguity, with no observed advantage from moving both initial frequencies symmetrically. No split rule was learned. The study used clean parallel central tracks, a known component count and one fixed proposal spacing. [Protocol](split-sweeps-2hceskgj/protocol.json) · [Candidate decisions](split-sweeps-2hceskgj/results.json) · [Precision audit](split-sweeps-2hceskgj/precision-audit.json)

## Selecting a repair with samples of the original waveform

On 48 fresh pairs of clean four-sweep recordings, froze the original fit and its 24 one-sided split proposals. Compared selection using 96 independent quantized spectrogram magnitudes with selection using 96 floating-point PCM samples. Given candidate endpoints, the waveform verifier fitted sine and cosine coefficients by least squares and scored withheld samples. One condition used a 12 ms central excerpt; another used three 4 ms excerpts at 15%, 50% and 85% of the recording, fitting either shared or separate coefficients. Amplitudes and phases were estimated by the verifier. The linear sweep equation was supplied.

| Selector | 40 Hz gap, matches within 10 Hz | 40 Hz gap, matches within 25 Hz | 140 Hz gap, matches within 10 Hz |
|---|---:|---:|---:|
| Magnitude MSE | 163 | 184 | 192 |
| One central excerpt | 169 | 184 | 192 |
| Three excerpts, shared coefficients | 122 | 163 | 187 |
| Three excerpts, separate coefficients | 170 | 188 | 192 |

Each column has 192 injected tracks. A paired sampling control distributed the same number of PCM observations across windows eight times wider. The three independent fits recovered 169 tracks within 10 Hz and 184 within 25 Hz on the close pair cohort. Shared coefficients recovered 128 and 162. All candidate match scores and magnitude selections were identical across sampling variants. Accurate frequencies with small errors can accumulate phase drift between excerpts, a possible explanation for the shared fit's poor results. This comparison changes both the phase constraint and the number of fitted coefficients. Local fits score 33 withheld PCM values and the shared fit scores 32. PCM samples and STFT magnitudes have different information content and acquisition costs. No inference about natural recordings follows from this controlled generator. [Protocol](waveform-selection-l7xoohwh/protocol.json) · [Candidate scores](waveform-selection-l7xoohwh/results.json) · [Sparse sampling control](waveform-selection-babfx_vq/results.json)

## Field noise on the repair verification channel

Used 60 fresh four-sweep mixtures with a 40 Hz central gap. Generated the original and 24 split candidates once per clean scene. Only the verification channel changed. Fifteen previously used ESC-10 center crops of rain, sea waves and fire supplied the background, each paired with four fresh scenes. Scaled each crop by whole-waveform RMS for paired 20 dB and 0 dB conditions. The selector received either 96 spectrogram magnitudes from the observed mixture or 96 PCM samples divided among three short excerpts. The sparse variant used the same sample count over eight times the temporal span. The ridge variant used a fixed quadratic penalty when estimating local phase and amplitude coefficients.

| Matches within 10 Hz, out of 240 | Clean | 20 dB | 0 dB |
|---|---:|---:|---:|
| Magnitude MSE | 213 | 213 | 203 |
| Local waveform, contiguous | 215 | 179 | 131 |
| Contiguous with ridge | 206 | 184 | 148 |
| Local waveform, sparse | 213 | 213 | 164 |
| Sparse with ridge | 214 | 214 | 160 |

At 0 dB under the more permissive 25 Hz criterion, magnitude selection recovered 232 tracks and contiguous waveform selection recovered 179. Sparse sampling preserved most of the clean performance at 20 dB but did not close the gap at 0 dB. The clean waveform advantage was small on this cohort. All candidate match counts were identical across the three input conditions. This isolates verifier sensitivity; acquisition under noisy conditions and generalization to new noise sources remain unmeasured. Magnitude calculation uses an analysis window and full-clip peak normalization; equal numbers of derived values and raw samples have different acquisition costs. [Protocol](noisy-verifier-fn0_l_jb/protocol.json) · [Candidate scores and decisions](noisy-verifier-fn0_l_jb/results.json)

## End-to-end recovery at equal signal and background power

Crossed clean or noisy fitting with clean or noisy magnitude verification. Each scene used the same four synthetic sweeps, 192 fit points, 96 disjoint validation points and 25 candidates per bank. Noise was a one-second field recording mixed at 0 dB whole-waveform SNR. The 60-scene replay exactly reproduced the earlier clean-bank candidate match counts and magnitude decisions. A 30-scene replication used fresh synthetic tracks and 15 other field source recordings, disjoint from the replay but used in earlier project experiments. The two central sweeps remained 40 Hz apart.

| Tracks matched within 10 Hz | Replay, of 240 | Replication, of 120 |
|---|---:|---:|
| Clean fit, clean verifier | 213 | 109 |
| Clean fit, noisy verifier | 203 | 102 |
| Noisy fit, clean verifier | 168 | 86 |
| Noisy fit, noisy verifier | 162 | 75 |
| Noisy initial fit before repair | 153 | 64 |
| Best obtainable from clean candidates using truth | 217 | 111 |
| Best obtainable from noisy candidates using truth | 182 | 90 |

Switching from clean to noisy candidate generation with verification held clean cost 45 and 23 matches. Switching the verifier to noisy afterward cost another 6 and 11. These differences depend on the order because fitting and selection interact. Fitting noise reduced the best available recovery in both cohorts. Noisy end-to-end selection still improved upon the noisy unrepaired fit by 9 and 11 tracks. Fitting an independent scalar gain on validation magnitudes moved the fully noisy result by +1 and −2. The model received the true count and full-spectrum peak normalization. The test addresses injected linear tracks in three background categories. [Protocol](noisy-pipeline-umsox0tz/protocol.json) · [Candidate outcomes and choices](noisy-pipeline-umsox0tz/results.json)

## Updating the estimated background during proposal generation

Replayed the same two noisy cohorts with the frozen search policy, 192 fitting coordinates, 96 verification coordinates and 25 candidate sets per method. Before the first search, estimated background power from median observed power in eight frequency bins. Subtracted that estimate in power before fitting. The fixed arm held the estimate throughout. The adaptive arm recomputed it from the residual after each track and once before split repair. The verifier added the final estimated background power to each track-set prediction. No clean targets or noise-only measurements entered either estimator.

| Method | Selected of 240 | Best available of 240 | Selected of 120 | Best available of 120 |
|---|---:|---:|---:|---:|
| Prior floor-free pipeline | 162 | 182 | 75 | 90 |
| Fixed background | 135 | 153 | 56 | 66 |
| Updated background | 176 | 193 | 77 | 89 |

All entries count injected sweeps matched within 10 Hz. Leaving background out of verification while keeping the updated candidate bank recovered 172 and 73. Candidate quality improved on the first cohort but the improvement did not repeat on the second. Updating the estimate consistently outperformed fixing it before the first search. A possible explanation is that the initial estimate absorbs unresolved signal power. The study did not measure background estimation error directly. Both cohorts have prior experimental use and each reuses 15 source clips; this paired comparison is not a new field-data holdout. [Protocol](floor-proposals-fn8lw88r/protocol.json) · [Per-recording outcomes](floor-proposals-fn8lw88r/results.json)

## Prospective test of background updating on unused sources

Locked the baseline and adaptive methods before selecting the first two unused original ESC-10 source IDs per category per fold. All 30 middle-second crops were usable. Added two independently generated four-sweep signals per recording at equal signal and background power. Each method used identical mixtures, initial proposal seeds and sampling coordinates. The checkpoint index was rotated by scene. Parameters and candidate counts were carried forward unchanged.

| Held-out sources | Baseline matches within 10 Hz | Adaptive matches within 10 Hz |
|---|---:|---:|
| Rain | 58/80 | 60/80 |
| Sea waves | 47/80 | 46/80 |
| Crackling fire | 67/80 | 68/80 |
| Total | 172/240 | 174/240 |

The selected sets recovered 215/240 under both methods at 25 Hz tolerance. The 10 Hz candidate ceiling rose from 189 to 195. Across original recordings, the adaptive method improved eight, tied seventeen and worsened five. The average difference was +0.067 recovered sweeps per eight, with a paired 95% percentile bootstrap interval from −0.20 to +0.33 (20,000 resamples of recordings). This small, same-category holdout leaves the practical benefit uncertain. [Protocol](floor-holdout-hghul_du/protocol.json) · [Source files and hashes](floor-holdout-hghul_du/manifest.json) · [Per-source results](floor-holdout-hghul_du/summary.json)

## Learning which noisy sweep repair to retain

Trained a 19-weight linear ranking model on the true 10 Hz match counts of 25 candidates per scene (60 synthetic mixtures on 30 original field sources). Features describe validation magnitude errors, pairwise endpoint distances, amplitudes and slopes. Centering the training features and labels within each scene makes the training target the difference between competing repairs. The noisy fitter and candidate generator stayed frozen. Testing used 60 fresh mixtures on 30 field sources disjoint from ranker training. Repeated the test with the central sweep spacing doubled, holding other scene variables fixed. The comparison verifier scores magnitudes with the estimated background restored; ranker residual features use the track-only prediction.

| Selected matches within 10 Hz, of 240 | 40 Hz spacing | 80 Hz spacing |
|---|---:|---:|
| Existing magnitude verifier | 160 | 208 |
| Learned error features only | 160 | 210 |
| Learned geometry, amplitude and slope features only | 169 | 197 |
| Learned combined selector | 174 | 212 |
| Best candidate using true labels | 184 | 219 |

On the training spacing the combined selector improved 11 original sources, tied 17 and worsened two. Its mean gain was 0.47 matches per eight injected tracks (paired source bootstrap 95% interval 0.13 to 0.83). At the unseen spacing it gained 0.13 per eight (interval −0.07 to 0.33). Geometry alone lost performance relative to the magnitude baseline at the new spacing. Candidate sets, normalized magnitudes, true track count and the parallel sweep generator remain supplied. This tests supervised ranking on a narrow task family. The 30 test recordings had been used in earlier experiments, but were excluded from fitting these weights. [Protocol](learn-select-n2wnlvp3/protocol.json) · [Frozen selector weights](learn-select-n2wnlvp3/weights.npz) · [Replayed outcomes and uncertainty](learn-select-n2wnlvp3/audit.json)

## Transferring a repair selector from grayscale line images to noisy audio

Trained the same 19-weight linear selector using 60 procedurally rendered 192 × 128 grayscale line images. Each image supplied four straight lines, a smooth random background, pixel noise and synthetic localization labels. The image-trained selector received no audio lessons. Upstream frozen proposal weights already had audio training. Both domains share a supplied coordinate system, line-layout prior, 25-candidate repair generator, feature extractor and localization metric. Tested on identical archived audio candidates using the unmodified weights.

| Selector training | 40 Hz audio, of 240 | 80 Hz audio, of 240 |
|---|---:|---:|
| Magnitude verifier | 160 | 208 |
| 60 images | 173 | 210 |
| 30 audio mixtures | 169 | 210 |
| 30 audio mixtures and 30 images | 173 | 211 |
| 60 audio mixtures | 174 | 212 |

At 40 Hz, image training improved 12 source recordings over magnitude verification, tied 14 and worsened four. The average improvement was 0.43 matched tracks per eight, with a source-level bootstrap interval of 0.10 to 0.80. At 80 Hz it was 0.07 (−0.10 to 0.23). Two hundred within-image label permutations produced median recoveries of 110 and 145. These results concern selection among supplied hypotheses on a previously studied audio test set. Replacing half the audio curriculum with images preserved most of the gain, without evidence of superiority to equal-budget audio training. [Image training example](visual-selector-384i52b9/training-example.png) · [Protocol](visual-selector-384i52b9/protocol.json) · [Audio decisions](visual-selector-384i52b9/results.json) · [Paired and label-shuffle audit](visual-selector-384i52b9/audit.json)

## Frozen selector on crossing sweeps

Generated 60 fresh scene pairs on the 30 existing test background sources. In the control the central sweeps remain 40 Hz apart. In the crossing condition their signed separation varies linearly from −80 to +80 Hz, crossing halfway and preserving the 40 Hz mean absolute separation in continuous time. Outer tracks, central pair mean path, phase and amplitude draws, background recording and sampled coordinates were paired. All methods retained frozen weights. Ground truth matched entire trajectories, not individual points at the crossing.

| Selector | Parallel matches within 10 Hz | Crossing matches within 10 Hz |
|---|---:|---:|
| Magnitude verification | 174/240 | 172/240 |
| 60 image lessons | 179/240 | 161/240 |
| 60 audio lessons | 183/240 | 169/240 |
| 30 image and 30 audio lessons | 182/240 | 171/240 |
| Best candidate using evaluation labels | 190/240 | 190/240 |

The image-trained selector's advantage changed from +5 tracks to −11. On crossing scenes it helped four background sources, tied fourteen and hurt twelve relative to magnitude verification. The paired change in that advantage averaged −0.53 tracks per eight with a source-level bootstrap interval of −1.13 to +0.10. The fresh parallel result was smaller than the earlier +13. The identical aggregate candidate ceilings locate the observed reversal in the selection results; individual candidate sets differ across layouts. The test ended with no evidence of an advantage on crossings. [Protocol](crossing-transfer-p02ra6f1/protocol.json) · [Paired outcomes](crossing-transfer-p02ra6f1/results.json) · [Uncertainty and controls](crossing-transfer-p02ra6f1/summary.json)

## Crossing lessons in images versus audio

Compared six 60-lesson curricula, crossing modality (images/audio) with all-parallel, half parallel and half center-crossing, or all center-crossing. The selector, features, frozen fitter and ridge penalty were identical. The 60 fresh audio test scenes per layout used the same 30 background sources as prior evaluation, disjoint from audio training. All central pairs had a continuous mean absolute separation of 40 Hz. Crossings occurred at one-quarter or three-quarters of the clip. Near misses had signed endpoint gaps of 8 and 72 Hz, reversed on alternate scenes. The central audit replay independently regenerated all 4,500 candidate sets across the 180 scene/layout combinations and reproduced every candidate match count.

| Training or fixed rule | Parallel | Off-center crossing | Near miss |
|---|---:|---:|---:|
| Image, parallel only | 169 | 179 | 180 |
| Image, balanced | 162 | 182 | 179 |
| Image, crossing only | 144 | 176 | 160 |
| Audio, parallel only | 170 | 180 | 181 |
| Audio, balanced | 165 | 183 | 180 |
| Audio, crossing only | 160 | 180 | 172 |
| Magnitude verifier | 162 | 177 | 171 |
| Weakest individual track support | 158 | 170 | 161 |
| Best available candidate | 180 | 190 | 193 |

Cells count 10 Hz matches out of 240. On off-center crossings, balanced versus parallel-only image lessons gained three matches, improved four source recordings, tied 24 and worsened two. The paired 95% source bootstrap interval was −0.067 to +0.30 matches per eight. The same contrast gained three for audio lessons. On the two central sweeps only, the image contrast gained four (71 to 75 out of 120). Image lessons lost seven full-scene matches on parallel input and one on near misses. At the 25 Hz tolerance the image contrast on crossings reversed, from 226 to 221 of 240. One matched training seed, reused evaluation backgrounds and supplied layout/trajectory families limit the result. The weakest-support rule uses each fitted track's marginal contribution to validation error; a full interference-aware or chirplet DSP estimator remains untested. [Protocol](layout-lessons-g5i6p1xk/protocol.json) · [Weights](layout-lessons-g5i6p1xk/weights.npz) · [Summary and central-pair audit](layout-lessons-g5i6p1xk/summary.json)

## Five independent visual curricula on the frozen layout benchmark

Repeated the image-only curriculum intervention with five new seeds. For each seed, matched a 60-image parallel-only curriculum to 30 parallel and 30 central-crossing lessons drawn from the same procedural scenes. The test reused the previous 60 paired scenes per layout from 30 background sources. An independent regeneration verified all 4,500 candidate outcomes against the archived results. A fixed interference-aware control downweighted validation bins where the second-strongest track in the original fit contributed power comparable to the strongest track plus the background estimate. Its weights were common to all 25 repairs.

| Mean 10 Hz matches per 240 | Parallel audio | Off-center crossings | Near misses |
|---|---:|---:|---:|
| Parallel-only image lessons | 168.8 | 177.8 | 178.6 |
| Half crossing image lessons | 160.6 | 178.8 | 177.8 |
| Fixed interference-aware verifier | 164 | 178 | 171 |
| Original magnitude verifier | 162 | 177 | 171 |

The five crossing gains were +2, 0, +1, +2 and 0. The central pair gained 2.2 of 120 matches on average, while full-scene recovery gained only 1.0 of 240. At 25 Hz tolerance, the full-scene crossing contrast was −2.2 on average. Parallel-scene losses occurred on every seed (4 to 11 matches). Resampling both curricula and source recordings yielded a percentile 95% interval of −0.06 to +0.16 per eight tracks for the primary crossing contrast, versus −0.57 to −0.07 for parallel retention. These are conditional on the particular generator and reused test cohort. Fixed geometry weighting gained one crossing match; it is a simple diagnostic rather than a full chirplet comparator. [Protocol](layout-replication-droy399x/protocol.json) · [Per-seed and central-pair results](layout-replication-droy399x/summary.json) · [Decisions](layout-replication-droy399x/results.json)

## Query one new audio excerpt before switching visual specialists

Evaluated the five frozen pairs of visual selectors on fresh noisy sweep mixtures using the same 30 field sources. Default to the parallel-image selector. When the balanced-image selector proposes a different repair, choose among six new 24 ms waveform excerpts by maximum disagreement between the two predicted magnitude spectra. Use the observed spectrum to select the lower-error forecast. The random control has the same acquisition budget and was evaluated by enumerating the six possible choices offline. Every eligible query window was excluded at the raw-sample level from all initial observations. Amplitude normalization uses only the peak of the 192 fit magnitudes. This changed the initial observation protocol relative to the preceding studies.

| Average 10 Hz matches of 240 | Default | Always balanced | Targeted query | Random query expectation | Best of these two | Mean queries per 60 |
|---|---:|---:|---:|---:|---:|---:|
| Parallel | 176.4 | 169.4 | 176.0 | 174.67 | 176.8 | 19.4 |
| Off-center crossing | 193.0 | 191.6 | 194.0 | 193.50 | 194.0 | 22.2 |
| Near miss | 189.2 | 186.2 | 189.6 | 189.77 | 190.8 | 23.2 |

On crossings, targeted choice realized the full available one-track mean gain and caused zero harmful switches on the 10 Hz count. It exceeded random choice by only half a track per 240. The paired source-and-training-seed percentile interval for that difference ranged from 0 to 0.053 tracks per eight. On parallel inputs the query lost 0.4 matches versus keeping the default. A different candidate index often leaves track recovery unchanged. The study counts requested excerpts; offline generation computed the whole spectrogram to simulate acquisition, so these counts do not establish runtime savings. [Protocol](query-specialist-lovgzupe/protocol.json) · [Decisions](query-specialist-lovgzupe/results.json) · [Summary](query-specialist-lovgzupe/summary.json)

## Changing the repair proposal from parallel to crossing

Compared two initializations on 60 fresh synthetic scenes per layout mixed with the same 30 field sources. Each arm duplicated an anchor and divided its power between two tracks. The original initialization offset both frequency endpoints of the duplicate by ±50 Hz. The slope-changing initialization offset them by opposite signs, so the two guesses initially crossed halfway through the recording. The test crossings occurred at one-quarter or three-quarters. Both arms used the same 24 attempts, endpoint displacement norm, frozen growth policy and numerical refinement with unconstrained trajectory directions. The verifier used the same 96 magnitude observations with the estimated background restored.

| Selected 10 Hz matches / best available, of 240 | Parallel scenes | Off-center crossings | Near misses |
|---|---:|---:|---:|
| Parallel split | 160 / 177 | 186 / 201 | 164 / 187 |
| Slope-changing split | 151 / 169 | 186 / 204 | 161 / 183 |
| Half of each, 24 attempts | 158 / 177 | 187 / 202 | 159 / 187 |
| All candidates, 48 attempts | 160 / 180 | 187 / 205 | 163 / 189 |

Slope-changing proposals improved the best available crossing count by three while realized recovery stayed level. The expanded union supplied four more possible crossing matches than the original bank and recovered one more. Both the matched-budget mixture and doubled-budget union lost recovery on near misses. These estimates concern one procedural seed family and previously used field sources. All splits and candidate layouts were explicitly supplied. [Protocol](slope-split-5nxscdpd/protocol.json) · [Candidate decisions](slope-split-5nxscdpd/results.json) · [Summary and source-level intervals](slope-split-5nxscdpd/summary.json)

## Shortlisting fitted repairs before collecting more magnitude evidence

Replayed the combined 49-candidate pool from the slope-split study. All 8,820 original candidate losses agreed with the saved first-pass values. The first pass used 96 magnitude samples; the second pass added 96 previously unused bins from the same spectrogram and selected the lowest combined MSE. The primary shortlist retained four candidates by first-pass MSE. In a matched control, the best candidate remained first, then a quota alternated the two repair types. An exact random-fill calculation estimated attainable matches under uniform sampling of the remaining slots. Ground truth entered only the audit.

| Off-center crossing shortlist size | Selected of 240 | Best available of 240 |
|---|---:|---:|
| 1 | 187 | 187 |
| 2 | 190 | 191 |
| 4 | 189 | 194 |
| 8 | 186 | 197 |
| 16 | 186 | 203 |
| 49 | 185 | 205 |

At four slots family balancing also selected 189 with ceiling 194; retaining the first winner and adding three random candidates had expected ceiling 194.08. Four slots retained seven of the 18 possible extra matches beyond the first-pass winner. On parallel scenes the four-slot result was unchanged at 160, and on near misses it rose from 163 to 164. The full pool had the highest ceiling yet ranked worse on crossings. These are retrospective results on shared background recordings; the observed two-slot maximum was not the preregistered primary choice. The experiment saved no fitting work, and disjoint spectrogram bins can depend on overlapping waveform samples. [Protocol](shortlist-6qyq0ivk/protocol.json) · [Outcomes by scene](shortlist-6qyq0ivk/results.json) · [All shortlist budgets](shortlist-6qyq0ivk/summary.json)

## Image-trained nominations for a four-candidate audio shortlist

Retained the first magnitude winner and nominated three more from a frozen 49-candidate pool. Compared nomination by first-pass magnitude MSE, uniform random fill (exact expectation over all 17,296 triples), and the existing five frozen image selectors from each of two curricula. Every shortlist used the same pooled first- and second-pass audio magnitude MSE for its final choice. The 180 test scene/layout combinations and 96 second-pass bins are those of the previous retrospective study. The MSE shortlist reproduced all previous scene outcomes.

| Selected / best available at 10 Hz, out of 240 | Parallel audio | Off-center crossings | Near misses |
|---|---:|---:|---:|
| Magnitude-only nominations | 160 / 170 | 189 / 194 | 164 / 169 |
| Uniform random nominations | 160.4 / 167.1 | 187.0 / 194.1 | 163.7 / 173.8 |
| Balanced image nominations | 163.6 / 173.0 | 190.4 / 198.0 | 165.0 / 181.4 |
| Parallel-only image nominations | 166.6 / 175.2 | 190.2 / 197.2 | 165.0 / 181.6 |

Visual nominations surfaced additional correct tracks even when the downstream verifier retained its original scoring rule. The largest ceiling gain, 12.4 on near misses with balanced image lessons, yielded only one additional selected track. The primary crossing contrast improved selected recovery by 1.4 and the shortlist ceiling by four. Results average five training seeds on one previously examined audio cohort; curricula share the architecture, coordinate system and upstream proposal models, which have audio training. [Protocol](nominate-repairs-xy84cy61/protocol.json) · [Per-scene outcomes](nominate-repairs-xy84cy61/results.json) · [Paired uncertainty](nominate-repairs-xy84cy61/summary.json)

## Fresh-source replication of image nominations

Froze all ten image-trained selectors and the audio verifier before evaluation. Chose 18 new ESC-10 original recordings (six each of rain, sea waves and crackling fire), excluding the 60 prior original source IDs. All middle-second crops were usable. Each source received two fresh synthetic mixtures per layout at equal signal and background RMS. The common evaluator reproduced all 180 preceding retrospective scene results before evaluating the new cohort. The scarce remaining sea-wave sources did not cover every fold.

| Selected matches / best available at 10 Hz, of 144 | Parallel | Off-center crossing | Near miss |
|---|---:|---:|---:|
| Magnitude nominations | 95 / 101 | 119 / 120 | 109 / 109 |
| Random fill, exact expectation | 94.6 / 99.6 | 116.2 / 119.8 | 108.5 / 109.9 |
| Balanced image nominations | 99.0 / 101.8 | 119.8 / 124.6 | 107.6 / 111.0 |
| Parallel-only image nominations | 99.4 / 105.2 | 120.8 / 125.0 | 109.0 / 112.2 |

Balanced image nominations again increased the 10 Hz crossing shortlist ceiling, while the gain in selected recovery remained small. Near-miss ceiling increased only 2.0 tracks versus 12.4 of 240 in the earlier cohort, and selected recovery fell by 1.4. At the looser 25 Hz criterion balanced image nominations recovered 134.2 crossing tracks and 132.6 near-miss tracks versus 132 and 131 using magnitude nominations. Fractional image totals average five frozen training seeds on the same recordings. [Protocol](nomination-holdout-eeq6qh14/protocol.json) · [Source URLs and hashes](nomination-holdout-eeq6qh14/manifest.json) · [Holdout results and intervals](nomination-holdout-eeq6qh14/summary.json)

## Training the final verifier on fixed shortlists

Kept the four-candidate shortlists from five frozen balanced-image selectors. For each seed, trained a linear verifier using the actual 10 Hz track-match counts on 180 scenes from 30 earlier field sources. The verifier used 19 existing features and two audio magnitude errors, with a fixed 0.1 ridge penalty and within-shortlist centering. Evaluation reused the separate 18-source cohort, whose aggregate baseline results had previously been studied. Archived shortlist decisions were checked for each scene. Neither layout labels nor test track counts were features.

| Final matches of 144 at 10 Hz | Pooled magnitude error | Learned verifier | First-pass features predicting withheld audio error |
|---|---:|---:|---:|
| Parallel | 99.0 | 93.4 | 96.2 |
| Off-center crossings | 119.8 | 119.4 | 119.8 |
| Near misses | 107.6 | 109.2 | 109.6 |

The primary learned crossing contrast was −0.4 tracks; across seeds the differences were 0, −1, 0, 0 and −1. The paired source-and-seed 95% interval was −0.33 to +0.28 per eight tracks. A later leave-one-source-out diagnostic on the earlier development cohort had been more favorable (193.8 vs 190.4 per 240 on crossings, 175.2 vs 165 on near misses). At the looser 25 Hz threshold the learned crossing verifier reached 137.0 vs 134.2 per 144 on the separate cohort. The first-pass proxy learned from measured error without trajectory labels for this final stage; upstream nominations had supervised training. These results support retaining magnitude scoring for the primary criterion. [Protocol](learn-shortlist-dnjavu2y/protocol.json) · [Full controls](learn-shortlist-dnjavu2y/summary.json) · [Development-source audit](learn-shortlist-dnjavu2y/training-audit.json)

## Teaching nominations from withheld audio measurements

Trained separate 20-weight linear nominators on the same 49 candidate repairs per scene from 30 sources. All saw only first-pass features at nomination time. Training rewards were either negative MSE on withheld audio bins, its within-scene percentile rank, the true number of matched tracks, or shuffled measurement feedback. Every four-slot shortlist retained the first-pass magnitude winner; the remaining three nominations came from the selected method. The same pooled audio MSE chose the final repair. The two cohorts have disjoint source IDs and previously reported baselines.

| Selected matches within 10 Hz on 18 sources, out of 144 | Parallel | Off-center crossing | Near miss |
|---|---:|---:|---:|
| Direct error nominations | 95 | 119 | 109 |
| Learn raw withheld error | 93 | 119 | 108 |
| Learn withheld error percentile | 100 | 121 | 109 |
| Learn true matched counts | 101 | 121 | 108 |

The primary raw-error model tied the baseline on crossings in all 18 source aggregates. The planned percentile control improved both the crossing shortlist ceiling (120 to 125) and final selection (119 to 121), matching the true-label arm on this layout. Its source bootstrap interval relative to direct nominations was 0 to +0.28 matches per eight tracks. An exploratory reverse split (train on the 18 sources, test on the original 30) gave 193/240 crossing matches with percentile training, 189 with raw training and 189 with direct error nominations. Normalizing the training error to unit standard deviation within each scene reached 120 and 192 on the two crossing evaluations. Thus per-scene scale matters; these comparisons do not establish a unique advantage for percentile ranks. No true tracks supplied the measurement-trained nominator's target. The upstream fitter, fixed repair family, track count and procedural data remain supplied; withheld spectrogram bins may overlap in underlying waveform samples. [Protocol](measurement-nominations-k5l0zfbm/protocol.json) · [Per-arm outcomes](measurement-nominations-k5l0zfbm/summary.json) · [Scale and reverse-split audit](measurement-nominations-k5l0zfbm/scale-audit.json)

## Frozen repair selector on four new categories of recordings

On the released 18-source comparison, the seven additional 10 Hz matches pooled across three layouts came from seven improved source totals, one worse and ten tied. Parallel gains came from three sources and crossing gains from two. [Paired source audit](repair-source-audit-j_oiyiya/results.json)

We froze the published percentile weights, selected 32 fresh ESC-10 source IDs across four previously unused background categories, and saved the protocol before rendering any scenes. Five center crops were exactly silent and were excluded by the declared rule. Each remaining source supplied two generated four-track scenes per layout. All arms had four nominations, the same candidates and the same final audio verifier. The primary outcome summed 10 Hz matches across layouts within each recording source.

| Selected matches | Rank-trained selector | Magnitude baseline |
|---|---:|---:|
| 10 Hz, out of 648 | 403 | 396 |
| 25 Hz, out of 648 | 516 | 514 |
| 10 Hz parallel, out of 216 | 126 | 123 |
| 10 Hz off-center crossings, out of 216 | 142 | 142 |
| 10 Hz near misses, out of 216 | 135 | 131 |

Four source totals improved, 23 tied and zero worsened at 10 Hz (two-sided exact sign test, p = 0.125). Dogs contributed five additional tracks, clocks two, roosters and sneezes zero. The aggregate gain repeated under this shift, but the crossing gain disappeared and the near-miss outcome changed. Only four sneeze recordings had non-silent center crops. This evaluates a fixed numerical selector with real background recordings and synthetic trajectories. [Frozen protocol](repair-category-shift-e3un_esn/protocol.json) · [Source manifest](repair-category-shift-e3un_esn/manifest.json) · [Paired scene outcomes](repair-category-shift-e3un_esn/results.json)

## Can a visual lesson identify a damaged acoustic track?

We gave each scene four known, randomly reordered trajectories. In the damaged condition one track moved by 30 or 60 Hz in either direction. The paired clean condition had identical observations and undamaged coordinates. A source contributed three layouts. Every arm evaluated the same 16 edits on 96 first-pass spectrogram bins, nominated four edits, retained the incumbent, and used 96 further bins to choose. Nuisance amplitudes were fitted at the starting coordinates on a separate 192 bins. The target measured whether each original component retained its identity and frequency to within 10 Hz. We trained the visual selector on 512 synthetic grayscale line patterns with independent visual labels. Its six inputs describe changes in reconstruction error under the four possible edits. The model saw these same engineered features at audio inference.

| Rule | Damaged scenes, correct tracks / 324 | Clean scenes, correct tracks / 324 | Damaged component located / 81 |
|---|---:|---:|---:|
| Global four best first-pass edits | 291 | 303 | — |
| Known damaged component, sham component when clean | 310 | 314 | 81 |
| Visual training | 283 | 306 | 61 |
| Shuffled visual training labels | 245 | 316 | 12 |
| Random component | 251 | 316 | 21 |
| Component of lowest-error edit (follow-up) | 289 | 307 | 67 |

Known location added 19 tracks on damaged scenes, improving ten of 27 source totals and tying the other 17. Its repair was exactly correct in 67/81 damaged scenes. The global shortlist contained the correct edit in 79/81 scenes but selected it in only 58. Visual lessons localized damage on 61/81 scenes versus 21/81 with uniform choice. A simple acoustic error rule localized it on 67/81. On clean scenes the global rule damaged 21 tracks and the visual rule damaged 18. This is evidence for the value of accurate localization and for a verifier bottleneck. The learned policy has yet to outperform the ordinary error baselines. We supplied repairable defects, correct initial coordinates for the unaffected tracks and the full set of correction magnitudes. The 27 backgrounds came from a previous study, with fresh synthetic mixtures. The best-edit component control was added after seeing the main results; replay preserved every original nomination outcome. [Primary protocol](track-owner-nkphr2bz/protocol.json) · [Results with follow-up control](track-owner-fsx7z8hi/results.json)

## Verifying scoped repairs after refitting loudness

The primary intervention estimated each proposed trajectory set's four amplitudes on the original 192 fitting bins. The baseline reused the incumbent's amplitudes. All arms shared the identical shortlist and 96 verification bins. An exploratory confidence rule kept the incumbent unless the mean reduction in squared error exceeded one estimated standard error. Correlated bins make this a heuristic. Three fresh mixture seeds, 57 previously used recording sources in disjoint cohorts, three layouts and paired damaged/clean conditions gave 1,026 evaluations.

| Verifier | Shifted backgrounds, damaged / 972 | Shifted, clean / 972 | Environmental, damaged / 1,080 | Environmental, clean / 1,080 |
|---|---:|---:|---:|---:|
| Fixed loudness | 867 | 903 | 946 | 998 |
| Refit loudness | 901 | 897 | 996 | 975 |
| Fixed, require stronger evidence to edit | 854 | 959 | 947 | 1,056 |
| Refit, require stronger evidence to edit | 887 | 960 | 983 | 1,048 |

Refitting alone improved the combined shifted outcome by 28 tracks; 13 sources improved, nine worsened, five tied, with one of three seeds negative. The exploratory guarded refit gained 34 against the guarded fixed baseline on shifted sources (18 improved, three worsened, six tied) and 28 on environmental sources (17 improved, six worsened, seven tied). Against the original unguarded baseline, guarded refitting gained 77 and 87 tracks respectively. The results depend on the assumed prevalence of clean inputs. The input budget and candidate count were equal; refitting incurs four additional small least-squares solves per shortlist if the incumbent fit is reused. The test uses supplied tracks, a guaranteed inverse edit and stable component IDs. Current evidence supports a better verification rule in this diagnostic; transfer to naturally occurring fitter errors remains open. [Protocol](refit-verifier-lm4v3dt4/protocol.json) · [Source-level results](refit-verifier-lm4v3dt4/paired-summary.json) · [Individual choices](refit-verifier-lm4v3dt4/results.json)

## Do repaired tracks improve when the incumbent comes from the fitter?

We replaced the artificial single defect with the output of the frozen four-step acoustic fitter. Across two new mixture seeds, three layouts and 27 previously used field backgrounds, there were 162 scenes and 648 known synthetic tracks. One-to-one trajectory matching allows the fitter to return components in any order. Every verification arm saw the incumbent and the same four shortlisted translations out of 16 possible edits.

| Rule | 10 Hz matches | 25 Hz matches |
|---|---:|---:|
| Untouched fitter | 351 | 479 |
| Fixed loudness | 346 | 476 |
| Fixed loudness plus guard | 351 | 480 |
| Refit loudness | 344 | 475 |
| Refit loudness plus guard | 351 | 481 |
| Best available in shortlist, by threshold | 360 | 487 |
| Best available in full pool, by threshold | 402 | 491 |

The primary guarded refit gained five 10 Hz matches over unguarded fixed verification. Six source totals improved, one worsened and 20 tied. All five net matches came from the second mixture seed. Guarding alone matched the guarded refit's 10 Hz total; the untouched fitter did too. The earlier improvement in the deliberate-damage task therefore gave no net 10 Hz improvement over leaving naturally fitted tracks unchanged. Here the shortlist contained only nine of the 51 additional matches attainable by ideal selection from the full pool. These ceilings use evaluation labels. Each layout used its own designated frozen proposal checkpoint, so layout and checkpoint effects cannot be separated. [Protocol](fitted-track-verifier-oipsjwwv/protocol.json) · [Counts and source differences](fitted-track-verifier-oipsjwwv/summary.json)

We then refit amplitudes before ranking all 16 edits, retaining four editing slots and the same guarded final decision. This additional computation reduced the shortlist ceiling from 360 to 356 and selected matches from 351 to 350. Averaged over every four-edit subset with the incumbent retained, uniform nominations gave a ceiling of 363.75 and selected 349.60. This follow-up used the same scenes; every original guarded decision replayed exactly. The two first-pass magnitude rankings can discard useful edits even relative to uniform selection. The final selection rule also extracts little of the headroom available in random shortlists. [Follow-up protocol](refitted-shortlists-_hh9racj/protocol.json) · [Exact random comparison](refitted-shortlists-_hh9racj/totals.json)

## Local scoring and one edit per component

We tested whether overall magnitude error hides improvements near the displaced track. Each arm retained the starting fit and nominated four of the same 16 single-track edits. The local score weighted improvement near the old or new track center, using one analysis-window frequency width (41.67 Hz). A protected variant also penalized increases in error near other tracks. A fourth arm spent one nomination per component, choosing its best shift by global error. All arms used the same guarded amplitude-refit verifier. Every global decision reproduced its parent evaluation.

| Nomination rule | Shifted, best available / selected at 10 Hz | Environmental, best available / selected at 10 Hz |
|---|---:|---:|
| Global error | 360 / 351 | 469 / 452 |
| Local error | 362 / 350 | 469 / 451 |
| Local plus neighboring-track penalty | 362 / 350 | 470 / 451 |
| One edit per component | 379 / 347 | 480 / 450 |

Local scoring did little for the shortlist. Component coverage was an exploratory control on the 27-source cohort and the primary comparison on the disjoint 30-source cohort with two new mixture seeds. Its 10 Hz shortlist advantage replicated (+19 and +11), as did a small loss in final recovery (−4 and −2). At 25 Hz, the component-diverse shortlist gained one possible match on the first cohort and lost eight on the second. The first global shortlist covered 2.22 distinct components on average. The demonstrated gain concerns the best available tight-tolerance edit, which requires evaluation labels to identify. Both cohorts use familiar background recordings mixed with generated signals. [Initial results](local-nominations-4zahneqs/summary.json) · [Replication results](local-nominations-ceez0n_w/summary.json)

## Phase-aware verification on frozen component-diverse shortlists

Four 32 ms excerpts supplied 1,024 PCM samples per mixture. For each candidate and each excerpt, least squares fit sine/cosine coefficients for the four proposed sweeps on the first half and predicted the second half. The two verifiers used identical coefficients, predictions, observations and candidate lists. One compared complex Fourier coefficients (equivalent to waveform MSE, checked numerically); the other compared their magnitudes. Each retained the incumbent unless the mean advantage across four blocks exceeded one estimated standard error. This threshold is a heuristic. The magnitude-score arm still uses phase information during fitting. Only final scoring discards it.

| Cohort | Tracks | Untouched / guarded magnitude / guarded phase at 10 Hz | Same comparison at 25 Hz |
|---|---:|---:|---:|
| Shifted, 27 sources | 648 | 351 / 350 / 366 | 479 / 477 / 476 |
| Environmental, 30 sources | 720 | 453 / 451 / 470 | 594 / 592 / 596 |
| Replication, 18 sources | 432 | 277 / 273 / 283 | 364 / 363 / 363 |

Phase-sensitive scoring gained 16, 19 and 10 tightly matched tracks over the same-sample magnitude comparator, and 15, 17 and six over the untouched fitter. On the first two cohorts, adding one nomination per component improved phase selection over global nominations by 11 and eight matches. On the third it gained two. The 25 Hz comparison was mixed. The third run froze settings before generating two new mixtures per layout on 18 original source IDs disjoint from both other cohorts. Background recordings were previously used in other experiments. This test shares the four-linear-chirp signal family with the verifier and does not demonstrate that a network learned phase processing or that the algorithm works on natural foregrounds. Comparisons with the earlier spectrogram verifier confound representation with access to different observations. [Initial protocol](phase-track-verifier-7zmqr19f/protocol.json) · [Initial outcomes](phase-track-verifier-7zmqr19f/summary.json) · [Replication outcomes](phase-track-verifier-1s5s6692/summary.json) · [Replication source differences](phase-track-verifier-1s5s6692/source-summary.json)

## Verification under curvature and interruption

On 18 previously used original recordings we paired each new mixture with a curved and an interrupted variant. Curvature bent each track by ±32 Hz at its midpoint; interruptions silenced each track around a different verifier excerpt. Background power was set to 0 dB relative to the foreground separately for each variant. The frozen fitter and verifier still assumed linear sweeps. Each condition had 432 tracks (108 scenes); one-to-one matches used only active times. The linear condition controlled for the new seeds and checkpoint rotation.

| 10 Hz matches | Incumbent | Shortlist ceiling | Guarded magnitude | Guarded phase | Learned both scores | Learned phase only |
|---|---:|---:|---:|---:|---:|---:|
| Linear | 283 | 296 | 285 | 284 | 284 | 284 |
| Curved | 249 | 254 | 248 | 250 | 249 | 250 |
| Interrupted | 255 | 267 | 257 | 263 | 262 | 263 |

The previously consistent phase advantage reversed by one track on the paired linear control. It gained two relative to magnitude on curves and six on interruptions. The phase arm improved interrupted results on five original sources and tied on the other 13. With curvature the entire shortlist offered only five extra matches over the incumbent. At 25 Hz phase scored 365, 364 and 356 across the three conditions, compared with 367, 362 and 355 for magnitude. [Stress test](nonlinear-phase-rw89wtfz/summary.json)

A follow-up trained ridge selectors on 342 linear scenes from 57 disjoint sources. Each edit's target was the change in true 10 Hz matches. The intercept allowed retention of the incumbent. Training used 11 summary features of blockwise relative score gains for the combined model and five for the phase-only model. On the 18 evaluation sources, the fitted phase-only rule matched the hand-written phase guard's 10 Hz totals in all conditions. Adding magnitude features gained nothing and lost one match in each mismatch condition. The shuffled-label control matched the incumbent totals. This was an exploratory follow-up after examining the hand-written rules on these test scenes. The prospective test is a richer repair vocabulary on unseen foreground families, especially where the current edits cannot follow curvature. [Training protocol](learn-phase-confidence-titf2en5/protocol.json) · [Independent-source outcomes](learn-phase-confidence-titf2en5/summary.json)

## Transfer of a bend profile from raster lessons to acoustic track repair

A 13-weight piecewise-linear model estimated a displacement profile from 128 grayscale drawings. Each drawing supplied signed bend strength; we extracted column centroids and subtracted their best straight-line fit. The coordinate mapping, linear interpolation, size menu, track translations and verifier were externally implemented. Audio inference applied the frozen profile in frequency over time. No audio labels or examples fitted its weights. The exact analytic control used the same centering. At a 32 Hz bend the visual profile differed from the analytic one by 0.067 Hz RMS, versus 9.59 Hz for training with shuffled coordinates. The training drawings and audio test curves shared the same parabolic family.

| Selected matches within 10 Hz, out of 432 per condition | Untouched | Translation only | Shuffled bend | Visual bend | Exact bend | Mixed menu |
|---|---:|---:|---:|---:|---:|---:|
| Curved sweeps | 234 | 232 | 235 | 245 | 245 | 246 |
| Straight sweeps | 297 | 317 | 297 | 297 | 297 | 297 |

Visual bends improved over translations on 12 source totals and tied on six in the curved condition; the two fresh seeds gained six and seven respectively. The visual arm offered a 277-match ceiling, of which 245 were recovered. At 25 Hz, all curved arms tied the untouched 368. Every specialized menu screened four signed sizes per component and supplied four edits plus incumbent to the same phase verifier. The exploratory mixed menu split that budget between ±32 Hz translations and ±32 Hz bends. Its linear shortlist ceiling fell to 299 from 331 for translations alone. Removing the smaller translation and competing for slots are confounded in this follow-up. All previous per-scene outcomes replayed exactly. This is reuse of a visually fitted operation under a supplied mapping; automatic discovery of the mapping and effective allocation of the edit budget remain open. Eighteen background recordings were previously used, and only the generated mixtures are fresh. [Primary protocol](visual-bend-lsznu8a7/protocol.json) · [Follow-up outcomes](visual-bend-8i9g5810/summary.json)

## Can a learned router choose the bend or translation menu?

A ridge router learned from 360 scenes on 30 background sources. We evaluated it on 216 fresh scenes using 18 disjoint recording sources. It saw 13 residual statistics computed from available spectrogram probes before nomination. Taking four small finite differences cost four extra predictions. Each routed choice spent its entire ordinary budget on one menu. We computed both potential outcomes offline. The utility target was the difference in verified 10 Hz matches, and the family target labeled straight versus curved signals. Training labels came from the synthetic generator. The visual bend profile was unchanged.

| Policy | Curved, out of 432 | Linear, out of 432 | Total at 10 Hz | Total at 25 Hz |
|---|---:|---:|---:|---:|
| Always translate (training-best fixed) | 240 | 296 | 536 | 721 |
| Always use visual bend | 243 | 278 | 521 | 717 |
| Predict utility | 242 | 296 | 538 | 719 |
| Predict foreground family | 245 | 293 | 538 | 720 |
| Known foreground family | 243 | 296 | 539 | 719 |
| Best actual 10 Hz outcome per scene | 246 | 297 | 543 | 721 |

The family classifier identified 191/216 scene families (93/108 curved and 98/108 linear). The utility router chose the bend in 41 curved and three linear scenes. Its two-track gain was only one better than the prespecified shuffled-fit control. Only 29/216 test scenes changed 10 Hz totals between menus. In an exploratory 1,000-run audit shuffling the training utility labels only within matched straight/curved scene pairs, 47.3% of fitted policies equaled or beat the actual two-track gain. This conditional shuffle preserves pair-level difficulty and the training mean. Recognizing geometry transferred across recording sources; a reproducible advantage from utility supervision remains unestablished. These tests use supplied geometric and residual features and a hand-built phase-aware verifier. [Study protocol](bend-menu-router-n0838ywn/protocol.json) · [Menu outcomes](bend-menu-router-n0838ywn/summary.json) · [Permutation audit](bend-menu-router-n0838ywn/permutation-audit.json)

## Visual teaching for choosing a signed acoustic repair

We independently crossed two foreground geometries with five required actions: leave the track alone, translate up/down, or bend up/down. The designated component and its current proposed path were supplied. All five conditions shared the same audio for a given geometry. A 5-class ridge classifier learned only on 2,000 grayscale image strips, with supervised repair labels. Both visual and acoustic strips were summarized by energy-centroid offsets from the current path, a supplied coordinate mapping. Evaluation used two new mixture seeds per cohort and no audio training. Every damaged track had an exact inverse action available. Distinct actions differed by more than 10 Hz mean path error, so correct routing also gives the number of final target tracks within 10 Hz.

| Exact actions recovered | Environmental, 18 sources / 1,080 cases | Shifted, 27 sources / 1,620 cases |
|---|---:|---:|
| Image-trained classifier | 743 | 1,105 |
| Same training with shuffled visual labels | 219 | 313 |
| Nearest displacement template | 745 | 1,167 |
| Always keep | 216 | 324 |

The two cohorts used identical classifier arrays and disjoint recording IDs. On the replication, visual training corrected 968/1,296 damaged tracks versus 962 for the template. Its disadvantage came from changing valid tracks: only 137/324 clean tracks survived, versus 205 for templates. An agreement rule preserved 219/324 clean tracks, but repaired only 897 damaged ones. The learned classifier transferred signed action selection to both scene geometries. Its practical advantage over direct template matching remains unestablished. These cases deliberately balance known errors and use synthetic foregrounds; the experiment does not measure identification of the responsible track, repair discovery, or routing performance at the natural prevalence of errors. [Primary protocol](factorial-routing-tkhgdgli/protocol.json) · [First confusion matrices](factorial-routing-tkhgdgli/summary.json) · [Replication](factorial-routing-9os4mjkk/summary.json)

## Can a learned keep decision protect clean tracks?

We froze the image-trained action classifier, fitted a six-feature linear gate on labeled audio from nine sources, and chose its acceptance threshold on nine separate sources. The gate could veto an edit but could not change which correction was proposed. Its inputs included the visual score margin, displacement-template fit and variation along the observed path. A single-margin baseline used the same calibration data and retention target. Both kept 294/326 correct damaged repairs in calibration. Before the main test we specified a dual criterion: preserve more clean tracks and retain at least 90% of the original correct repairs. Evaluation used assigned synthetic defects and a supplied target track.

| Policy | Archived 27 sources: clean kept / 324 | Damaged repaired / 1,296 | Fresh mixtures on 30 sources: clean kept / 360 | Damaged repaired / 1,440 |
|---|---:|---:|---:|---:|
| Frozen visual classifier | 137 | 968 | 195 | 1,145 |
| Direct template | 205 | 962 | 245 | 1,129 |
| Visual plus margin threshold | 212 | 823 | 257 | 982 |
| Visual plus learned gate | 204 | 865 | 276 | 1,008 |

On the primary 30-source test the learned gate preserved 81 more clean tracks but retained 88.0% of previously correct repairs, below the 90% target. It beat the calibrated margin in both columns. The direct template gave up 31 clean tracks compared with the learned gate but corrected 121 additional damaged tracks. At the benchmark's 20% clean prevalence, the template achieved 1,374/1,800 correct actions, compared with 1,284 for the learned gate. On the 27-source test, retention was 89.4%; unlike the primary result the margin preserved more clean tracks than the learned gate. Both tests were source-disjoint from development. The fresh cohort used new synthetic mixtures on previously studied recording backgrounds. [Protocol](abstain-repair-jmcml9f4/protocol.json) · [Results](abstain-repair-jmcml9f4/summary.json) · [Paired source counts](abstain-repair-jmcml9f4/sources.json)

## Does the frozen abstention rule protect tracks produced by the fitter?

We reconstructed the observed spectrogram for 342 archived fitted scenes, assessed all four estimated tracks independently and applied their accepted edits simultaneously. One-to-one matches were recomputed afterward. The 10 Hz clean indicator before editing used a maximum-cardinality assignment, breaking ties by lowest total frequency error. Every untouched scene reproduced its previous 10 and 25 Hz counts. Observations came from synthetic straight sweeps in environmental recordings from 57 original sources disjoint from gate development. The fit and its errors were endogenous; the number of foreground components was supplied.

| 10 Hz matches | Shifted / 648 | Environmental / 720 |
|---|---:|---:|
| Untouched | 351 | 453 |
| Image-trained repair classifier | 289 | 364 |
| Learned gate | 315 | 408 |
| Margin gate | 317 | 410 |
| Template | 328 | 405 |
| Ideal veto on classifier proposals | 399 | 492 |
| Ideal choice across full joint menu | 433 | 526 |

Before editing, 804/1,368 fitted tracks met the 10 Hz criterion. The classifier proposed edits for 801 tracks, including 269 that were already correct. The learned gate passed 268 proposals, of which 149 targeted already-correct tracks. Its final total was 723 versus 653 without gating and 804 untouched. Among proposed edits scored individually while holding the other tracks fixed, 87 improved the total and 238 worsened it. The gate passed 47 of the beneficial edits and 128 of the harmful ones. It disproportionately removed neutral edits; about 54% of both beneficial and harmful edits survived. The oracle veto and full-menu ceilings use hidden truth for diagnosis. At 25 Hz, the learned gate tied the untouched total (1,073). The assigned-defect gate did not improve naturally fitted tracks at the primary tolerance. [Primary outcomes](gate-on-fits-06f_68h0/summary.json) · [Oracle audit](gate-on-fits-cdlb55ie/ceiling-summary.json)

## Learning a veto from consequences on actual fitter proposals

We trained a ridge model on the change in 10 Hz matches caused by each individual nonzero visual edit to the real fitter output (401 proposed edits on 30 environmental recording sources). The final evaluation rematched all accepted edits jointly. Frozen policies were tested on 27 shifted and 18 other recording sources, with no source shared with consequence training. The linear foregrounds and recordings came from archived fitter studies. The older artificial-defect gate had seen the 18-source cohort during its development. Phase scoring supplied four 256-sample excerpts from the noisy waveform and fitted local sinusoidal coefficients under each proposed trajectory. A fixed rule accepted the same edit if its mean waveform-error improvement exceeded one estimated block standard error. The learned combination used six existing strip-based features and six phase features; its threshold was zero predicted net gain.

| Selected 10 Hz matches | Shifted, out of 648 | Third cohort, out of 432 |
|---|---:|---:|
| Untouched fitter | 351 | 277 |
| Artificial-defect gate | 315 | 256 |
| Consequence-trained, original six features | 351 | 277 |
| Fixed phase rule | 379 | 297 |
| Consequence-trained with phase evidence | 384 | 297 |
| Shuffled targets, with phase features | 349 | 277 |

The primary consequence-only intervention tied the untouched fitter on both cohorts. Adding phase evidence improved the net by 33 and 20; compared with the fixed phase rule, the extra gain was five and zero. The combined model improved 21 of 27 source totals, tied four and lost two; on the third cohort it improved 13 and tied five. At 25 Hz it gained three and zero over untouched. A subsequent ablation fitting only the six phase features achieved 388 and 297. Fitting only the final unnormalized guard score achieved 354 and 277. These exploratory comparisons do not isolate which other phase features matter. The model learns acceptance from known synthetic truth, with an explicit waveform model matched to the linear-sweep foreground and a supplied edit family. [Protocol](consequence-gate-vxawkn0n/protocol.json) · [Test results and edit counts](consequence-gate-vxawkn0n/summary.json) · [Feature ablation](consequence-gate-vxawkn0n/ablation.json)

## What does the visual proposal contribute before phase verification?

On the same frozen fits, every matched policy proposed one signed edit per component flagged by the visual classifier. A common waveform verifier accepted or rejected each proposal; final scoring rematched all components jointly. We enumerated the exact expected outcome for uniform signed actions and for a random direction within the visually selected family. The template control chose its nearest nonzero edit. A higher-cost reference scored all four actions and picked the strongest passing one.

| 10 Hz matches | Shifted / 648 | Third / 432 | Environmental / 720 |
|---|---:|---:|---:|
| Untouched fitter | 351 | 277 | 453 |
| Uniform signed edit, expected | 363 | 284 | 462.25 |
| Visual family, random direction, expected | 371.5 | 290.5 | 471 |
| Nearest nonzero template | 374 | 294 | 469 |
| Visual proposal | 379 | 297 | 474 |
| Test four actions with waveform verifier | 384 | 298 | 484 |

On the two designated comparison cohorts, the visual policy recovered 29 more tracks than uniform proposals with the same candidate budget. Retaining the visual family accounted for 15 of that difference and using its direction for 14. It gained eight over nearest templates. Those eight net matches came from four improved and one worsened source in the shifted cohort, and three improved sources in the third. At 25 Hz the visual and template arms differed by only one match pooled across both cohorts. These comparisons reuse archived mixtures and condition on the visual model's decision to target a component. They isolate edit identity within a supplied menu; they do not establish autonomous localization, learning on natural foregrounds, or total computational parity with a nonlearned template. [Protocol](phase-proposal-controls-5k9vvzpx/protocol.json) · [Outcomes](phase-proposal-controls-5k9vvzpx/summary.json) · [Source-level uncertainty](phase-proposal-controls-5k9vvzpx/source-audit.json)

## Selecting one track under a one-check budget

Every fitted component received its highest-scoring nonzero edit from the same frozen image classifier. A router chose exactly one of the four components before waveform verification. The same phase guard accepted or rejected that edit. We enumerated all four potential outcomes offline for evaluation and an exact random-owner expectation. The primary visual baseline routed to the component with the strongest edit-over-keep margin. A second router fitted a within-scene centered ridge model on actual, verified single-edit gains on 30 environmental sources. It could read classifier scores and observed spectrogram-strip statistics, with no candidate waveform measurements before choosing the owner. Training used known synthetic trajectories for outcome labels.

| 10 Hz matches | 27 shifted sources / 648 | 18 other sources / 432 |
|---|---:|---:|
| Untouched | 351 | 277 |
| Uniformly chosen component, expected | 359 | 282.25 |
| Visual edit-over-keep confidence | 353 | 284 |
| Template improvement for the proposed edit | 359 | 287 |
| Router trained on measured repair gains | 377 | 291 |
| Same router, shuffled within-scene training labels | 352 | 279 |
| Best single owner, using test labels | 384 | 298 |

The visual confidence rule did not consistently generalize to track selection. Outcome-trained routing improved on both uniform selection and the template rule in the two source-disjoint test cohorts. At 25 Hz the trained router gained only one match over untouched across both cohorts. An exploratory exact control chose uniformly among components proposing the same signed action as the trained router's choice. This reached 366.58 and 284.67, leaving gains of 10.42 and 6.33 for choosing the particular component. At least two components proposed that same action in 120/162 and 81/108 scenes respectively. Prior experiments used the same recordings and linear mixtures; new waveforms and foreground families remain important tests. [Protocol](one-check-localization-lrt4_oea/protocol.json) · [Totals](one-check-localization-lrt4_oea/summary.json) · [Action-conditioned comparison](one-check-localization-lrt4_oea/action-audit.json)

## Does one-check routing transfer to curved and interrupted audio?

We froze the router trained on 30 environmental sources and tested two new mixture seeds on 45 disjoint test sources previously used for other evaluations. Each scene was rendered three ways with paired trajectories, field recording, spectrogram probes, checkpoint and 0 dB foreground-to-background ratio. Curvature was ±32 Hz at the midpoint. In the interrupted condition each track fell silent around a different waveform-verifier excerpt. We evaluated frequency error only when its reference track was active. Comparisons used one signed edit proposed per component and one waveform check per policy. Training and all acceptance thresholds stayed fixed.

| Family, across 1,080 tracks per row | Untouched | Uniform owner, expected | Template ranking | Trained router | Best available owner at 10 Hz |
|---|---:|---:|---:|---:|---:|
| Linear | 639 | 648.00 | 652 | 661 | 677 |
| Curved | 523 | 527.25 | 526 | 529 | 539 |
| Interrupted | 507 | 514.75 | 519 | 525 | 541 |

The straight-trained router beat uniform routing by 7.25 and 5.75 tight matches on linear signals and by 6.25 and four on interrupted signals. For curved signals the differences were −0.25 and +2. The maximum achievable gain from owner choice over untouched was 16 on curved scenes, versus 38 on linear and 34 on interrupted scenes; this ceiling includes the fixed proposal and phase guard. Small curvature gains cannot by themselves distinguish limited routing ability from poor proposals or rejected good edits. All foregrounds were procedural; transfer to natural foreground audio remains untested. [Frozen protocol](one-check-family-shift-qbek7v_n/protocol.json) · [Full outcomes](one-check-family-shift-qbek7v_n/summary.json) · [Paired source differences](one-check-family-shift-qbek7v_n/source-audit.json)

## Where curved one-check opportunities disappear

We replayed all 810 paired scenes and reproduced the preceding family-shift summary byte for byte. For every track and signed edit (16 alternatives per scene), we scored the possible single edit against all four true trajectories before and after the fixed waveform guard. Incumbent retention was permitted in the diagnostic ceilings. Every previously recorded per-owner outcome was recovered exactly. These are retrospective bounds using synthetic truth.

| Stage, 10 Hz matches across both cohorts | Straight | Curved | Interrupted |
|---|---:|---:|---:|
| Untouched | 639 | 523 | 507 |
| Best of all 16 before verification | 741 | 634 | 631 |
| Best of four visual proposals before verification | 707 | 590 | 578 |
| Best of four visual proposals passing verification | 677 | 539 | 541 |
| Actual frozen owner selector | 661 | 529 | 525 |

On curves, visual nomination lost 44 attainable matches, waveform verification lost another 51, and owner selection lost ten. The attribution is conditional on this order. Applying the guard to all 16 edits before nomination lowered the full curved ceiling from 634 to 560. The vocabulary therefore contains useful curved repairs that current verification cannot recognize. Exhaustive counterfactual scoring does not imply an implementable single-check selector. [Audit protocol](curved-repair-audit-7pm9ljrg/protocol.json) · [Cohort breakdown](curved-repair-audit-7pm9ljrg/summary.json)

We also fitted a ridge model that jointly scores owner and edit using the existing strip observations, then spends one waveform check. Training covered all three foreground families. In the primary 18-to-27-source comparison the joint selector reached 297 curved matches versus 296 for the frozen straight-trained selector and 298 for a sequential selector retrained on the same scenes. In the reverse source split the counts were 233, 233 and 234. The same synthetic seeds were used across source groups in this exploratory follow-up; sources were disjoint but generated foreground content may repeat. Joint ranking alone gave little benefit on the curved targets. [Joint selector results](joint-edit-choice-e_9sa0t5/summary.json)

## Timing the waveform check for a bend

For each frozen visual proposal and selected owner, we compared the midpoint listening schedule with high- and low-displacement schedules. The latter picked the most or least displaced 256-sample block from nine fixed candidates in each quarter. Signed bends use one supplied shape, so this yields fixed schedules for that shape rather than content-adaptive sensing. Translations retained midpoint windows. The four blocks were nonoverlapping and used the same 1,024 PCM samples by count, fitted coefficients per excerpt and acceptance rule. Every midpoint decision and reference candidate delta was checked against the archived study.

On the original 270 curved scenes, the fixed, high- and low-displacement rules recovered 529, 532 and 541 of 1,080 tracks at 10 Hz. Against fixed windows the high rule gained two and one on the 18- and 27-source cohorts; the low rule gained six on each. At 25 Hz all three tied at 840. Among 101 nominated bends the low rule admitted 35, including 14 beneficial and zero harmful at 10 Hz. The high rule admitted 46, including five beneficial and zero harmful. The low rule's accepted edits gained 14 versus 6.69 expected if the same numbers were accepted uniformly within each cohort and signed bend. Accepting all bends would gain 18 in this subset; phase verification of translations was unchanged. Other foreground families offer an important check on that last policy. The low schedule was a control in the original experiment. [Protocol](bend-listening-dmnjn755/protocol.json) · [Full results](bend-listening-dmnjn755/summary.json) · [Acceptance audit](bend-listening-dmnjn755/acceptance-audit.json)

The prospective repetition on two new mixture seeds used the same 45 background sources. Fixed/high/low recovered 584/577/583 curved tracks at 10 Hz. Low minus fixed was +1 on the 18-source and −2 on the 27-source cohort. The original low-window advantage failed to replicate. Always accepting nominated bends yielded 587 curved matches, but on straight scenes it fell from 692 to 681 and on interrupted scenes from 563 to 537. The evidence supports retaining the existing schedule as baseline. It does not establish that the waveform verifier's curved-track failures can be fixed by changing these four sample locations. [Fresh-seed protocol](replicate-listening-nq5t6qqt/protocol.json) · [Replication results](replicate-listening-nq5t6qqt/summary.json)

## Is waveform prediction or the acceptance threshold rejecting useful bends?

We froze the chosen owner, signed edit and four fixed 256-sample windows. For bends we compared the existing one-standard-error heuristic, accepting any positive mean reduction in waveform error, forward/reverse cross-prediction averaged within blocks, and unconditional acceptance. Translations always used the existing guard. The first seed pair reproduced all previous fixed and unconditional scores by cohort and family; the second pair provided fresh paired mixtures on the same 45 source backgrounds. The full stage-level ceilings from earlier experiments include all four owners; this study concerns the actually selected proposal.

| 10 Hz matches out of 1,080 per cell | Replay guarded / positive mean | Fresh guarded / positive mean |
|---|---:|---:|
| Curved | 584 / 585 | 566 / 575 |
| Straight | 692 / 691 | 691 / 690 |
| Interrupted | 563 / 560 | 527 / 527 |

Of 23 beneficial nominated bends on curved foregrounds across the two seed pairs, the guard accepted nine, rejected eleven despite a positive waveform score, and rejected three because the mean score did not favor the edit. Dropping the uncertainty threshold yielded ten net additional curved matches (eleven beneficial extra decisions, one harmful). On the fresh pair the nine net gains were spread over seven sources, with 38 ties and no losses. Straight and interrupted controls lost five net matches pooled across the two seed pairs. Always permitting bends on fresh interrupted signals lost 31 relative to guarded verification. Bidirectional cross-prediction with the original guard changed curved totals by −1 on replay and +1 on fresh mixtures. At 25 Hz both forward threshold rules tied on curved signals. These are selected edits on four linear or synthetic curved or interrupted sweeps, and all seed pairs reuse the same field sources. [Protocol](bend-threshold-h55tv609/protocol.json) · [Results](bend-threshold-h55tv609/summary.json) · [Paired decision audit](bend-threshold-h55tv609/disagreement.json)

## Choosing the bend threshold from observed scene geometry

A balanced ridge classifier estimated curvature from the mean and dispersion of ten existing track-strip features across four components. Each cohort's classifier was trained on the opposite cohort using earlier mixture seeds; models were frozen before generating the prospective mixtures. If the scene was classified as curved, a bend could pass on positive mean waveform improvement. Other decisions used the ordinary guard. Both fixed policies used identical owners, actions, windows and waveform budgets.

| 10 Hz matches out of 3,240 | Guard | Relaxed | Model chooses | True family supplied |
|---|---:|---:|---:|---:|
| Archived evaluation seeds | 1,784 | 1,792 | 1,789 | 1,793 |
| Prospective seeds | 1,792 | 1,798 | 1,796 | 1,802 |

On the prospective set, the adaptive rule gained six curved matches over the guard and lost one each on straight and interrupted tracks. It missed four of the relaxed rule's extra curved matches. On 64/810 scenes the thresholds made different decisions. Using the true family would have beaten the best fixed policy by only four matches on the new seeds and one on the archived evaluation. The learned classifier therefore failed the primary comparison against both fixed benchmarks. At 25 Hz the adaptive and guarded totals were identical (2,521) on the prospective test. Source groups were disjoint across each fit/test comparison but these recordings were used in prior studies; fresh mixture seeds provide new synthetic foregrounds only. [Protocol and split](context-bend-threshold-d8j8ty92/protocol.json) · [Outcomes](context-bend-threshold-d8j8ty92/summary.json)
