"""Small NumPy reader for independently labelled questions. None means abstain."""
import json
from pathlib import Path
import sys

import numpy as np
from scipy.special import logsumexp, ndtr

from encode import Encoder, embed, sentences


class Pointer:
    def __init__(self, path):
        with np.load(path, allow_pickle=False) as archive:
            self.weights = dict(archive)
        self.codes = self.weights["codes"].tolist()
        self.columns = {}
        for i, (field, code) in enumerate(self.codes):
            self.columns.setdefault(field, []).append(i)

    def predict(self, features, numbers, minimum=.9):
        w = self.weights
        x = features.astype(np.float32)
        x = (x - x.mean(1, keepdims=True)) / np.sqrt(x.var(1, keepdims=True) + 1e-5)
        z = x @ w["0.weight"].T + w["0.bias"]
        logits = (z * ndtr(z)) @ w["3.weight"].T + w["3.bias"]
        answers = {}
        for field, cols in self.columns.items():
            scores = logits[:, cols]
            i, j = np.unravel_index(scores.argmax(), scores.shape)
            score = float(np.exp(scores[i, j] - logsumexp(np.append(scores, 0.))))
            answers[field] = None
            if scores[i, j] > 0 and score >= minimum:
                answers[field] = dict(candidate=self.codes[cols[j]][1], sentence=int(numbers[i]), score=score)
        return answers


def inspect(text, encoder, pointer):
    if not text.strip():
        raise ValueError("Empty description")
    features, numbers = next(embed([text], encoder))
    return {"sentences": sentences(text), "review": pointer.predict(features, numbers)}


if __name__ == "__main__":
    item = json.load(sys.stdin)
    if item["slot"] != "shoes":
        raise ValueError("Only questions with labelled footwear evidence have been trained")
    print(json.dumps(inspect(item["description"], Encoder(Path(sys.argv[1])), Pointer(Path(sys.argv[2])))))
