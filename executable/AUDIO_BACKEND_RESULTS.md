# Audio pulse backend: neural acquisition failures and native repair

The pulse API is deliberately shared with the existing visual hierarchy: `nc_bit_pulse(encoded_bit,start_ms,signal_ms,gap_ms)` returns the updated cursor; `nc_finish_sequence(end_ms)` closes the sequence. The audio implementation must generate quarter-amplitude bipolar sine PCM at 8000 Hz, followed by exact zero gaps. Carrier constants are supplied externally through public `NC_F0`/`NC_F1` compilation macros. Binding those constants is not learned frequency selection.

Each neural condition uses three generation seeds, up to three proposals per seed, and development-only repair feedback. On the first development success, sealed probes run once and stop the search even if they fail. The trusted unit-test driver only parses arguments and serializes returned integers; it contains no waveform algorithm. Function-only trials are excluded from whole-program retention and default supervised exports.

| Condition | Verified neural functions | Finding |
|---|---:|---|
| Original 4B request | 0/3 | Ambiguous unnamed PCM declaration was a harness documentation defect; invalid C, sample-rate errors and placeholder output also occurred. |
| Named PCM arguments, 4B | 0/3 | Explicit `float *samples,int count,int sample_rate` did not fix generation; wrong phase units and invalid scalar-address expressions remained. |
| Named PCM arguments, 7B | 0/3 | Attempts redefined public carrier macros despite the contract, with timing/sample confusion. Different pretraining prevents attributing this to parameter count. |
| Named arguments plus verified oscillator source, 4B | 0/3 | Two seeds produced correct development waveforms and returns but failed held-out duplicate-finish or pulse-after-finish rejection. |

Artifacts: [original request](../artifacts/executable/audio-pulse-acquisition/20261124T192331706921Z/), [named 4B](../artifacts/executable/audio-pulse-acquisition/named-4b/20261124T192921028480Z/), [named 7B](../artifacts/executable/audio-pulse-acquisition/named-7b/20261124T193217615220Z/), [source-reference 4B](../artifacts/executable/audio-pulse-acquisition/reference-4b/20261124T194052946312Z/). Earlier failed conditions remain unchanged.

## Native register-selection control

A separate [registered native search](../artifacts/executable/audio-register-repair/plan.json) starts from one named-4B candidate with correct state checks but incorrect phase scaling. The human-selected repair site is the operand in `angular_freq * t`. The grammar replaces that operand with an already-declared numeric variable, without adding operators, literals, waveform code or guards. Candidate 12 changes `t` to the existing sample index `i` and passes all eight original probes.

This is native-assisted repair of model source, with zero neural action tokens. Selecting the parent and repair site is additional human assistance; one selected case is not a general synthesis success rate. The repaired function is stored separately, rather than admitted into the source-preserving model-authored component registry. [Source and provenance](../artifacts/executable/audio-register-repair/20261124T194636292505Z/backend-provenance.json).

A [fresh stress cohort](../artifacts/executable/audio-register-repair/stress-20261124T195153754869Z/summary.json) passes **60/60** probes: three carrier pairs, randomized pulse sequences, an empty finish, the 15-second boundary, and invalid state/bit/duration/end calls. Invalid-call checks additionally require the exact valid PCM/return prefix before trapping. This is finite evidence, not a proof over all integer inputs or carrier values. In particular, extreme integer-overflow inputs were not tested.

## What this enables

The backend can serve as an explicitly provided native baseline for controlled cross-modal **controller** transfer. It does not establish neural audio primitive acquisition. Carrier binding, the PCM device, sine evaluation through linked libm, and the repaired phase operand remain externally supplied or native computation. A successful controller must still select codewords, maintain differential state, choose argument registers, update time, and finish correctly.

The supplied function and libm are compiled into the same guest WebAssembly program as the controller. The host PCM device still only copies samples; no host oscillator or media-generation callback is added. Here “native repair” describes conventional search outside the neural policy, rather than a new privileged execution device.

The next registered comparison should freeze the visual-trained adapter, supply the common API equally to base and adapted models, and pair new codebooks/messages across audio and visuals. Independent media decoding must remain unchanged. Completion needs a separate observation: audio finish emits no samples, whereas visual finish produces a required final frame. Trusted backend instrumentation may observe the finish call, with its source changes disclosed and raw media preserved. Results under this supplied API must remain separate from raw-output retention failures.
