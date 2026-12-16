"""One frozen contextual pass. Save small pooled spans for all questions."""
import hashlib
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[3] / "джерела"
sys.path.insert(0, str(HERE.parent / "вектори"))
from вектори import Вектори as Encoder, рядки as rows, речення as sentences


def spans(text, encoder):
    index = 0
    for number, sentence in enumerate(sentences(text)):
        ids = encoder.вхід(sentence)
        for j in range(0, len(ids), 5):
            yield number, index + j, ids[j:j+5]
        index += len(ids)


def embed(texts, encoder):
    groups = [list(spans(text, encoder)) for text in texts]
    inputs = [[token for _, _, part in group for token in part] for group in groups]
    blocks = [ids[j:j+510] for ids in inputs for j in range(0, len(ids), 510)]
    encoded = iter(encoder.пакет(blocks))
    for group, ids in zip(groups, inputs, strict=True):
        features = np.concatenate([next(encoded) for _ in range(0, len(ids), 510)])
        starts = [start for _, start, _ in group]
        mean = np.add.reduceat(features, starts, axis=0) / np.diff(starts + [len(ids)])[:, None]
        yield mean.astype(np.float16), [n for n, _, _ in group]


def run(model, directory):
    directory.mkdir(exist_ok=True)
    encoder = Encoder(model)
    items = [(key, row["опис"]) for key, row in rows(SOURCE / "каталог_записи_речей_v2.jsonl.gz")]
    items.sort(key=lambda pair: (len(pair[1]), pair[0]))
    for start in range(0, len(items), 256):
        batch = items[start:start+256]
        path = directory / f"{start:05}.npz"
        hashes = [hashlib.sha256(text.encode()).hexdigest() for _, text in batch]
        if path.exists():
            with np.load(path) as old:
                assert list(old["hashes"]) == hashes and list(old["keys"]) == [k for k, _ in batch]
            continue
        results = []
        for i in range(0, len(batch), 8):
            results.extend(embed([t for _, t in batch[i:i+8]], encoder))
        features, numbers = zip(*results)
        np.savez(path, keys=[key for key, _ in batch], hashes=hashes, counts=list(map(len, features)),
                 x=np.concatenate(features), sentence=np.concatenate(numbers).astype(np.int16))
        print(start + len(batch), flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
