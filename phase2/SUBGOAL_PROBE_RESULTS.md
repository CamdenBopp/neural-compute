# Giving a frozen controller the next numerical goal

All 18 checkpoints improved at the first step when shown the correct intermediate values. Across the same 58 held-out compositions per checkpoint, first-step agreement rose from 268/1,044 with the final goal to 632/1,044 with intermediate goals. Shuffling the intermediate values among support examples gave 237/1,044. A success means the first selected computation or returned register matches the reference intermediate on 512 independent numerical queries. Other valid decompositions can miss this diagnostic.

| Training contexts | Controller | First with final goal | First with oracle | First with shuffled oracle | Entire task with oracle |
|---|---|---:|---:|---:|---:|
| Clean | Recurrent | 46 | 98 | 38 | 0 |
| Clean | State only | 42 | 97 | 40 | 0 |
| Random errors | Recurrent | 53 | 91 | 36 | 0 |
| Random errors | State only | 35 | 114 | 39 | 0 |
| Own proposals and expert | Recurrent | 49 | 121 | 45 | 2 |
| Own proposals and expert | State only | 43 | 111 | 39 | 0 |

Each row covers three seeds and 174 task presentations. All final-goal and shuffled runs scored zero on entire tasks. Both oracle successes occurred at seed 101 with the same first two operations, multiplying the two inputs and applying sine. One task applied sine again. Since these two cases share a prefix and checkpoint, they give little evidence for general execution of a supplied decomposition.

The intervention replaces the numerical goal before every decision. It supplies timing and uses the reference instruction count to read the last register unless the controller stops earlier. A learned planner would have to generate those hints. Across the 632 oracle runs with a successful first step, the next decision was UNDO 119 times. The remaining 513 chose an arithmetic operation. All 632 reached a second decision. This supports investigating later operation and register selection, including how the controller responds when its desired output changes mid-trajectory, a condition it never experienced during training. The shuffle is also an out-of-distribution input. Repeated tasks across conditions support paired descriptive comparisons.

A follow-up can isolate the local decision by restoring the correct partial registers before each step, comparing the final and next goals on identical states, and scoring operation choice separately from operand choice. Supplying reference operands in a diagnostic measures how much of the remaining error the operation selector can explain. Keep unassisted execution as the endpoint.

All 3,132 trajectories passed independent numerical replay. The final-goal paths also match the corresponding archived greedy actions over their observed lengths. The checkpoints were frozen. [Protocol](../artifacts/phase2/subgoal_probe/frozen-1/PROTOCOL.md) · [Per-checkpoint counts](../artifacts/phase2/subgoal_probe/frozen-1/audit.json) · [Replay code](../artifacts/phase2/subgoal_probe/frozen-1/audit.py).
