# Streamed 3D surface completion

Two local runs trained one shape network on **2,305 distinct voxelized meshes** from nine collections and reserved **256** separate meshes for evaluation. In keyword-based selection, 415 training assets matched figurine, miniature, sculpture, doll, or character terms. The match count counts metadata and includes false positives. The remaining observations include household objects, printable models, scans, toys, and props.

| Source | Training meshes |
|---|---:|
| Google Scanned Objects | 323 |
| Smithsonian Open Access | 309 |
| Amazon Berkeley Objects | 292 |
| Scenario 3D Collection | 216 |
| Thingi10K | 296 |
| Objaverse 1.0 | 227 |
| Kenney | 209 |
| Quaternius | 45 |
| Google Poly Archive | 388 |

[Collection credits and license notes](CREDITS.md) · [First-run asset credits](shape-stream-wr0kgxq4/credits.jsonl) · [Supplemental asset credits](shape-stream-3vy7ie_g/credits.jsonl)

## Held-out performance

The model sees one synthetic orthographic depth map and predicts the hidden surface on a 24 × 24 × 24 grid. Evaluation measures intersection over union on unseen voxels. An extrusion baseline fills the space behind the measured surface and a reflection baseline mirrors the visible surface. All arms use the same view. The model contains about 5.6 million parameters. The supplemental run loaded the first trained checkpoint and reset the optimizer for continued training on the three low-poly collections.

| Evaluation | Observations | Depth extrusion | Initial checkpoint | Trained checkpoint |
|---|---:|---:|---:|---:|
| First six collections, held-out groups | 180 | 28.1% | 21.2% | 38.0% |
| Three additional collections, held-out packs or artists | 76 | 26.6% | 36.9% | 37.5% |

On the second cohort the additional training improved hidden-surface overlap by 0.6 percentage points. Retention on the first cohort remains unmeasured for the second checkpoint. The outputs are coarse surface completions from known depth. The experiment leaves fine detail, color, ordinary photo inputs, text-to-3D, and editable modeling programs open.

[Initial evaluation](shape-stream-wr0kgxq4/evaluation.json) · [Supplemental evaluation](shape-stream-3vy7ie_g/evaluation.json)

## Open a model

[Action figure completion](shape-stream-wr0kgxq4/sample-0-prediction.glb) · [Voxelized reference](shape-stream-wr0kgxq4/sample-0-target.glb) · [Stylized robot completion](shape-stream-3vy7ie_g/sample-0-prediction.glb) · [Robot reference](shape-stream-3vy7ie_g/sample-0-target.glb) · [Pig completion](shape-stream-3vy7ie_g/sample-8-prediction.glb)

The sources of the derived examples are identified in the corresponding evaluation rows and asset manifests. The action figure is from Google Scanned Objects, copyright 2020 Google LLC, CC BY 4.0. The robot is from Kenney's Mini Characters pack, CC0. The pig is from Quaternius, CC0.

## Storage

The two runs fetched 5.88 GiB of raw mesh data in total. Temporary input was capped at 14 MiB per asset, with no more than 224 MiB active for the first run and 252 MiB for the second. Both scratch directories were gone when the runs completed. The two run folders, including three checkpoints, credit manifests, metrics, and 18 small derived previews, occupy about 68 MiB. The local virtual environment gained PyArrow and DracoPy for catalog and mesh decoding. Their main installed files add roughly 132 MiB.

[First checkpoint](https://huggingface.co/cebopp1/neural-compute/resolve/streamed-3d-v1/experiments/streamed-3d-v1/artifacts/streamed-shapes/shape-stream-wr0kgxq4/shape-model.safetensors) · [Supplemental checkpoint](https://huggingface.co/cebopp1/neural-compute/resolve/streamed-3d-v1/experiments/streamed-3d-v1/artifacts/streamed-shapes/shape-stream-3vy7ie_g/shape-model.safetensors)

[Follow-up with 1,497 new shapes and retention testing](EXPANSION.md)
