# Staged trial-metadata correction

The correction was applied after all word-length trials and their identity/score checks completed. The applied candidate is `staged-2`; `staged-1` remains preserved with a supersession note.

The shared harness previously labeled any provided system/user prompt as a repair. The staged correction separates `prompt_source` from initialization: a parent trial or literal-edit action establishes repair; assistant history without that provenance is labeled contextual rather than assumed to be a fresh proposal or a repair. It also permits an explicit optional `evaluation_policy_id` instead of treating a generic profile string as complete custom-decoder provenance.

Four isolated tests passed against the staged source copy. They exercise fresh/provided/contextual/repair/edit cases, reject invalid metadata before fake sampling, compare the complete AST after removing the intended metadata changes, and ensure the applier refuses an unfinished study without writing source. Fake failed proposals perform no actual compilation, execution, model loading, training or library publication.

The applier requires the registered study and its complete-cohort comparison to finish, all related processes to exit, matching old/new source hashes, a matching test receipt and an exact original-harness copy in the historical source archive. It does not alter old metrics. After application, the 106-test regression suite and four metadata tests passed. Historical data remain unchanged.
