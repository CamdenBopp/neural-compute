# Does training on verified audio code help on the reserved visual tasks?

Six source-assisted audio controllers supplied the supervised training targets. All used four-bit codewords. Two final adapters were evaluated on the same eight new visual specifications, once with the codebook request alone and once with an earlier verified audio controller visible. Each accepted proposal passed two development and four sealed messages.

| Visual condition | Base | Audio seed 7101 | Audio seed 7102 |
|---|---:|---:|---:|
| No source, all widths | 2/8 | 2/8 | 2/8 |
| No source, four bits | 2/4 | 2/4 | 2/4 |
| No source, variable width | 0/4 | 0/4 | 0/4 |
| Source visible, all widths | 5/8 | 5/8 | 5/8 |
| Source visible, four bits | 2/4 | 2/4 | 2/4 |
| Source visible, variable width | 3/4 | 3/4 | 3/4 |

| Paired changes from base | Gained tasks | Lost tasks |
|---|---|---|
| audio-7101, none | 112000 | 112016 |
| audio-7101, source | 112016 | 112000 |
| audio-7102, none | 112000 | 112016 |
| audio-7102, source | 112016 | 112000 |

Without a source, both seeds gained the same fixed-width task and lost the same fixed-width task. Neither solved a variable-width task. The eight paired requests were reused across seeds, so these are eight distinct tasks. The model never saw PCM during supervised training. Its targets were controller source code.

On both seeds, a diagnostic copy with corrected gap arguments passed all six evaluation messages for three of four variable-width tasks, plus two fresh state-covering messages each. This isolates an error in the generated programs. Human-supplied corrections were excluded from the scores.

[Paired outcomes](paired-visual.json) · [Seed 7101 audit](audio-7101-audit.json) · [Seed 7102 audit](audio-7102-audit.json) · [Independent width-curriculum test](../../width-curriculum-1/PROTOCOL.md)
