"""Add paired attribution examples from cited sentences, without new attribute vocabulary."""
import hashlib
import sys
from pathlib import Path

import numpy as np
import torch

from data import read_records
from encode import Encoder, embed, sentences
from evaluate import additional
from point import fit

FRAMES = [
    ("The product is footwear. A second pair is shown for comparison.", "The product", "The second pair"),
    ("There are two pairs here, one for sale and another worn by a bystander.", "The one for sale", "The other pair"),
    ("The listing is for the first pair, beside a second pair.", "The first pair", "The second pair"),
    ("These shoes are shown next to a pair on a mannequin.", "These shoes", "The mannequin's shoes"),
    ("The main item is in front. A separate pair is behind it.", "The main item", "The pair behind it"),
    ("The photo shows the advertised shoes next to unrelated ones.", "The advertised ones", "The unrelated ones"),
]


def contrasts(key, row, text):
    positions = sorted({n for _, _, indices in row for n in indices})
    if not positions:
        return
    seed = int(hashlib.sha256(key.encode()).hexdigest(), 16)
    position = positions[(seed // len(FRAMES)) % len(positions)]
    fragment = sentences(text)[position].strip()
    intro, main, other = FRAMES[seed % len(FRAMES)]
    for selected, owner in [(True, main), (False, other)]:
        passage = f"{intro} {owner}: {fragment}"
        number = len(sentences(intro))
        labels = [(q, value, [number]) if selected and position in indices else (q, "", [])
                  for q, value, indices in row]
        yield passage, labels


def prepare(path, out):
    rows = additional()
    texts = {k: r["опис"] for k, r in read_records() if k in rows}
    examples = dict(rows)
    descriptions = list(texts.values())
    for key, row in rows.items():
        for i, (passage, answers) in enumerate(contrasts(key, row, texts[key])):
            examples[key + "#" + str(i)] = answers
            descriptions.append(passage)
    encoder = Encoder(path)
    vectors = []
    for i in range(0, len(descriptions), 8):
        vectors.extend(embed(descriptions[i:i+8], encoder))
    size = max(len(x) for x, _ in vectors)
    x = np.zeros((len(vectors), size, 384), np.float32)
    indices = np.full((len(vectors), size), -1, np.int64)
    for i, (features, numbers) in enumerate(vectors):
        x[i, :len(numbers)] = features
        indices[i, :len(numbers)] = numbers
    x = torch.nn.functional.layer_norm(torch.from_numpy(x), (384,))
    torch.set_num_threads(2)
    torch.manual_seed(6058)
    print(len(vectors), flush=True)
    list(fit(examples, list(examples), [], x, torch.from_numpy(indices), save=out))


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
