# Varying the audio example’s pulse count

Four previously tested visual requests were held fixed while the audio reference used three, four or five pulses per character. The two modified sources were created mechanically from the verified original. All three audio sources passed six PCM message checks under their respective specifications. New programming calls used identical greedy settings and independent conversations. Width four reused the four original direct proposals after verifying exact prompt identity.

| Visual task | Required lengths, A–D | Emitted with 3-bit example | With 4-bit example | With 5-bit example |
|---|---|---|---|---|
| 92000 | 3, 3, 4, 5 | 3, 3, 4, 5 | 3, 3, 4, 5 | 3, 3, 4, 5 |
| 92001 | 4, 3, 5, 3 | 4, 3, 5, 3 | 4, 3, 5, 3 | 4, 3, 5, 3 |
| 92002 | 5, 4, 3, 3 | 5, 4, 3, 3 | 5, 4, 4, 4 | 5, 4, 3, 3 |
| 92009 | 5, 3, 3, 4 | 5, 3, 4, 4 | 5, 3, 3, 4 | 5, 3, 4, 4 |

Changing from three to five pulses in the source produced 0 increased output counts, 0 decreases, 16 ties and 0 unavailable comparisons. Whole-program successes out of four were 2, 3, 3 in order of increasing source width. Correct length can still accompany incorrect bit values or timing. The sixteen paired measurements share four codebooks and three conditions. These are descriptive observations rather than independent replicates.

At the prior four-bit width, all erroneous lengths had been four. The manipulated references also change bit patterns, comments, program size and generation context. Any change in an emitted length can be attributed to varying the supplied source under deterministic inference, but pulse count alone is not uniquely isolated. The original outcomes and all failing modules are retained.

[Registered comparison](PROTOCOL.md) · [Candidate programs, singleton counts and per-task outcomes](results.json) · [Independent replay audit](audit.json)
