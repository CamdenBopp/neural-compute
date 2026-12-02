"""Pack one photo archive as 48px RGB targets. See the dataset inventory for origins."""
import csv
import hashlib
import io
import sys
import tarfile
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1] / "artifacts/photo-renderer/data"


def photos(name):
    if name == "flowers":
        with tarfile.open(ROOT / "flowers.tgz") as archive:
            for member in archive:
                if member.name.endswith("/LICENSE.txt"):
                    (ROOT / "flowers-credits.txt").write_bytes(archive.extractfile(member).read())
                if member.name.endswith(".jpg"):
                    yield member.name, Image.open(io.BytesIO(archive.extractfile(member).read()))
    elif name == "eurosat":
        with zipfile.ZipFile(ROOT / "eurosat.zip") as archive:
            for path in archive.namelist():
                if path.endswith(".jpg") and "__MACOSX" not in path:
                    yield path, Image.open(io.BytesIO(archive.read(path)))
    else:
        import h5py
        with h5py.File(ROOT / f"{name}.hdf5") as source:
            images = source["images"]
            urls = (ROOT / f"{name}.tsv").read_text().splitlines()[1:]
            assert images.shape == (len(urls), 180, 180, 3) and images.dtype == np.uint8
            for offset in range(0, len(urls), 256):
                for i, image in enumerate(images[offset:offset + 256], offset):
                    yield urls[i].split("\t")[0], Image.fromarray(image)


def prepare(name):
    tmp = ROOT / f"{name}.rgb.part"
    with tmp.open("wb") as pixels, (ROOT / f"{name}.csv").open("w") as manifest:
        writer = csv.writer(manifest)
        writer.writerow(["source", "sha256"])
        for key, image in photos(name):
            rgb = ImageOps.fit(ImageOps.exif_transpose(image).convert("RGB"), (48, 48),
                               method=Image.Resampling.LANCZOS).tobytes()
            writer.writerow([key, hashlib.sha256(rgb).hexdigest()])
            pixels.write(rgb)
    tmp.replace(ROOT / f"{name}.rgb")
    print(name, pixels.name, flush=True)


if __name__ == "__main__":
    for archive_name in sys.argv[1:]:
        prepare(archive_name)
