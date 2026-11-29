# Fitting a source–filter synthesizer to DECtalk

DECtalk supplied recordings of four words at rate 150. These were used to estimate filter coefficients, amplitude envelopes and excitation mixtures. A separate WebAssembly synthesizer generated new 375 ms recordings from those numeric parameters. DECtalk audio at rates 110 and 190 served as held-out references. Each generated word was compared with all four possible words at each reference rate.

The original Samantha fitting procedure rejected the third time bin of “tea” because its filter had a pole radius of 1.000564. The failure and the original coefficients' radii are preserved. In a separate arm we contracted the poles of that one filter to a maximum radius of 0.999. The other 51 fitted filters met the original stability condition.

| Filter over the word | Pulse/noise mixture | Correct template out of 8 | Mean own-word spectral error (dB) |
|---|---|---:|---:|
| Fixed | Fixed | 2 | 10.29 |
| Fixed | Varying | 2 | 10.71 |
| Varying | Fixed | 8 | 6.44 |
| Varying | Varying | 8 | 7.24 |

Moving the resonance filter improved acoustic matching at both reference rates. The scores reuse four generated words and one teacher voice. They do not measure human intelligibility, prediction of unseen words, or learning by the code model. The synthesis program is hand-written, and the filter coefficients were fit by numerical regression.

[Listen to synthesized “she”](stabilized/she/10/audio.wav) · [DECtalk teacher “she”](../vowel-reference/DECtalk/150/she.wav) · [Synthesized “tea”](stabilized/tea/10/audio.wav) · [Unstable baseline](executable/pole-radii.json) · [All distances](stabilized/results.json)
