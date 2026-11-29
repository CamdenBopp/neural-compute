# One missing 17 ms gap

On visual task 112015, both adapters trained with the full audio-renderer description produced an accepted controller. Removing the description produced different outcomes across the two training seeds. Seed 7101 emitted a zero gap after the third pulse of symbol A. The compiler's interface check rejected that call. Replacing that literal with the specified 17 ms made the diagnostic copy pass both development messages and all four sealed messages. Its output frames, frame manifests and completion text matched the original full-description run byte for byte.

Seed 7102, trained with the same shortened prompts, generated the 17 ms value without intervention and passed all six messages. Its outputs matched the manually corrected first seed on every message (626 files across six executions). The effect on this task therefore depends on the training seed. Manual corrections earn no model credit.

[First-seed replay](results.json) · [Second-seed file comparison](second-seed.json) · [Experimental protocol](../PROTOCOL.md)
