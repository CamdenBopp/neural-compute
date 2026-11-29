# How far the keypad tones generalize

The frozen base produced one program that passed the original six DTMF requests. Seed 7101 produced two, and seed 7102 produced zero. Each accepted program received seventeen fresh messages. One scans all 16 keys. Sixteen others collectively cover every ordered pair of keys, including repeats. We reloaded the WAV and checked the float PCM separately.

| Accepted program | Messages passing both checks |
|---|---:|
| Base, with oscillator source shown | 17/17 |
| Seed 7101, no source shown | 17/17 |
| Seed 7101, with oscillator source shown | 0/17 |

The failed source-assisted program had passed the original four-character messages. On the full keypad scan, it emitted the first four characters and stopped. The finite original pass remains in the retention scores. The extended results are appended to the relevant library entries. This finding limits the interpretation of that apparent gain.

[Listen to all sixteen keys from the unaided model-generated program](audio-7101/dtmf-0/keypad/audio.wav) · [Independent WAV decoding](audio-7101/dtmf-0/keypad/coverage.json) · [Failed keypad scan](audio-7101/dtmf-reference-1/keypad/coverage.json)
