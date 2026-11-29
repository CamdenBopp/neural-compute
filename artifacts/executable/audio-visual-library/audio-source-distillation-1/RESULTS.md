# Audio programs generated with a verified source example

The frozen model qualified 10/12 new programs, with 6/8 training slots and 4/4 validation slots. Each qualified controller passed two development messages, four sealed messages and five additional audio checks. Each task used a new codebook. The original source supplied a complete four-bit encoding algorithm and pulse scheduling pattern.

The unchanged reference compiled on 12/12 tasks and passed 0/24 development messages. Copying it verbatim did not solve any task. Among the 10 qualified model outputs, 10 had the same ordered C tokens originating in the source file after ignoring literal values, whitespace, and comments (0 tokenization errors). This comparison retains identifiers and operators and excludes included header contents. A mismatch can arise from a variable rename alone. It does not identify a new algorithm.

The archived per-trial metrics inherited the unaided runner's empty context-source field. The recorded messages, acquisition plan, source hash and assisted corpus manifest identify the reference that was actually supplied. Interpret these as source-assisted programs.

[Independent replay](audit.json) · [Verbatim control](verbatim-control/results.json) · [Per-program token comparisons](source-structure.json) · [Protocol](PROTOCOL.md)

## What changing only constants could accomplish

A mechanical substitution copied the four codewords and three timings from each new specification into the visible example, preserving all control flow and state updates. All 12 controllers passed all 132 audio-message checks. This gives an exact explanation of why the supplied template was sufficient for this four-bit cohort. The two failing model proposals stored the raw bit as state instead of the bit they had just emitted. Restoring that single state-update rule in diagnostic copies made both pass all six development and sealed messages. These hand-edited copies were excluded from training.

[Literal-substitution control](literal-control/results.json) · [State-update intervention](state-update-control/results.json)
