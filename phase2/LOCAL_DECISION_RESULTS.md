# Which operation, and which inputs?

Choosing the next instruction accounts for most local errors on the held-out combinations. Even after restoring every correct partial register and showing the exact desired next values, the frozen controllers chose the reference instruction and operands on only 292 of 1,044 final steps. Supplying the operation to the same input selectors raised this to 899. Final and next goals coincide at this position, and the observation history always uses the fixed final goal. A changing goal during earlier observations cannot explain this particular failure.

| Position, with correct next goal | Decisions | Correct operation | Correct operation and inputs | Correct inputs given operation | Training-frequency input guess given operation |
|---|---:|---:|---:|---:|---:|
| First | 1,044 | 652 (62%) | 632 (61%) | 1,018 (98%) | 42/58 (72%) |
| Interior | 936 | 390 (42%) | 362 (39%) | 844 (90%) | 38/52 (73%) |
| Last | 1,044 | 329 (32%) | 292 (28%) | 899 (86%) | 42/58 (72%) |

At the final position, 715 decisions missed the reference operation, including 265 UNDO and 15 STOP choices. Only 37 chose the reference operation and then missed its inputs. For every position and arm, exact instruction-and-operand agreement coincided with numerical agreement on 512 independent queries. These are local decisions on the reference prefix, so the counts cannot establish which unrepaired episode failures a new training objective would eliminate.

The same 58 tasks recur at 18 checkpoints. Intermediate hints improved interior joint agreement from 106/936 with the final goal to 362/936, compared with 258/936 when hint values were shuffled across examples. Shuffling preserves the value distribution and can still reveal the type of operation. The post-hoc frequency comparison predicts a canonical input tuple from the operation and depth using only training targets, ignoring all numerical values. Its score is reported once per task because the predictor is identical across checkpoints. High input accuracy partly reflects predictable register layouts.

An informative training comparison would keep the existing operators and data split, and train operation selection directly on the numerical effects of candidate operations. Compare against ordinary imitation and a fixed enumerator that tries the legal operations and inputs. Match the native execution budget and report autonomous query success on entire programs. Any assisted local score should remain a diagnostic.

The protocol fixes the reference prefixes, numerical interventions and hidden-state history. Replay checked all 9,072 local decisions and their forced-operation counterparts, reproduced the previous first actions, and verified exact equality of final and next variants on the last instruction. No checkpoints changed. [Protocol](../artifacts/phase2/subgoal_probe/local-1/PROTOCOL.md) · [Replay totals](../artifacts/phase2/subgoal_probe/local-1/audit.json) · [Frequency control](../artifacts/phase2/subgoal_probe/local-1/operand-frequency.json).
