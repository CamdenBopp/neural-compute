# Does training diversity help on audio, on display, or on both?

Run all four trained checkpoints on the exact audio counterparts of the eight visual requests. Use the existing frozen audio baseline. Keep the messages, codebook, controller interface, greedy generation budget and six-message acceptance gate fixed. Use the already calibrated audio backend. Compare repeated versus diverse training on each codebook within each training seed. Report audio-only, visual-only, both and neither. Measure the change in audio accuracy separately from the change in visual accuracy. These tests measure sensitivity to the output request after audio training. They do not estimate the effect of reversing the training modality.

This extension was registered after the repeated-7101 training run and after its visual evaluation started. The diverse checkpoints had yet to be trained. No checkpoint or test is chosen based on which visual tasks it passes.
