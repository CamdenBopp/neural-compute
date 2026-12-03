# Editable plates and streamed 3D shape completion

This release contains two separate 3D experiments. The CAD system emits a parametric machining program. The shape network predicts hidden surface voxels from one synthetic depth view of an object.

| Experiment | Result |
|---|---|
| CAD routine reuse | At the same bounded search budget, the image-derived routine library produced correct editable plates on 35/72 paired-drawing tasks. Primitive search solved 0/72, an unrelated routine solved 2/72, and direct affine fitting solved 72/72. |
| CAD from one drawing | The routine library matched 30/72 original plates. Correctness held after resizing for 3/72. All 72 original drawings admitted incompatible resize rules. |
| CAD clarification | Asking for exact measurements from a simulated requester recovered 72/72 editable designs. Adaptive selection averaged 4.17 measurements, and the acquired-routine prior reduced this to 4.06. A fixed questionnaire averaged 4.38. |
| Streamed 3D data expansion | Adding 1,497 meshes brought the training lineage to 3,802 unique meshes from nine collections. Hidden-surface overlap improved from 35.5% to 38.5% on 187 fresh held-out objects and from 38.1% to 40.4% on a fixed 103-object retention sample. |

[CAD results and failed resizes](artifacts/mounting-study/RESULTS.md) · [Clarification benchmark and interactive replay](artifacts/mounting-study/CLARIFICATION.md) · [3D training and retention results](artifacts/streamed-shapes/EXPANSION.md) · [Source licenses and credits](artifacts/streamed-shapes/CREDITS.md)

## Inspect the output

[Generated plate](artifacts/mounting-study/mounting-xscc4hqt/plate-1729-original.glb) · [Same program at a new size](artifacts/mounting-study/mounting-xscc4hqt/plate-1729-resized.glb) · [Incorrect resize from one drawing](artifacts/mounting-study/single-view-gsg_x8io/misresize-generated-resized.glb) · [Resize after clarification](artifacts/mounting-study/clarify-lsb_ztsi/clarified-resized.glb)

[Elven archer surface completion](artifacts/streamed-shapes/shape-stream-jcy8qwhv/sample-7-prediction.glb) · [Voxelized archer reference](artifacts/streamed-shapes/shape-stream-jcy8qwhv/sample-7-target.glb)

The shape network produces coarse 24³ geometry. The example figures are derived voxel models. Each asset manifest names the source and creator, records the license label, and describes preprocessing. The release includes the compact derived retention grid, test data and checkpoints. Individual source meshes are streamed as needed from the links in the manifests.

## Reproduce on Apple Silicon

GitHub carries the replay code and compact evidence. The four large neural shape checkpoints and the complete download with those checkpoints are in the [matching Hugging Face release](https://huggingface.co/cebopp1/neural-compute/tree/streamed-3d-v1/experiments/streamed-3d-v1). Package checksums are in `SHA256SUMS`.

Run from this release directory using Python 3.15, or the environment recorded in the training logs.

```sh
python3.15 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m media_library.mounting_plate \
  artifacts/mounting-study/mounting-xscc4hqt/plate-1729.json plate-edited.glb \
  --width 104 --depth 92 --thickness 7
.venv/bin/python -m media_library.mounting_clarify audit \
  artifacts/mounting-study/mounting-xscc4hqt \
  artifacts/mounting-study/single-view-gsg_x8io
.venv/bin/python -m media_library.streamed_shape_retention \
  artifacts/streamed-shapes/retention-expansion-1 \
  --checkpoint artifacts/streamed-shapes/shape-stream-wr0kgxq4 \
  --checkpoint artifacts/streamed-shapes/shape-stream-3vy7ie_g \
  --checkpoint artifacts/streamed-shapes/shape-stream-jcy8qwhv
```

The last command scores all three trained checkpoints on the same 103 compact held-out grids without downloading the original meshes. The [streaming instructions](artifacts/streamed-shapes/CREDITS.md#run-locally) cover a fresh or expanded training run.
