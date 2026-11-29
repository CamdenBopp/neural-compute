# The fresh gain depended on carrying one bit across symbols

Task 221002 uses the previous encoded bit to determine the color of the next flash. The frozen base correctly emitted the four bits of each isolated symbol, then assigned zero to its state. Both trained adapters produced the same C program and preserved the state across symbols. Swapping just the four end-of-symbol assignments between diagnostic copies reversed the output on all 37 distinct messages (the six original messages plus 31 fresh probes).

| Diagnostic program | Strict passes | Output matching the opposite unmodified program |
|---|---:|---:|
| Original base with carry preserved | 37/37 | 37/37 |
| Trained program with carry reset | 9/37 | 37/37 |

The output comparison includes every PNG, the frame manifest, and the completion text. A simple prediction from the code classified all 37 outcomes for the reset program. A or B flips the state, so a message fails if either letter appears before the final position. C and D leave an initial zero unchanged. This pinpoints the behavioral difference in the generated controllers. The computation itself executes in the linked Wasm program.

The six audio training codebooks include one in which all four words end in zero, just like the visual test. None has the same complete codebook or the same full timing triple as this visual task. The positive case is consistent with applying a practiced state update to a new specification. The mechanism inside the trained network and transfer to other computational operations remain open.

[All executions](results.json) · [Source-swapping script](run.py)
