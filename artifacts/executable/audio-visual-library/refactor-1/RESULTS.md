# Source organization and visual reuse

The frozen model was asked to reorganize a previously verified audio program. Its new source moved codewords and timings into named settings but still contained 16 separate pulse calls. A mechanical control named the three timings. A supplemental experimenter-written example used one data-driven pulse loop. Each alternative reproduced the PCM bytes of the original on its six archived acceptance messages. The visual test required new words of lengths three through five and new timing values.

| Source shown | Previously failed targets (62000, 62001) | Fresh targets (72000, 72001) |
|---|---|---|
| original | fail, fail | pass, pass |
| timing | fail, fail | fail, fail |
| refactor | fail, fail | pass, fail |
| explicit-loop | pass, fail | fail, pass |

Each pass required two development and four sealed visual messages. Across accepted programs in the original three arms, 12/12 additional matched messages passed. The two original-source failures were reused after verifying exact prompt identity. Only the final two targets were fresh. The old programs failed when the expected symbol gaps changed from 83 ms; both fresh tasks retained that symbol gap and changed other settings. These cohorts also differ in codewords. They cannot isolate a timing-specific cause.

A separate native control copied the four requested codewords and three durations into the explicit loop and passed all eight development messages. This checks that the supplied loop can express all four targets. It provides no model credit.

All arms use the same frozen weights, supplied pulse renderer and greedy generation budget. Example size, representation and code structure differ. The model received an explicit request to refactor; the one-loop template was written by the experimenter after inspecting the model’s refactored source. Neither the template nor the strategy can be credited to autonomous abstraction discovery.

[Protocol](PROTOCOL.md) · [Source checks](source-gate.json) · [Primary generation and replay](audit.json) · [Loop supplement](explicit-loop/results.json) · [Native binding control](explicit-loop/native-binding.json)
