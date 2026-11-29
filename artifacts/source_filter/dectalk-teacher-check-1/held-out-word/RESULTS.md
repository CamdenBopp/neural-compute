# A held-out word assembled from two other words

[Hear “tie” built from “tea” and “shy”](tie/shy/mix/audio.wav) · [Hear its “tea” donor control](tie/shy/src/audio.wav) · [Hear its “shy” donor control](tie/shy/end/audio.wav)

For each target, the synthesizer fitted two DECtalk recordings: one containing the desired starting consonant and a different word containing the desired vowel. A fixed rule took four time bins of filter, excitation and amplitude parameters from the first donor and eight from the second. The WebAssembly program synthesized a fresh waveform from these parameters. The fitting inputs for each program excluded its target word.

The test covered four targets (sigh, shy, fie and tie), three different vowel donors per target, and two held-out DECtalk speaking rates. Each query was scored against all eight reference words.

| Synthesized output | Exact intended word | Intended consonant | Intended vowel | Mean spectral error to target (dB) |
|---|---:|---:|---:|---:|
| Combined parameters | 24/24 | 24/24 | 24/24 | 6.13 |
| Entire consonant donor | 0/24 | 24/24 | 0/24 | 8.85 |
| Entire vowel donor | 0/24 | 0/24 | 24/24 | 8.41 |

All twelve combined waveforms had the intended word as their nearest acoustic template at both reference rates. Their two controls consistently matched their own donor words. Each donor control reproduced the same samples across alternate pairings. All four “ee” controls also matched their previously fitted waveforms byte for byte.

The donor choice and four-bin split were supplied by the experimenter. This demonstrates reuse of fitted acoustic parameters for four consonant–vowel combinations from one teacher, under an eight-word closed-set acoustic test. Human intelligibility, other syllable structures, unseen speakers and autonomous selection of components remain unmeasured.

[Prespecified comparison](PROTOCOL.md) · [Every distance](results.json) · [Source and control audit](audit.py)
