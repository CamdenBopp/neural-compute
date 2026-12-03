# Editable mounting plates from dimensioned examples

The system recovered callable machining routines from observed hole and slot layouts and used them to build editable 3D mounting plates. At the same search budget, that library produced **35 of 72** valid editable parts, compared with **0 of 72** using primitive instructions alone and **2 of 72** with an unrelated routine. A direct affine fit recovered **72 of 72** from the same two drawings. This experiment shows more efficient search for executable machining instructions within the supplied language. The direct geometry fit is the stronger method for these affine designs.

[Three generated parts at two sizes each](mounting-xscc4hqt/plate-overview.png) · [Example GLB](mounting-xscc4hqt/plate-1729-original.glb) · [Resized GLB](mounting-xscc4hqt/plate-1729-resized.glb) · [Editable program](mounting-xscc4hqt/plate-1729.json)

## Paired drawings

Each curriculum supplied 36 paired drawings. Each drawing describes a plate boundary and typed through-cut locations. Measured points are supplied numerically with corresponding feature identifiers across the pair. The predictor was trained on generic random machining programs with curriculum and test geometries excluded, and the planted instruction sequence was excluded from training. It ranks proposed commands. The system searched the primitive language to recover the support programs and mined the sequence with the largest instruction savings after paying for its definition. It recovered the three planted routines across the three curricula.

The primaries held out 24 paired designs per curriculum, adding both a preceding and a following instruction sequence around the taught routine. The geometry kernel turns the layout into rounded through-cuts and triangulates and extrudes a rectangular profile. Each program had to produce matching geometry at both shown sizes and at two blind dimensions with different thicknesses. Verification reloaded the exported STL and tested connectivity, watertightness, winding, bounds, cut count, through-cuts, neighboring material, approximate analytic volume, and exact feature alignment. Each cut had at least 1.5 mm of conservative outline clearance from the edge and other cuts. The reference passed negative-control evaluation, and a missing bore, a bore displaced by 1 mm, a rotated slot, and incorrect thickness were rejected.

| Method | Valid at all sizes | Candidate extensions |
|---|---:|---:|
| Neural ranking, primitive instructions | 0/72 | 360,000 |
| Uniform ranking, primitive instructions | 0/72 | 360,000 |
| Neural ranking, unrelated callable routine | 2/72 | 355,315 |
| Neural ranking, acquired callable routine | 35/72 | 280,114 |
| Neural ranking, larger primitive search budget | 72/72 | 764,101 |
| Direct affine fit | 72/72 | No discrete search |

Matched arms were capped at 5,000 candidate extensions and 6,500 primitive operations per task. The larger-budget run allowed 60,000 of each. Every successful library solution called an acquired routine. The direct fit infers the linear response of each corresponding feature from the two supplied sizes and compiles those functions to geometry.

[Protocol](mounting-xscc4hqt/protocol.json) · [Per-task results](mounting-xscc4hqt/results.json) · [Verifier controls](mounting-xscc4hqt/verifier-controls.json)

## One drawing

The second test used 72 additional designs whose geometry at 48 × 48 mm leaves fixed and scaled offsets ambiguous. A one-eighth move and a 6 mm move are identical there. The snapshot size is visible and two resize specifications are blind. The same library was frozen from the first study. A fresh neural predictor was trained on generic programs represented by a single drawing.

| Method | Matches shown plate | Correct after both resizes |
|---|---:|---:|
| Neural ranking, primitive instructions | 2/72 | 0/72 |
| Neural ranking, unrelated callable routine | 3/72 | 0/72 |
| Neural ranking, acquired callable routine | 30/72 | 3/72 |
| Uniform ranking, acquired callable routine | 28/72 | 2/72 |
| Neural ranking, larger primitive search budget | 72/72 | 3/72 |
| Always keep fixed distances from center | 72/72 | 1/72 |
| Always scale locations proportionally | 72/72 | 3/72 |

For all 72 designs the audit constructed another program with identical shown feature positions, different resized positions, and mechanically viable clearances across the three sizes. In the saved failure the learned program places the third slot one-eighth of the depth above the preceding slot. The intended program uses a fixed 6 mm step. Both agree at the shown 48 mm depth. After resizing the depth to 96 mm the generated slot is 6 mm too far away. This is an editability failure even though both resized meshes are watertight.

[Expected resize](single-view-gsg_x8io/misresize-expected-resized.glb) · [Generated resize](single-view-gsg_x8io/misresize-generated-resized.glb) · [Program comparison](single-view-gsg_x8io/misresize-example.json) · [Per-task outcomes](single-view-gsg_x8io/results.json) · [Constructive ambiguity audit](single-view-gsg_x8io/ambiguity.json)

## Regenerate an object

The machine-readable instructions take width, depth, and thickness as parameters. Cut dimensions and machining operations are provided by the interpreter. The example below regenerates the first plate at 104 × 92 × 7 mm. Its exported mesh has also passed the geometric checks.

```sh
.venv/bin/python -m media_library.mounting_plate \
  artifacts/mounting-study/mounting-xscc4hqt/plate-1729.json plate-edited.stl \
  --width 104 --depth 92 --thickness 7
```

Use the same command with a `.glb` extension for a 3D viewer. Replay the research from the project root on Apple Silicon with MLX, NumPy, Pillow, Shapely, Trimesh, and SciPy installed. The run used Shapely 2.2.0, Trimesh 5.2.2, and SciPy 1.18.1. Pass the new output directories if replaying all stages from scratch.

```sh
.venv/bin/python -m media_library.mounting_study
.venv/bin/python -m media_library.mounting_single_view artifacts/mounting-study/mounting-xscc4hqt
.venv/bin/python -m media_library.mounting_ambiguity artifacts/mounting-study/single-view-gsg_x8io
```

The results cover synthetic extruded plates and a supplied machining language. They leave open richer solid geometry, inference from images or natural-language constraints, generation of operation definitions outside the grammar, and structural performance under load. The single-view result identifies a requirement for the next benchmark. If a resize rule matters, supply it as a constraint or measure how efficiently the system can ask for it.

[Clarification follow-up and interactive replay](CLARIFICATION.md)
