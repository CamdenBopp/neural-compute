# Writing down current settings before adapting an audio routine

The frozen local model generated full C controllers for four fresh variable-width visual codebooks. In the two-stage arm, a separate call extracted current settings without seeing the audio example. Its raw response was appended verbatim after the example in the programming request. The direct arm saw the same request and source. A repetition control appended the original task’s encoding and timing sentences after the source. Each programming call had the same 3,600-token limit.

| Codebook seed | Audio symbol gap retained? | Settings note exact? | Direct | Repeated task text | Model note |
|---|---|---|---|---|---|
| 92000 | yes | yes | pass | pass | pass |
| 92001 | no | yes | pass | pass | pass |
| 92002 | no | yes | media failure | pass | media failure |
| 92009 | yes | yes | pass | pass | media failure |

| Arm | Accepted tasks | Extra message checks on accepted programs | Generated C-response tokens |
|---|---:|---:|---:|
| direct | 3/4 | 12/12 | 3066 |
| repeat | 4/4 | 16/16 | 3043 |
| note | 2/4 | 8/8 | 2939 |

The note arm also spent 313 generated tokens across four extraction calls. It received no corrections, compiler feedback or retries. Extra messages and repeated arms are paired checks, not independent task families. Every accepted program passed two development and four sealed messages using the original independent decoder and finish check. All arms used the same supplied renderer and the same externally selected audio source. No weights changed. The repetition and note arms also place current information closer to generation and consume different amounts of context. Results concern short codebooks and one frozen model.

[Prospective protocol](PROTOCOL.md) · [Task and extraction prompts](plan.json) · [Audited decisions, costs and checks](audit.json)
