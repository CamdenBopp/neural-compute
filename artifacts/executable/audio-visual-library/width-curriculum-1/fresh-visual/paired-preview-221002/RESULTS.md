# Watch and hear the same model-written controller

The audio-trained model wrote a visual controller for the fresh codebook 221002. For each of six messages, the generated frames, exact millisecond timestamps and completion text matched the independent table-driven visual reference. We then compiled the identical model-written C source against the corresponding audio renderer. The independent decoder accepted all six messages, and the float PCM matched the separately implemented reference controller byte for byte.

The short recording encodes BDDD. An 8×8 display emits one of two colors for each encoded bit, while the audio device emits the corresponding frequency. Both use dark/silent gaps to mark boundaries. The uncompressed WAV lasts 1.584 seconds. The MP4 enlarges the measured frames and samples them on a 10 ms playback grid. Numerical checks use the original millisecond timestamps and uncompressed PCM.

The model selected the operations and durations in its generated controller. The experimenter selected the task and relinked that controller to the audio backend. Device implementations supplied the actual pixels and PCM. This establishes portability of this program for one codebook.

[Watch and hear the flashing signal](signal.mp4) · [Listen to the exact WAV](audio/0/audio.wav) · [Audio checks](checks.json) · [Pixel checks](../fixed-7101-reference-frames.json)
