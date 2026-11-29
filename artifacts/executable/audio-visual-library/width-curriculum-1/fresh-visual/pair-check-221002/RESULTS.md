# One fresh visual gain after audio controller training

The frozen base failed visual task 221002. Each fixed-width audio-trained adapter produced the same successful C source byte for byte without a reference example. All three were asked for the same fresh codebook with four bits per symbol. Both trained proposals passed the original six messages.

Test each ordered pair of input symbols once from initial state zero and once after a one-symbol prefix that sets the incoming state to one. This yields 32 distinct messages, one overlapping the original six. On the 31 new messages the base passed 7, while both trained programs passed 31. On the full 32, the counts were 8, 32 and 32. These are repeated inputs to one task, and the two training seeds converged on the same source. This selected case demonstrates a real behavioral difference. Aggregate transfer requires all reserved codebooks, including the variable-width ones.

[Every rendered message and verdict](results.json) · [First-seed fresh cohort](../fixed-7101/results.json)
