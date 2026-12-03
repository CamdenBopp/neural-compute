# From byte recovery to verified audio envelopes

Can a callable routine acquired from image lessons control a new audio signal? In three synthetic curricula, the image-derived library solved 72 of 72 held-out gain-envelope tasks on two carriers each. The same frozen predictor with primitive instructions alone or an unrelated routine solved 5 of 72 under the same search budget. The gains apply to bounded program search. The experiment supplies the carrier generator, gain projection, and shared byte representation.

[Results, acoustic verifier and audio examples](artifacts/acoustic-transfer/RESULTS.md) · [Original byte experiment](artifacts/invented-routines/RESULTS.md)

## False starts and what they changed

| Attempt | What happened | What we changed |
|---|---|---|
| First training run | An MLX array indexing error stopped the run before training completed. The attempt produced the protocol and two input fixtures. It has no scores. | Fixed the device-array indexing and reran separately. [Aborted run protocol](artifacts/invented-routines/discovery-_64zryla/protocol.json) · [Completed run](artifacts/invented-routines/discovery-6tasgzyb/summary.json) |
| Treating exact byte recovery as successful audio transfer | The verifier compared each sample with the target byte function evaluated on that sample. It correctly detected byte-level agreement, but the target itself distorted the sound. In listening, the source resembled a waving tone and the transformed clip resembled a car motor. Energy around the original three partials fell from 99.99% to 2.44% in that example. The other two published transformations retained 4.73% and 6.94%. | Kept the exact recovery result as a program-search benchmark. Gave the new test a target sound and verified the rendered PCM. [Source](artifacts/invented-routines/discovery-6tasgzyb/audio-input.wav) · [Distorted result](artifacts/invented-routines/discovery-6tasgzyb/audio-reuse-1729.wav) · [Spectral audit](artifacts/invented-routines/RESULTS.md#acoustic-audit) |
| Fine-tuning to internalize the image routines | The fine-tuned model reproduced 108 of 108 image lessons without search and solved 0 of 72 held-out audio tasks without search. Adding primitive search raised it to 5 of 72, the same as the original predictor and the unrelated-program fine-tune. | Reported callable library reuse separately from weight-level generalization. [Recall audit](artifacts/invented-routines/discovery-6tasgzyb/specificity-summary.json) · [Fine-tuned search](artifacts/invented-routines/discovery-6tasgzyb/guidance.json) |
| Interpreting the fixed-budget result as a capability gap | At a larger search budget, primitive search solved all 72 recurring byte tasks. The acquired routine gave no benefit on unrelated tasks and lowered recovery from 50 to 44 at the intermediate budget of 5,000 candidate extensions. | Reported a search-efficiency advantage tied to reuse of the specific recurring computation. [Budget and specificity audit](artifacts/invented-routines/discovery-6tasgzyb/specificity-summary.json) |

## Acoustic acceptance

The program predicts a smooth gain envelope and the renderer applies it to an independently selected sine carrier. A separate verifier recovers the envelope from the waveform and checks carrier pitch, dominant modulation frequency, envelope error, modulation depth, unexpected spectral energy, and clipping. It accepted 144 of 144 references and rejected 1,008 of 1,008 deliberate failures before the transfer arms were scored. The controls included wrong pitch, wrong modulation rate, reduced depth, reversed envelopes, an added harmonic, clipping, and silence.

Every available candidate passed the acoustic checks in this run. The 67 failures in each control arm came from exhausting search before returning a program. The experiment used one-second synthetic tones with whole cycles. It leaves transfer to natural audio and learning the shared representation open. [Per-task results and protocol](artifacts/acoustic-transfer/RESULTS.md)

## Reproduce on Apple Silicon

Run from this release directory. Archived scores, checkpoints, negative controls and listening clips are bundled here. The protocol in the archive uses a portable path to refer to the saved byte experiment.

```sh
shasum -a 256 -c SHA256SUMS
python3 -m venv .venv
.venv/bin/pip install mlx==0.32.4 numpy==2.5.5 pillow==13.0.0
.venv/bin/python -m media_library.invent_routines_audio_audit artifacts/invented-routines/discovery-6tasgzyb
.venv/bin/python -m media_library.acoustic_transfer artifacts/invented-routines/discovery-6tasgzyb
```
