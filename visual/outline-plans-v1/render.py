"""Render one guided sample from the published 48-byte visual plan experiment."""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from media_library import outline_patches as run

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("image", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("--weights", type=Path, required=True, help="Directory containing the three model folders and vocabularies.npz")
parser.add_argument("--arm", choices=run.ARMS, default="outline")
args = parser.parse_args()
with Image.open(args.image) as im:
    rgb = np.asarray(ImageOps.fit(ImageOps.exif_transpose(im).convert("RGB"), (48, 48), method=Image.Resampling.LANCZOS))
plan = run.encode_plans(rgb[None])[args.arm]
model = run.pp.PlannerInput(205)
model.load_weights(str(args.weights / args.arm / "model.safetensors"))
codes = run.pp.free_run(model, plan, True, feature_fn=run.features)
with np.load(args.weights / "vocabularies.npz") as books:
    pixels = run.pv.decode("patch12", books["patch12"], codes)[0]
Image.fromarray(pixels).save(args.output)
