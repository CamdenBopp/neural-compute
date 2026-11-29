# Twelve audio controllers recompiled for a visual display

All twelve original C controllers compiled with the archived visual renderer. Their source files matched the original hashes. The test changed only the renderer and output modality. Each controller received the same message, codebook and durations it had received during audio evaluation.

| Original audio outcome | Visual pass | Visual fail |
|---|---:|---:|
| Pass | 110 | 0 |
| Fail | 0 | 4 |

Ten controllers each passed eleven messages in both media. The two failed controllers each failed both development messages in both media. Across the 110 passing pairs, independent examination of PCM samples and framebuffer events recovered 5,608 matching pulses. Their selectors, raw bits, symbol boundaries and start and end times matched exactly within the decoder's resolution.

This establishes executable reuse for a shared pulse interface. The experimenter chose the controller, preserved its original codebook and linked it to the visual renderer. A separate neural test asks the model to write a visual controller for a new codebook without access to this source.

[Every message and timing comparison](results.json) · [Protocol](PROTOCOL.md)
