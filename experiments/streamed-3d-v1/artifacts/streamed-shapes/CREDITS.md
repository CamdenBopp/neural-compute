# Streamed 3D shape sources

The per-run `credits.jsonl` records the original name, asset identifier, creator or institution, recorded license, source URL, download URL, split, and preprocessing of each retained training or evaluation observation. Each preview is normalized to a unit cube, sampled on its surface, and converted to a coarse voxel grid. Textures and materials are discarded. The generated GLB examples are derived voxel meshes and are identified by their index in the run's `heldout-results.json`.

| Collection | Credit and source |
|---|---|
| Google Scanned Objects | © 2020 Google LLC, CC BY 4.0. Household items including toys and small tabletop objects. [Google Research](https://research.google/blog/scanned-objects-by-google-research-a-dataset-of-3d-scanned-common-household-items/) · [Per-object mirror](https://huggingface.co/datasets/hugging-3d/gso-objects) |
| Smithsonian Open Access | Smithsonian Institution and the divisions named in the manifest, CC0. Museum scans. [Smithsonian Open Access](https://3d.si.edu/cc0) · [Per-object mirror](https://huggingface.co/datasets/hugging-3d/smithsonian-3d-objects) |
| Amazon Berkeley Objects | Amazon.com, CC BY 4.0 under the current official release. Selected meshes with reported dimensions at most 42 cm. [Official data and license](https://amazon-berkeley-objects.s3.amazonaws.com/index.html) · [Per-object mirror](https://huggingface.co/datasets/hugging-3d/abo-3d-objects) |
| Scenario 3D Collection | Scenario, CC BY 4.0. AI-generated shapes, identified separately in the manifest. [Source collection](https://huggingface.co/datasets/scenario-labs/3d-collection) · [Per-object mirror](https://huggingface.co/datasets/hugging-3d/scenario-3d-objects) |
| Thingi10K | Individual Thingiverse authors from Thingi10K's metadata. Only files listed as Creative Commons Attribution with a named creator were selected. The catalog does not give a version for that label, so individual record links are retained. [Thingi10K](https://github.com/Thingi10K/Thingi10K) · [Per-file mirror](https://huggingface.co/datasets/Thingi10K/Thingi10K) |
| Objaverse 1.0 | Individual Sketchfab creators, filtered to CC BY and CC0 using the catalog. Objaverse catalog assembled by researchers at AI2 and the University of Washington. [Project](https://objaverse.allenai.org/objaverse-1.0/) · [Per-object files](https://huggingface.co/datasets/allenai/objaverse) |
| Kenney | Kenney, CC0. The manifest links each original pack. [Original asset catalog](https://kenney.nl/assets) · [Per-object mirror](https://huggingface.co/datasets/codepawl/kenney-glb) |
| Quaternius | Quaternius, CC0. Selected complete stylized characters and creatures from the linked collection. [Original artist](https://quaternius.com/) · [Mirror attribution and pack list](https://huggingface.co/datasets/codepawl/quaternius-glb) |
| Google Poly Archive | The original Poly artists named in the per-object manifest, CC BY 3.0. [Repacked archive and licenses](https://huggingface.co/datasets/codepawl/google-poly-glb) |

The pipeline prefers figurine, character, sculpture, toy, and small-object keywords. The recorded categories are rough metadata filters. Unknown physical sizes are accepted for figurines and object scans, and original sizes are discarded by normalization. No collection archives are needed.

## Run locally

In the project's Apple Silicon environment, install MLX, NumPy, Trimesh and PyArrow. DracoPy adds support for compressed glTF models.

```sh
.venv/bin/python -m media_library.streamed_shapes --per-source 360 --workers 16
.venv/bin/python -m media_library.streamed_shapes --supplement-from <first-run-directory> --per-source 360 --workers 12
```

To continue across all collections without repeating assets, load the latest checkpoint and provide one `--prior-run` for each earlier archive in its lineage. The loader reads manifests and skips previously seen source IDs before downloading. It also checks voxel hashes for duplicates across sources.

```sh
.venv/bin/python -m media_library.streamed_shapes \
  --expand-from artifacts/streamed-shapes/shape-stream-3vy7ie_g \
  --prior-run artifacts/streamed-shapes/shape-stream-wr0kgxq4 \
  --per-source 300 --workers 20 --objaverse-shards 18 --holdout 280
```

Each worker may use up to 14 MiB of temporary SSD space for one asset. The downloader checks available space before fetching each group and reserves at least 2 GiB free in addition to the group budget. Raw files are removed as soon as their geometry has been sampled. Checkpoints, attribution manifests, metrics, and a few coarse derived previews remain.
