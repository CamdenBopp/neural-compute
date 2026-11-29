# Did the second pause change matter?

For visual protocol 222000, the audio-trained checkpoint with seed 7101 received a compiler error requiring positive durations. Its original program gave A a zero-length final pause and B a positive 29 ms final pause. With the original specification still in the prompt, the model changed both pauses to the required 109 ms. Both branches mattered for different reasons. The compiler rejected the zero in A and accepted the 29 in B.

The repaired program passed eight independently decoded messages. Reverting only the B pause produced a second valid executable. This version failed all seven messages containing B, including the two additional state-coverage probes, and passed the single message consisting of D. This isolates a behaviorally necessary model edit beyond the compiler's positivity check. These eight messages exercise one protocol. [Messages and paired verdicts](results.json) · [Controlled replay](run.py)
