"""Store just the normalized global image token per photo from the #6316 cache."""
import json
from pathlib import Path
import sys

import numpy as np


def collect(folder):
    result = {}
    for key, (item, url, digest) in json.loads((folder / "sample.json").read_text()).items():
        v = np.load(folder / "vectors" / (key + ".npy"), allow_pickle=False)[0].astype(float)
        result[item] = (digest, v / np.linalg.norm(v))
    return result


if __name__ == "__main__":
    gallery, queries = map(Path, sys.argv[1:])
    packed = {}
    for name, rows in (("gallery", collect(gallery) | collect(gallery / "extra")),
                       ("query", collect(queries))):
        packed[name + "_ids"] = list(rows)
        packed[name + "_sha"] = [f for f, _ in rows.values()]
        packed[name + "_vectors"] = np.array([v for _, v in rows.values()], dtype=np.float16)
    np.savez_compressed(Path(__file__).with_name("views.npz"), **packed)
