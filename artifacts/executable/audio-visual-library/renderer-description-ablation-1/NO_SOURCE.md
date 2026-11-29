# Visual programs generated without a reference example

Both seeds finished the eight reserved visual requests. Training targets, assistant-token counts and evaluation prompts matched between training conditions. The changed training input replaced the explicit PCM paragraph with a generic renderer description. Each accepted program passed two development and four sealed messages.

| Audio training seed | Explicit audio description | Generic description |
|---|---:|---:|
| 7101 | 2/8 | 1/8 |
| 7102 | 2/8 | 2/8 |

Every accepted task used fixed-length codewords. Seed 7101 lost task 112015. Seed 7102 retained the same two accepted tasks. Three of its eight response token sequences stayed identical when the training description changed. On task 113001 its generic-description response repeated comments about the final pause, exhausted its 3,600-token allowance and failed to supply a complete program. The full-description version compiled and failed verification on that same task. The underlying failure can change even when the pass count stays equal.

The eight tasks were paired across training seeds. These results provide no consistent evidence that describing the audio backend helps the trained model generate visual programs unaided. The source-visible comparison is evaluated separately.

[Seed 7101 verification](audio-7101-no-source-replay.json) · [Seed 7102 verification](audio-7102-no-source-replay.json) · [Single-literal timing comparison](literal-replay/RESULTS.md)

## Completed source-visible comparison

With a verified audio controller shown as an example, both seeds passed 5/8 under either training description. Within each seed the same five tasks passed under both descriptions, including three of the four variable-width tasks. The frozen model also passed 5/8 with an example. This supports investigating what the example provides about handling boundaries. It provides no aggregate visual benefit attributable to the training description. [Full paired audit](comparison.json)
