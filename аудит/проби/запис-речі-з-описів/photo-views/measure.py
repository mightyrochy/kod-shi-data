"""Local inference only. Read image files, emit geometry, no shopping or text model calls."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps


def session(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected model digest for {path}")
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    return ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


def tensor(photo, side, normalize=False):
    data = np.asarray(photo.resize((side, side), Image.Resampling.BILINEAR), dtype=np.float32) / 255
    if normalize:
        data = (data - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    return data.transpose(2, 0, 1)[None].astype(np.float32)


def measure(path, pose, segment, label):
    with Image.open(path) as original:
        photo = ImageOps.exif_transpose(original).convert("RGB")
    people = pose.run(None, {"images": tensor(photo, 640)})[0][0].T
    person = people[people[:, 4].argmax()]
    points = person[5:].reshape(-1, 3)
    points[:, :2] /= 640
    labels = segment.run(None, {"pixel_values": tensor(photo, 512, True)})[0][0].argmax(0)
    mask = labels == label
    h, w = mask.shape
    xs = np.where(mask.any(axis=0))[0]
    ends = (h - np.argmax(mask[::-1], axis=0))[xs]
    def rounded(data):
        return np.round(np.asarray(data, float), 4).tolist()
    return {
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "person": rounded(person[4]),
        "body": {name: rounded(points[i:i + 2]) for i, name in
                 [(5, "shoulders"), (9, "wrists"), (11, "hips"), (13, "knees"), (15, "ankles")]},
        "area": rounded(mask.mean()),
        "hem": rounded(np.quantile(ends / h, [.25, .5, .75, .95])) if len(xs) else [],
        "bottom_pixels": int(mask[-1].sum()),
    }


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    pose = session(folder / "pose.onnx", "04f6d2416266f2aba6c5ba8b26de33ed9eba3279f972ac02e33f9f1366547586")
    segment = session(folder / "seg.onnx", "12aee5578c95cd43706062d9a37e7359b320c147c92c437681c730a580716ef4")
    base = Path(__file__).resolve().parent
    sources = json.loads((base / "sources.json").read_text())
    for name, (_, links) in sorted(sources.items()):
        for i in range(1, len(links) + 1):
            key = f"{name}-{i}"
            data = measure(folder / (key + ".img"), pose, segment, 7 if "dress" in name else 4)
            print(json.dumps([key, data], separators=(",", ":")), flush=True)
