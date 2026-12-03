# Expanded training with 1,497 new meshes

The third streamed run continued from the low-poly checkpoint and added **1,497 unique training meshes**. That brings the cumulative count to **3,802** across nine collections. The new training samples came from seven collections. There were 174 matches for figurine, miniature, sculpture, doll, or character keywords. The keyword count depends on source metadata.

| Collection | New training meshes |
|---|---:|
| Google Poly Archive | 283 |
| Google Scanned Objects | 252 |
| Smithsonian Open Access | 251 |
| Thingi10K | 234 |
| Amazon Berkeley Objects | 206 |
| Objaverse 1.0 | 174 |
| Scenario 3D Collection | 97 |

For the expansion, the loader checked asset IDs before download and normalized voxel hashes after parsing. Across all three archives, no accepted asset ID or exact voxel hash repeated and no source group crossed between training and evaluation. All remaining Kenney candidates matched grids already used. The accessible Quaternius selection was exhausted by the previous pass. A 14 MiB per-file limit excluded 317 of the new candidates. [Per-asset attribution](shape-stream-jcy8qwhv/credits.jsonl) · [Source and license notes](CREDITS.md) · [Run statistics](shape-stream-jcy8qwhv/progress.json)

## Checkpoint comparison

The metric is mean hidden-voxel intersection over union from a single synthetic depth view at 24³ resolution. Each before/after comparison uses the same objects and depth views.

| Test set | Depth extrusion | Previous checkpoint | Expanded checkpoint |
|---|---:|---:|---:|
| 187 fresh held-out meshes | 27.0% | 35.5% | **38.5%** |
| 103 earlier held-out meshes, shared across checkpoints | 27.1% | 38.1% | **40.4%** |

The rebuilt retention cohort contains up to 12 previously held-out assets per source. All 103 voxel hashes matched their archived values. The first, pre-low-poly checkpoint reached 39.0% on this same cohort. The expansion therefore improved the recent checkpoint on both cohorts and surpassed the first checkpoint on the shared sample. The comparison is a single continuation run and the output remains coarse depth-based surface completion. [Fresh test results](shape-stream-jcy8qwhv/evaluation.json) · [Fixed retention comparison](retention-expansion-1/comparison.json) · [Retention sample and matching audit](retention-expansion-1/preparation.json)

## Artifacts

[Elven archer reconstruction](shape-stream-jcy8qwhv/sample-7-prediction.glb) · [Voxelized reference](shape-stream-jcy8qwhv/sample-7-target.glb) · [Checkpoint](https://huggingface.co/cebopp1/neural-compute/resolve/streamed-3d-v1/experiments/streamed-3d-v1/artifacts/streamed-shapes/shape-stream-jcy8qwhv/shape-model.safetensors)

The reconstruction derives from Jakatoa's Elven Archer, listed under CC BY 4.0 in the Objaverse annotations. Its geometry was normalized and voxelized. The run streamed about 4.53 GiB of mesh data and retained 25 MiB of checkpoint, credits, metrics, and derived previews. The fixed benchmark adds about 220 KiB, including its compressed voxel grids and metrics. Both temporary mesh directories were removed. [Source credits](shape-stream-jcy8qwhv/credits.jsonl) · [Replay parameters](shape-stream-jcy8qwhv/protocol.json)
