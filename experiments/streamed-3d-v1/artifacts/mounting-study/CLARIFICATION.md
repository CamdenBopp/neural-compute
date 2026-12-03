# Recovering an editable plate by asking for missing dimensions

The clarification loop recovered **72 of 72** intended resize rules on the previous single-drawing benchmark. The original library search, which received the drawing alone, recovered **3 of 72**. The clarification loop used simulated requester answers, averaging **4.06 scalar measurements** with the acquired routine prior. This was a retrospective test on the existing designs.

## Procedure

The 48 mm drawing gives the cut types and centers. At that size, one-eighth of a plate dimension equals 6 mm, so multiple editable programs can match the drawing exactly. The median case had 38 candidate layouts. The system enumerates every layout that agrees with the drawing and fits the supplied eight-instruction machining language. It computes each candidate's answer to possible questions about a 64 mm plate. Each question asks for one coordinate of one cut measured from a specified edge.

The fixed and random policies use a predetermined sequence of coordinates and skip redundant questions. The adaptive policies ask for the coordinate with the highest entropy across the remaining candidates. The routine-informed policy gives four times the weight to layouts realizable with the routine acquired from that curriculum. The acquisition curriculum and routine stay fixed. Every policy returns a program only when one compatible layout remains. A compile step produces a sequence of the existing machining instructions. The exported STL must pass at the original size and both previous held-out resize configurations.

| Question policy | Mean measurements to a verified part | Verified with at most 3 | Verified with at most 4 | Verified with at most 6 |
|---|---:|---:|---:|---:|
| Fixed order | 4.38 | 14/72 | 41/72 | 72/72 |
| Random order | 4.42 | 11/72 | 38/72 | 72/72 |
| Adaptive, equal weights | 4.17 | 21/72 | 46/72 | 72/72 |
| Adaptive, acquired routine prior | 4.06 | 21/72 | 50/72 | 72/72 |

The acquired routine saved eight measurements across 72 designs compared with equal-weight adaptive selection. The full accuracy gain comes from allowing the system to obtain the missing constraints. Only two designs were resolved with two measurements under the adaptive policies. Each policy needed up to six. The count measures scalar answers and does not capture the effort required to calculate them. The requester in this test supplies exact answers from the hidden design. Behavior with noisy measurements, incorrect answers that happen to be plausible, and layouts outside the supplied machining language remains unmeasured.

## One example

On the 48 mm plate, the third slot is 6 mm higher than the preceding one. The original generator treated that difference as one-eighth of the plate depth. The intended constraint is a fixed 6 mm offset. The clarification loop resolved the case with three questions, including a request for the third slot's distance from the bottom edge on a 64 mm plate. At 96 mm depth, the corrected program preserves the 6 mm offset.

[Earlier incorrect resize](single-view-gsg_x8io/misresize-generated-resized.glb) · [Corrected 3D model](clarify-lsb_ztsi/clarified-resized.glb) · [Program recovered through the interactive interface](clarify-lsb_ztsi/dialogue-program.json) · [Verified STL](clarify-lsb_ztsi/dialogue-resize.stl)

## Replay or answer the questions yourself

```sh
.venv/bin/python -m media_library.mounting_clarify audit \
  artifacts/mounting-study/mounting-xscc4hqt \
  artifacts/mounting-study/single-view-gsg_x8io
.venv/bin/python -m media_library.mounting_clarify ask \
  artifacts/mounting-study/clarify-lsb_ztsi/example-drawing.json \
  artifacts/mounting-study/mounting-xscc4hqt/library-1729.json \
  my-plate.json
.venv/bin/python -m media_library.mounting_plate my-plate.json my-plate.glb \
  --width 110 --depth 96 --thickness 6
```

[Protocol](clarify-lsb_ztsi/protocol.json) · [Question counts and success rates](clarify-lsb_ztsi/summary.json) · [All dialogue traces and mesh checks](clarify-lsb_ztsi/results.json)
