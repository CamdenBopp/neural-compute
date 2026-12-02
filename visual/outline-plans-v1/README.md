# A 48-byte plan for a learned patch renderer

Three local MLX generators draw a 48×48 RGB sample using a dictionary of 256 learned 4×4 tiles. All receive the same fixed-length reference budget. The color baseline spends 384 bits on sixteen RGB colors. The other models spend 240 bits on the same grid at lower color precision, plus one bit for each of 144 patch positions. The extra bit signals a strong brightness gradient or whether the patch is brighter than its coarse cell. The image supplies the plan during evaluation.

| Guidance | Pooled PSNR (dB) | Edge alignment |
|---|---:|---:|
| Color only | 13.19 | 0.098 |
| Color plus outline | 13.39 | 0.262 |
| Same checkpoint, shuffled outline | 13.10 | 0.073 |
| Color plus light/dark | 14.86 | 0.210 |
| Bicubic resize of the color-only plan | 16.38 | 0.197 |

Each model saw 327,293 photos and received 3,837 updates. Evaluation used the same 3,329 held-out photos, one training seed and matched sampling seeds. Edge alignment is mean per-photo correlation of luminance-gradient magnitudes at 24×24. Texture contributes to this score. The experiment tests how well a generator uses a supplied plan; autonomous planning and semantic recognition remain open questions. [Scores and paired bootstrap intervals](results.json) · [Protocol](protocol.json)

![Three flower references, supplied edge maps and sampled outputs](flowers.png)

Gallery columns show cropped and resized TensorFlow Flowers photographs and derived renderings. From left to right, the photographers are [MelisaTG](https://www.flickr.com/photos/melisatg/14064731501/), [Christoph Zurbuchen](https://www.flickr.com/photos/31748439@N06/3731075939/), and [Rachel Samanyi](https://www.flickr.com/photos/sarairachel/6934951920/). The originals are licensed under [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/).

## Run a checkpoint

From the tagged GitHub checkout on an Apple Silicon Mac, install MLX, NumPy, Pillow, and the Hugging Face CLI. Download the release files and supply your own reference image.

```sh
hf download cebopp1/neural-compute --revision visual-outline-v1 --include 'visual/outline-plans-v1/*' --local-dir weights
python visual/outline-plans-v1/render.py input.jpg sample.png --arm outline --weights weights/visual/outline-plans-v1
```

The other arm names are `color` and `lightdark`. The sampled PNG is 48×48. The exported weights are standalone patch generators. [Source and replay script](https://github.com/CamdenBopp/neural-compute/tree/visual-outline-v1/visual/outline-plans-v1) · [Model files](https://huggingface.co/cebopp1/neural-compute/tree/visual-outline-v1/visual/outline-plans-v1)

## Reproduce training

Create `artifacts/photo-renderer/data/`. Download the train, valid and test HDF5 files and their matching split TSVs from the [Open Images 180px subset](https://huggingface.co/datasets/duchema/open-images-100k-180x180); name them `train.hdf5`, `train.tsv` and equivalently for the other splits. Add the [TensorFlow Flowers archive](https://storage.googleapis.com/download.tensorflow.org/example_images/flower_photos.tgz) as `flowers.tgz` and the [EuroSAT RGB zip](https://zenodo.org/records/7711810) as `eurosat.zip`. Install h5py for HDF5 preparation. The split is based on the hash of the resized photo, with source-ID and exact-pixel deduplication. Similar photos can still cross the split.

```sh
python -m media_library.prepare_photos train valid test flowers eurosat
python -m media_library.patch_vocab
python -m media_library.outline_patches
```
