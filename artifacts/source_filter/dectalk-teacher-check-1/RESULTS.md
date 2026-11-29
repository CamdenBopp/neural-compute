# DECtalk as a second speech reference

The local DECtalk CLI at `~/dectalk-c/dist/say` rendered “See. She. Fee. Tea.” at rate 150. The WAV has 42,032 mono 16-bit samples at 11,025 Hz. A second render produced identical non-silent PCM. [Listen](reference.wav)

The four Samantha-derived word synthesizers were frozen before this check. To compare speakers, DECtalk rendered each word separately at rates 110 and 190. Audio went through the same 11,025 Hz bandwidth and 16 kHz analysis pipeline before computing the existing 12-bin temporal, 16-band spectral distance. Each word was scored against four DECtalk templates at each rate.

| Query | Correct nearest word out of 8 | Mean own-word error (dB) |
|---|---:|---:|
| Static filter, static excitation mix | 0 | 12.66 |
| Static filter, varying mix | 2 | 13.35 |
| Varying filter, static mix | 1 | 10.58 |
| Varying filter, varying mix | 1 | 11.12 |
| Original Samantha recording | 1 | 10.76 |

DECtalk matched its own words across rates in all eight comparisons. Across voices even the Samantha recordings matched just once. This acoustic distance is sensitive to voice differences and gives little basis for judging cross-voice intelligibility. The two rate comparisons reuse each of four queries. DECtalk supplied evaluation audio only. The synthesizer parameters, training corpus and model checkpoints predate this comparison.

[All comparisons](results.json) · [Within-voice control](within-teacher.json) · [Reproduction script](compare.py)

## Teacher provenance

The two local checkouts at `~/dectalk/DECtalk` and `~/dectalk-c` both point to the same upstream and reported HEAD `a0dee481c3f81c781065133f72d5adef32d17c9d`. The recorded teacher command used `~/dectalk-c/dist/say` with WAV output. Its observed SHA-256 is `5193f8f7adf3e2bb6c43d731182d4cba6bee1e63e78a000859a258846442f9ff`. This identifies the local executable separately from the checkout revision. [Upstream at the local revision](https://github.com/dectalk/dectalk/tree/a0dee481c3f81c781065133f72d5adef32d17c9d)
