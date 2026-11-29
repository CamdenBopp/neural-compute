"""Preserve individual PNGs while sharing identical data through private COW clones."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from executable.artifact_clones import clone


class FrameStore:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.canonical = {}

    def save(self, name, raw, width, height):
        # The worker charges every raw emission before calling this method.
        # Dimensions are part of identity even when the byte strings coincide.
        key = (width, height, raw)
        destination = self.directory / name
        source = self.canonical.get(key)
        if source is not None and sys.platform == 'darwin':
            try:
                clone(source, destination)
                return
            except OSError:
                # Unsupported volumes retain ordinary, independent PNG files.
                pass
        Image.fromarray(np.frombuffer(raw, dtype=np.uint8).reshape(height, width, 4)).save(destination)
        self.canonical.setdefault(key, destination)
