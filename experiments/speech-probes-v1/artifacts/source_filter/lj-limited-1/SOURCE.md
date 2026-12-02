# Human speech reference

The 27 recordings in this experiment come from LJ Speech 1.1. Linda Johnson read the original LibriVox material, and Keith Ito aligned and annotated the excerpts. The publisher identifies the recordings, texts and annotations as public domain in the United States. [Dataset, credits and license](https://keithito.com/LJ-Speech-Dataset/)

The manifest gives the archive ID, text and split for each recording. Training uses 24 clips. Three reserved human clips are used only for evaluation. The training texts were selected to cover the words of the reserved sentences, and some training and test phrases are closely related. Each comparison WAV plays the original human recording, the DECtalk-based model after vocabulary expansion, and the human-adapted model, in that order. The listening files use the same sample rate and matched average levels.
