# One executable, five vowel filters and four excitation settings

The C program contains fifty fitted coefficients derived from the stock macOS voice, ten per vowel. A runtime request selects an impulse train at 120, 180 or 240 Hz, or seeded noise. The same filters process every excitation. The program writes PCM through the generic Wasm audio device. Ordinary software supplied the fitting algorithm, program and routing. The speech engine only supplied the original five recordings.

The sandbox produced four 1.90-second clips. A second implementation reproduced all twenty rendered vowel segments within 2.9 × 10⁻⁸ maximum sample error. All fifteen periodic segments had estimated pitch within 1.20 Hz of their requests. These checks verify pitch control, output and filter reuse; vowel identity and intelligibility remain unscored.

On four adjacent held-out cycles per vowel, measured log-envelope RMSE was 3.09–6.08 dB with the fitted filter, compared with 11.80–15.31 dB for a flat spectrum. Repeating the measured training-cycle spectrum was more accurate on four of five vowels (1.87–3.69 dB). The comparison shares utterance and period and does not establish generalization to new speakers, words or transitions.

[120 Hz](low/audio.wav) · [180 Hz](mid/audio.wav) · [240 Hz](high/audio.wav) · [Noise excitation](noise/audio.wav) · [Spectral fits](fits.json) · [Sample and pitch verification](verification.json)
