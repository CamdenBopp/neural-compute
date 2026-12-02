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
