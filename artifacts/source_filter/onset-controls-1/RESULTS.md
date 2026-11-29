# Four consonant-to-vowel transitions

A hand-written WebAssembly synthesizer rendered four 375 ms words using acoustic measurements from the macOS Samantha voice at rate 150. Each word was scored against recordings at two held-out rates, 110 and 190. The classifier chose the nearest word template by spectral distance. Both comparisons for a word use the same generated WAV.

| Filter | Pulse/noise mixture | Correct template out of 8 | Mean error in target bands (dB) |
|---|---|---:|---:|
| Fixed | Fixed | 3 | 15.01 |
| Fixed | Moving | 3 | 15.42 |
| Moving | Fixed | 7 | 7.58 |
| Moving | Moving | 7 | 8.15 |

Changing the filter over each word improved spectral matching. Varying the pulse/noise mixture supplied no additional matches. Both moving-filter controls missed “tea” at rate 110. The teacher recordings themselves could be matched 8/8 using time-averaged spectra alone, so this readout gives limited evidence about the precision of consonant timing. Human intelligibility and generalization to new words remain unmeasured. Re-execution reproduced all 16 WAVs.

[Listen to “see” with a fixed filter](executable/see/00/audio.wav) · [Hear the same word with a moving filter](executable/see/10/audio.wav) · [Hear “she”](executable/she/10/audio.wav) · [Audit](executable/audit.json)
