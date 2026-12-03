# Audio transfer with a specified acoustic target

Programs acquired from image lessons helped recover held-out gain envelopes under the same search limits. With the image-derived library, 72 of 72 tasks passed on both carriers. With primitive instructions alone or an unrelated callable routine, 5 of 72 tasks passed. The other 67 in each control exhausted search without returning a program. All programs that reached rendering passed the verifier.

| Search condition | Tasks passed on both carriers | Audio clips passed |
|---|---:|---:|
| Primitive instructions | 5/72 | 10/144 |
| Unrelated callable routine | 5/72 | 10/144 |
| Image-derived library | 72/72 | 144/144 |

Programs called the image-derived routine on 68 of the 72 successful tasks. Each arm used the same frozen predictor and limits of 1,100 candidate extensions and 1,300 primitive evaluations per task.

## What the test measures

The preceding byte experiment allowed arbitrary transformations of raw PCM. That verifier could pass a clip that sounded like a motor where the source sounded like a waving tone. This experiment gives the program control of a gain envelope. A fixed renderer keeps the first eight envelope harmonics, normalizes their gain, and applies the envelope to a sine carrier. The program never receives the carrier samples. It receives 32 desired gain keyframes and predicts the rest of the envelope through an executable routine. The calibration values are absent from the emitted audio.

The test uses the same three saved image curricula and 72 held-out functions as the byte experiment. Each task draws one low and one higher carrier frequency and separately sampled envelope repetition rates. A separate Fourier synthesis path computes the acoustic reference from the task's complete desired gain curve. The audio verifier scores the resulting PCM without access to the candidate instructions. Candidate and reference share the specified projection from byte values to a smooth envelope.

## Verifier checks and controls

The verifier requires the correct carrier frequency and dominant modulation frequency. It also requires root-mean-square envelope error at most 0.01 gain units, modulation depth error at most 0.005 gain units, out-of-band energy at most 0.01% of total power, and no saturated samples. Modulation depth is the standard deviation of the recovered envelope. Out-of-band energy excludes the specified carrier and its expected sidebands.

Before scoring any transfer runs, the verifier accepted all 144 reference clips and rejected all 1,008 planted failures. The failure controls used wrong pitch, wrong modulation rate, reduced modulation depth, a reversed gain curve, added third harmonic, clipping, and silence. On the 144 passing library renders, the worst envelope error was about 0.0000021 gain units and the largest unexpected energy fraction was about 0.000000042%. The three saved library examples are sample-identical to their reference WAVs.

The evidence covers controlled synthetic amplitude modulation on one-second, whole-cycle tones. The shared gain representation and the audio renderer are explicit software. The image curriculum supplies the reusable computation that shapes the gain. It supplies no model of a carrier, a recording environment, speech, or timbre. The search improvement is consistent with the earlier byte benchmark. The added evidence is that the resulting envelopes satisfy an acoustic specification tested against concrete negative examples.

## Listen and reproduce

The first example uses a 280 Hz carrier and an 8 Hz gain envelope. [Unmodulated carrier](gain-5jbg7q15/carrier-1729.wav) · [Reference](gain-5jbg7q15/reference-1729.wav) · [Generated](gain-5jbg7q15/generated-1729.wav)

[Protocol](gain-5jbg7q15/protocol.json) · [Metrics](gain-5jbg7q15/summary.json) · [Per-task outcomes](gain-5jbg7q15/results.json) · [Verifier controls](gain-5jbg7q15/controls.json)

```sh
.venv/bin/python -m media_library.acoustic_transfer artifacts/invented-routines/discovery-6tasgzyb
```
