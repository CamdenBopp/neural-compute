# Speech checkpoint trained on 6,000 sentences

This closed-vocabulary research model produces mono 11,025 Hz speech from text. The continuation trained for six epochs on 6,000 distinct sentences (2,000 each for Ava, Nathan and Daniel), with interleaved examples from 24 LJ Speech recordings. The curriculum includes 15 sentence patterns and about 3 hours 56 minutes of synthetic audio. It builds on a DECtalk-derived acoustic network. [Listen to six public checkpoint outputs](samples/six-sentences.wav) · [Read the prompts](samples/texts.json)

## Run the checkpoint

Download the release directory from the existing Hugging Face model repository. These commands use the public tag and put the weights, 390-word vocabulary and renderer together.

```sh
python3 -m pip install torch numpy scipy safetensors huggingface_hub
hf download cebopp1/neural-compute --revision speech-6000-v1 --include 'speech/six-thousand/*' --local-dir release
cd release/speech/six-thousand
python3 render.py "Can you see the green gate?" gate.wav --voice Ava
```

The voice labels are LJ, Ava, Nathan and Daniel. Vocabulary and label order are in config.json. All public audio examples come from the learned weights and the deterministic magnitude-spectrum renderer. They contain no teacher playback. The model expects supported English words and works best on sentences resembling its training patterns.

## Evaluation

Whisper base.en scored the public weights-only system and a local system that also selects harmonic detail from training recordings. The public download implements the weights-only row. Acoustic comparisons in results/ include fine spectral deviation, harmonic-to-noise deviation and fast loudness fluctuations relative to the teacher.

| Evaluation set | Previous full system | New weights only | New full system |
| --- | ---: | ---: | ---: |
| Six prior listening clips, word edits / 49 words | 5 | 2 | 2 |
| Additional held-out clips, word edits / 414 words | 110 | 13 | 14 |
| Additional held-out clips, exact transcripts / 45 clips | 8 | 36 | 36 |

The 45 clips represent 15 texts spoken in three voices. Six additional prompts outside the training patterns yielded one exact transcript for the new full system and zero for its predecessor. Only the full systems were evaluated on that extra set. Recognition measures intelligibility imperfectly. Rasp remains audible in some outputs.

The public checkpoint omits the local retrieval bank and raw or directly reconstructed macOS teacher signals. The bank contains measured acoustic trajectories from teacher recordings. No Apple voice engine is bundled. [Apple software licenses](https://www.apple.com/legal/sla/) · [LJ Speech dataset](https://keithito.com/LJ-Speech-Dataset/)

[GitHub release](https://github.com/CamdenBopp/neural-compute/releases/tag/speech-6000-v1) · [Hugging Face files](https://huggingface.co/cebopp1/neural-compute/tree/speech-6000-v1/speech/six-thousand)
