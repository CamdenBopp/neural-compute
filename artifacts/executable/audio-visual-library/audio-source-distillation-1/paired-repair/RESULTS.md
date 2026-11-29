# Can a measured signal discrepancy help the model repair its own controller?

Both arms saw the same failed program, checkpoint, development message, original request and ordinary verifier error. The trace arm also received the location, expected signal and measured signal of the first differing segment. Each generated one greedy repair. Two previously failed visual proposals had no failed development recording and were excluded before repair.

| Training seed | Eligible parents | Ordinary error | Error plus location and measurement |
|---|---:|---:|---:|
| audio-7101 | 7 | 2 | 2 |
| audio-7102 | 5 | 1 | 1 |

Of 12 paired parents, 1 were repaired in both arms, 2 only with the ordinary error, 2 only with the added trace, and 7 in neither. The parents span 7 distinct modality/codebook pairs. The same codebook can recur across training seeds.

| Five fresh messages per parent | Fewer segment edits | Equal | More | Distance unavailable on at least one message |
|---|---:|---:|---:|---:|
| generic | 6 | 4 | 0 | 2 |
| trace | 3 | 4 | 3 | 2 |

Distances compare a repair with its own parent on the same five new messages. Incomplete observations remain in the denominator. A strict pass requires the whole original development and sealed cohort. All generated repairs have recorded prompts and sampled tokens. The ordinary feedback can already contain numerical measurements. Neither arm measures the benefit over another attempt without feedback.

[Every strict result, token count and distance comparison](audited-comparison.json) · [All per-message changes](fresh-distance-comparison.json) · [Controlled audio waveform replay](audio-boundary-replay/RESULTS.md) · [Protocol](PROTOCOL.md)
