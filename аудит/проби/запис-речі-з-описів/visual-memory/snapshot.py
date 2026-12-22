"""Build the reusable offline snapshot from cached images, embeddings and the v2 catalog."""
import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

from replay import ROOT, TASKS, project, quantize

CALIBRATION = {"brenda.ua", "twice.com.ua", "feelyou.com.ua", "welfare.ua", "kasandra.ua"}


def labels(code, slot):
    pattern = code.get("print")
    neck = code.get("neckline")
    raw = {"motif": "present" if isinstance(pattern, list) and pattern else pattern,
           "neck": neck.get("shape") if isinstance(neck, dict) else None,
           "sleeves": code.get("sleeve_length"), "hem": code.get("length"),
           "coat_length": code.get("length"), "hood": code.get("hood"),
           "heel": code.get("heel_back"), "toes": code.get("toe_opening"), "shaft": code.get("shoe_height")}
    return {task: project(task, raw[task]) for task in TASKS[slot]}


def snapshot(folder, output=ROOT):
    source = json.loads((folder / "sample.json").read_text())
    ids = {i for i, _, _ in source.values()}
    with gzip.open(ROOT.parents[3] / "джерела/каталог_записи_речей_v2.jsonl.gz") as f:
        codes = {i: row["код"] for i, row in map(json.loads, f) if i in ids}
    keys, vectors = [], []
    with (output / "items.jsonl").open("w") as out:
        for name, (item, _, digest) in sorted(source.items()):
            vector = folder / "vectors" / (name + ".npy")
            slot, group, _ = name.split("-")
            slot = "shoes" if slot in ("heel", "toes") else slot
            split = "test" if group in ("eval", "new") else "calibration" if item.split("@")[1] in CALIBRATION else "fit"
            image = folder / "images" / (name + ".jpg")
            if hashlib.sha256(image.read_bytes()).hexdigest() != digest:
                raise ValueError(f"Photo changed for {name}")
            row = dict(key=name, id=item, slot=slot, split=split, sha256=digest,
                       labels=labels(codes[item], slot))
            print(json.dumps(row, ensure_ascii=False, separators=(",", ":")), file=out)
            keys.append(name)
            vectors.append(np.load(vector, allow_pickle=False))
    np.savez_compressed(output / "features.npz", keys=keys, features=quantize(np.stack(vectors)))


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    snapshot(folder)
    snapshot(folder / "extra", ROOT / "extra")
