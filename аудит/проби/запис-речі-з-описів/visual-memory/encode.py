"""Cache one fixed visual representation per view. No access to descriptions or answers."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import onnxruntime as rt
from PIL import Image, ImageOps

MODEL = "83141175ec78b4ff9a2bb58a4c7c264ba0054d1c2e122e5a8114b79a8d4179ea"


def encode(session, path):
    with Image.open(path) as im:
        photo = ImageOps.exif_transpose(im).convert("RGB")
    # Keep feet and neck, including images where a central crop would exclude them.
    square = ImageOps.pad(photo, (224, 224), method=Image.Resampling.BICUBIC, color=(124, 116, 104))
    x = np.asarray(square) / 255.
    x = (x - [.485, .456, .406]) / [.229, .224, .225]
    out = session.run(None, {"pixel_values": x.transpose(2, 0, 1)[None].astype("float32")})[0][0]
    # Whole image and mean patch descriptors. Retain location in three horizontal bands.
    grid = out[1:].reshape(16, 16, -1)
    return np.stack([out[0], grid.mean((0, 1)), *(row.mean((0, 1)) for row in np.array_split(grid, 3))])


def load_model(model):
    if hashlib.sha256(model.read_bytes()).hexdigest() != MODEL:
        raise ValueError("Check the model file")
    options = rt.SessionOptions()
    options.intra_op_num_threads = 2
    return rt.InferenceSession(str(model), options, providers=["CPUExecutionProvider"])


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    session = load_model(folder / "dino.onnx")
    cache = folder / "vectors"
    cache.mkdir(exist_ok=True)
    manifest = json.loads((folder / "sample.json").read_text())
    for key, (_, _, expected) in sorted(manifest.items()):
        path = folder / "images" / (key + ".jpg")
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Photo changed for {key}")
        dest = cache / (key + ".npy")
        np.save(dest, encode(session, path))
